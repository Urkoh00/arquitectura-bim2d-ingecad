# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: regeneracion recintos; participa en el mismo diario de regeneración atómica.
from __future__ import annotations
from .geom.soldadura import TOLERANCIA
from .architectural import marco_guardado, restaurar_marco


def alineacion_centro():
    """Alineacion centro; comparte la implementación usada por las órdenes."""
    from ezdxf.enums import TextEntityAlignment
    return TextEntityAlignment.MIDDLE_CENTER

# Alias interno conservado para los módulos que aún usan este nombre.
_MIDDLE_CENTER = alineacion_centro


def contornos_coinciden(primero, segundo, tolerancia=TOLERANCIA):
    """Compara representantes directamente para no encadenar cercanías.

    La tolerancia por coordenada es la de Soldador. El origen del recorrido
    y su sentido no cambian la identidad de un contorno cerrado.
    """
    if len(primero) != len(segundo) or not primero:
        return False
    cantidad = len(primero)
    for inicio in range(cantidad):
        for sentido in (1, -1):
            if all(
                all(abs(float(punto[eje]) - float(
                    segundo[(inicio + sentido * indice) % cantidad][eje]
                )) <= tolerancia for eje in (0, 1))
                for indice, punto in enumerate(primero)
            ):
                return True
    return False


class RegeneracionRecintos:
    """Métodos especializados; el comando dueño inicializa y revierte su diario."""

    def _plan_spaces(self, document, result):
        from .indice_orden import lectura

        # La sincronización del modelo ya terminó; el índice se descarta antes de escribir.
        with lectura(document.doc):
            self._plan_spaces_desde_lectura(document, result)

    def _plan_spaces_desde_lectura(self,document,result):
        """Space outlines/areas from their seeds (first do only)."""
        import copy
        from .architectural import metadata
        from . import space_envelope as SE
        limits=SE.boundaries(document.doc)
        from . import cabinets as C
        cabinet_items=C.placed(document.doc)
        from . import huecos_planta as HP
        huecos=HP.leer(document.doc)
        vistos = []
        espacios = self._current(document.doc.modelspace(), 'space')
        for e in espacios:
            m=metadata(e)
            label=m.get('name') or 'Recinto'
            room,why=SE.outline(m,result,e)
            if room is None:
                self.issues.append(f'Recinto {label}: '+('su punto interior queda dentro de un muro o pilar'
                                   if why=='muro' else 'no está cerrado (falta un muro o una separación)')
                                   +'; se conserva su contorno anterior')
                continue
            cota = float(m.get('base', 0))
            anterior = next((nombre for base, contorno, nombre in vistos
                             if abs(base - cota) <= TOLERANCIA
                             and contornos_coinciden(contorno, room['outer'])), None)
            if anterior is not None:
                self.issues.append(f'Recintos {anterior} y {label} ocupan la misma estancia')
            else:
                vistos.append((cota, room['outer'], label))
            from . import superficies as SU
            room_u=SE.outline(m,self.useful,e)[0] if getattr(self,'useful',None) is not None else None
            envelope=SE.resolve(m,room,limits)
            from . import cabinets as C
            # el espacio llega a los muros (criterio de los programas de cálculo); los armarios
            # solo cuentan en la superficie útil, según el proyecto
            obstacles=C.obstacles(document.doc,SE.effective(m,envelope),room,cabinet_items)
            from .parameters_arq import general_options
            room_u=C.useful_by_criterion(room_u or room,obstacles,
                                         general_options(document.doc).get('armarios_superficie_util','computan'))
            room_u,escalera=HP.descontar(SE.effective(m,envelope),room_u,huecos)
            ev=SU.evaluate(SE.effective(m,envelope),room,room_u,by_use=getattr(self,'by_use',None),escalera=escalera)
            new=copy.deepcopy(m)
            if m.get('boundary_mode')=='polyline':
                from .geom import polygon as P
                new['boundary']=[list(q) for q in room['outer']]
                if not P.point_in_polygon(m['seed'],room['outer']):
                    piece=max(room['pieces'],key=P.area)
                    new['seed']=[sum(q[i] for q in piece)/len(piece) for i in (0,1)]
            new.update(upper_limit=envelope['upper_limit'],upper_limit_ids=envelope['upper_limit_ids'],
                       lower_limit_ids=envelope['lower_limit_ids'],free_height=envelope['height'],net_volume=envelope['volume'])
            new.update(useful_area=ev['useful'],computable_area=ev['computable'])
            new.update(area=room['area'],perimeter=room['perimeter'],
                       islands=[[list(q) for q in h] for h in room['holes']],
                       ref_vertex=list(room['outer'][0]))
            pts=[tuple(q) for q in room['outer']]
            old_pts=[tuple(map(float,q)) for q in e.get_points('xy')]
            if new!=m or old_pts!=pts:
                self.space_edits.append((e,copy.deepcopy(m),new,old_pts,pts,marco_guardado(e)))
        self.space_count = len(espacios)

    def _apply_spaces(self,document,which):
        from .architectural import guardar_datos_bim as _xdata
        msp=document.doc.modelspace()
        items=self.space_edits if which=='new' else list(reversed(self.space_edits))
        for e,old,new,old_pts,new_pts,marco in items:
            if not e.is_alive:
                continue
            e.set_points(new_pts if which=='new' else old_pts,format='xy')
            e.closed=True
            _xdata(msp,e,new if which=='new' else old)
            if which=='old':
                restaurar_marco(e,marco)

    def _new_labels(self,document):
        from .architectural import metadata,guardar_datos_bim as _xdata
        msp=document.doc.modelspace()
        made=[]
        for e in self._current(msp,'space'):
            m=metadata(e)
            useful=float(m.get('useful_area',m.get('area',0)))
            comp=float(m.get('computable_area',useful))
            text=f"{m.get('name') or 'Recinto'}  {useful:.2f} m²"
            if abs(comp-useful)>1e-9:
                text+=f" (computa {comp:.2f})"
            text=text.replace('.',',')
            t=msp.add_text(text,dxfattribs={'layer':e.dxf.layer,'height':0.20})
            t.set_placement((float(m['seed'][0]),float(m['seed'][1])),align=_MIDDLE_CENTER())
            _xdata(msp,t,{'kind':'space_label','schema':1,'space_id':m['id']})
            made.append(t)
        return made
