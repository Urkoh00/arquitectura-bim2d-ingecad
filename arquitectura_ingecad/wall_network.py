# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: LA REGENERACIÓN: tras cada cambio rehace contornos de muros, recintos, rótulos, símbolos y
#   grupos de selección (y UNIONESARQ).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Regeneration of the derived plan drawing (UNIONESARQ and every
architectural change): wall outlines from geom.junctions, room outlines,
labels, opening symbols and selection groups, in one undoable step.

The DXF wall entities remain authoritative; outlines are regenerated, never
treated as new BIM objects. (v1.28: the old polygon helpers that predated
geom.junctions were removed; nothing used them.)
"""
from __future__ import annotations
from core.commands import Command
from .geom.soldadura import TOLERANCIA
from .architectural import marco_guardado, restaurar_marco
from .incidencias_ejecucion import ERRORES_ORDEN
from .incidencias_ejecucion import primero


def _hueco_espejado(host, s, pts):
    """¿La polilínea portadora del hueco va en sentido contrario al muro? Se
    compara con la TANGENTE LOCAL en la estación ``s`` (``host.tangent(s)``), no
    con la cuerda ``host.u``: en un muro curvo de barrido amplio la cuerda puede
    ir en sentido contrario cerca de los extremos sin que la carpintería esté
    espejada, y compararla con la cuerda volteaba su mano sin motivo."""
    dx, dy = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
    tx, ty = host.tangent(s)
    return dx * tx + dy * ty < 0


class RegenerateContoursCommand(Command):
    """UNIONESARQ: one undoable step that

    1. makes XDATA true to the drawing (copies get a new identity, moved
       axes/columns update a/b/center) -- see ``sync.sync_changes``;
    2. solves the junctions and redraws the plan outline (ARQ-MUROS);
    3. rebuilds one selectable group per wall (axis + its plan lines), so a
       pick on any visible line selects the whole wall;
    4. recomputes every space (room) from its seed point: outline, area and
       label follow the walls.

    Like IngeCAD's own ERASE, old lines are UNLINKED and kept, never
    destroyed: undo/redo put back the very same entities. That matters when
    this runs as a follow-up of the user's COPY (reactor): undoing the COPY
    must find its copied lines alive."""
    name='ARQ REGENERAR ENCUENTROS'
    # Lines erased and redrawn plus a layer switched off: the overlay cannot
    # show that, only a regen can (without it UNIONESARQ looked like a no-op
    # until the user regenerated the screen).
    needs_regen = True
    def __init__(self, identidades_copias=None, marcos_operacion=None, marcos_deshacer=None):
        from copy import deepcopy
        self.identidades_copias = deepcopy(identidades_copias or {})
        self.marcos_operacion = deepcopy(marcos_operacion or {})
        self.marcos_deshacer = deepcopy(marcos_deshacer or {})
        self.removed=None       # old plan lines (unlinked, kept alive)
        self.added=[]           # new plan lines
        self.old_groups=None    # [(name, [handles], description)]
        self.grupos_anteriores = {}
        self.old_group_handles = {}
        self.group_handles = None
        self.old_layer_off=None
        self.sync=None          # [(entity, old_meta, new_meta)], fixed on first do
        self.suelos_bloques = {}
        self.groups=[]
        self.issues=[]
        self.avisos_recubrimiento = []
        self.new_count=0
        self.removed_handles=[]
        self.space_edits=[]     # [(entity, old_meta, new_meta, old_pts, new_pts, old_frame)]
        self.added_labels=[]
        self.space_count=0
        self.opening_edits=[]   # [(entity, old_meta, new_meta, old_pts, new_pts, old_frame)]
        self.orphans=[]         # openings whose wall was erased (unlinked)
        self.old_opening_layer_off=None
        self.layer_routes=None
        self.memoria_change = None
        self.memoria_applied = False
        self.column_edits = []
        self.orden_capa_simbolos = None
        self.capa_simbolos_aplicada = False
        self.cubiertas = None
        self.capas_contorno = {}
        self.capas_contorno_aplicadas = []

    def do(self, document):
        from .cubiertas_cad import ActualizarCubiertas
        if self.cubiertas is None:
            self.cubiertas = ActualizarCubiertas(self.identidades_copias, self.marcos_operacion)
        self.cubiertas.do(document)
        completado = False
        try:
            self._do(document)
            completado = True
        finally:
            if not completado:
                self.cubiertas.undo(document)

    def _plan_columns(self, document, columns):
        """Guarda ambos estados para que el recálculo forme parte del mismo Deshacer."""
        import copy
        from .architectural import metadata
        from .frame import FRAME_APPID

        calculados = dict(columns)
        for entidad in self._current(document.doc.modelspace(), 'column'):
            anterior = metadata(entidad)
            nuevo = calculados.get(anterior['id'])
            if nuevo is None:
                continue
            nuevo = copy.deepcopy(nuevo)
            puntos_nuevos = nuevo.pop('polygon')
            puntos_anteriores = [tuple(punto[:2]) for punto in entidad.get_points('xy')]
            invisible = entidad.dxf.get('invisible') if entidad.dxf.hasattr('invisible') else None
            ocultar_portador = float(nuevo.get('cover') or 0) > 0
            if nuevo == anterior and puntos_anteriores == puntos_nuevos and bool(invisible) == ocultar_portador:
                continue
            marco = list(entidad.get_xdata(FRAME_APPID)) if entidad.has_xdata(FRAME_APPID) else None
            self.column_edits.append((entidad, copy.deepcopy(anterior), nuevo,
                                      puntos_anteriores, puntos_nuevos, marco, invisible))

    def _apply_columns(self, document, which):
        from .architectural import _xdata
        from .frame import FRAME_APPID

        for entidad, anterior, nuevo, puntos_anteriores, puntos_nuevos, marco, invisible in self.column_edits:
            entidad.set_points(puntos_nuevos if which == 'new' else puntos_anteriores, format='xy')
            _xdata(document.doc.modelspace(), entidad, nuevo if which == 'new' else anterior)
            if which == 'new':
                # El portador completo no debe dibujar anillos dentro del muro.
                # La sección y las capas libres se ven en sus detalles agrupados.
                entidad.dxf.invisible = int(float(nuevo.get('cover') or 0) > 0)
            elif invisible is None:
                entidad.dxf.discard('invisible')
            else:
                entidad.dxf.invisible = invisible
            if which == 'old':
                if marco is None:
                    entidad.discard_xdata(FRAME_APPID)
                else:
                    entidad.set_xdata(FRAME_APPID, marco)
    def _current(self,msp,kind='junction_edge'):
        from .architectural import metadata
        return [e for e in msp if (metadata(e) or {}).get('kind')==kind]
    def _por_tipos(self, espacio, tipos):
        from .architectural import metadata

        # Los detalles se devuelven en el mismo orden por categorías que antes.
        grupos = {tipo: [] for tipo in tipos}
        for entidad in espacio:
            tipo = (metadata(entidad) or {}).get('kind')
            # La pertenencia por igualdad tampoco interpreta tipos ajenos no hashables.
            if tipo in tipos:
                grupos[tipo].append(entidad)
        return [entidad for tipo in tipos for entidad in grupos[tipo]]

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
    def _plan_openings(self,document,records):
        """Carrier of every door/window true to its wall (first do only).

        * the wall moved/rotated/stretched (MOVE of its group): the opening
          keeps its offset and its carrier is redrawn on the wall;
        * the carrier itself was moved/copied (MOVE/COPY of the door): its
          new position along the wall (or along another wall it now lies
          on) becomes the offset; a mirrored carrier swaps the hinge;
        * the wall was erased: the opening goes with it;
        * an older record (schema 2) is upgraded to schema 3."""
        import copy,math
        from .architectural import metadata
        from .geom import junctions as J
        from . import openings as OP
        specs={w.id:w for w in J.walls_from_records(records)}
        olds={}
        sin_estado_previo=set()
        for e,old,new,_fr in self.sync or []:
            if (old or {}).get('kind')=='wall' and old.get('id')==new.get('id'):
                try:
                    olds[old['id']]=J.walls_from_records([(old['id'],old)])[0]
                except (ValueError, TypeError, KeyError) as exc:
                    # Sin geometría anterior no se puede distinguir «muro movido» de
                    # «carpintería movida»: sus carpinterías conservan su posición.
                    sin_estado_previo.add(old['id'])
                    self.issues.append(f'Muro {old["id"][:8]}: geometría anterior no válida ({exc}); '
                                       'sus carpinterías conservan su posición en el muro')
        self.opening_specs=specs
        # Un anfitrión ilegible no es un muro borrado: no se retiran sus huecos (TAREA 1, A1).
        from .architectural import ilegible
        hay_ilegibles=any(ilegible(x) for x in document.doc.modelspace())
        def _orfana(e,label):
            if hay_ilegibles:
                self.issues.append(f'{label}: su muro tiene datos BIM ilegibles; '
                                   'se conserva sin regenerar (ARQVALIDAR)')
            else:
                self.orphans.append(e)
        news={}
        for e in self._current(document.doc.modelspace(),'opening'):
            m=metadata(e)
            label=m.get('name') or OP.NAMES.get(m.get('type'),'Carpintería')
            host=specs.get(m.get('wall_id'))
            pts=None
            if e.dxftype()=='LWPOLYLINE' and int(m.get('schema') or 2)>=3 and len(e)==2 and not e.closed:
                pts=[tuple(map(float,q)) for q in e.get_points('xy')]
            if host is None and pts is None:
                _orfana(e,label)
                continue
            new=OP.normalise(copy.deepcopy(m))
            width=float(new['width'])
            if pts is not None:
                before=olds.get(new['wall_id'],host)
                same=(new['wall_id'] in sin_estado_previo) or (
                    before is not None and all(math.dist(p,q)<1e-6 for p,q in zip(pts,OP.carrier_points(before,new))))
                if not same:
                    best=None
                    for w in specs.values():
                        # both ends of the carrier lie on the wall's middle line
                        # (a chord of it on a curved wall)
                        (sa,oa),(sb,ob)=w.local(pts[0]),w.local(pts[1])
                        s=(sa+sb)/2
                        d=max(abs(oa-(w.lo+w.hi)/2),abs(ob-(w.lo+w.hi)/2))
                        if d<=(w.hi-w.lo)/2+1e-6 and -1e-6<=s<=w.length+1e-6:
                            key=(0 if w.id==new['wall_id'] else 1,d)
                            if best is None or key<best[0]:
                                best=(key,w,s)
                    if best is None:
                        if host is None:
                            _orfana(e,label)
                            continue
                        self.issues.append(f'{label}: quedó fuera de su muro; vuelve a su posición')
                    else:
                        _k,host,s=best
                        new['wall_id']=host.id
                        new['offset']=s-width/2
                        if _hueco_espejado(host, s, pts):
                            new['hinge']=1-int(new.get('hinge') or 0)     # mirrored
            if host is None:
                _orfana(e,label)
                continue
            if new.get('cabinet') and (new.get('cabinet_mode') == 'tabique' or new.get('maletero')):
                from .cabinets import ajustar_frente
                segmentos = [(a, b) for a, b, propietarios in J.plan_outline(self.result)
                             if host.id in propietarios]
                altura = dict(records)[host.id]['height']
                new = ajustar_frente(host, new, segmentos, altura,
                                     dibujo=document.doc, muro=dict(records)[host.id])
                width = float(new['width'])
            if new['offset']<-TOLERANCIA or new['offset']+width>host.length+TOLERANCIA:
                self.issues.append(f'{label}: no cabe en su muro; se ajusta a su longitud')
                new['offset']=min(max(0.0,new['offset']),max(0.0,host.length-width))
            new_pts=OP.carrier_points(host,new)
            old_pts=[tuple(map(float,q)) for q in e.get_points('xy')] if e.dxftype()=='LWPOLYLINE' else None
            news.setdefault(new['wall_id'],[]).append(new)
            if new!=m or old_pts!=new_pts:
                self.opening_edits.append((e,copy.deepcopy(m),new,old_pts,new_pts,marco_guardado(e)))
        for wid,ops in news.items():
            ops.sort(key=lambda o:float(o['offset']))
            for a,b in zip(ops,ops[1:]):
                if a.get('cabinet_mode')==b.get('cabinet_mode')=='adosado' and a.get('side')!=b.get('side'):continue
                if float(a['offset'])+float(a['width'])>float(b['offset'])+1e-6:
                    self.issues.append(f"Carpinterías solapadas en el muro {wid[:8]}: "
                                       f"{a.get('name') or OP.NAMES[a['type']]} y {b.get('name') or OP.NAMES[b['type']]}")
        self.opening_records=news
        if self.orphans:
            self.issues.append(f'{len(self.orphans)} carpintería(s) eliminada(s) con su muro')
    def _apply_openings(self,document,which):
        from .architectural import _xdata
        msp=document.doc.modelspace()
        items=self.opening_edits if which=='new' else list(reversed(self.opening_edits))
        for e,old,new,old_pts,new_pts,marco in items:
            if not e.is_alive:
                continue
            pts=new_pts if which=='new' else old_pts
            if pts is not None and e.dxftype()=='LWPOLYLINE':
                e.set_points(pts,format='xy')
                if which=='new':
                    e.closed=False
            _xdata(msp,e,new if which=='new' else old)
            if which=='old':
                restaurar_marco(e,marco)        # _xdata escribe un marco identidad
    def _opening_cuts(self):
        from . import openings as OP
        ops=[o for lst in getattr(self,'opening_records',{}).values() for o in lst]
        return OP.opening_cuts(self.opening_specs,ops)
    def _cortes_de_planta(self,drawing,nivel,muros):
        """Los huecos que se ven en la planta de ``nivel``: los suyos y los de otra
        que, por su altura, la atraviesan. Un muro de dos plantas no muestra abajo
        la ventana de arriba."""
        from . import openings as OP
        from .level_layers import opening_level
        elegidos=[]
        for ident,lista in getattr(self,'opening_records',{}).items():
            muro=muros.get(ident)
            if muro is None:
                elegidos+=lista
                continue
            for hueco in lista:
                suelo=float(muro.get('base',0))+float(hueco.get('sill',0))
                corte=float(nivel['elevation'])+1.0
                if (opening_level(drawing,hueco,muro)['id']==nivel['id']
                        or suelo<=nivel['elevation'] and corte<suelo+float(hueco['height'])):
                    elegidos.append(hueco)
        return OP.opening_cuts(self.opening_specs,elegidos)
    def _new_symbols(self,document):
        """Plan drawing of every door/window (frame, leaves and swing,
        glazing, sill), derived from its record."""
        from .architectural import _xdata, metadata
        from . import openings as OP
        from .fases import fase_efectiva
        msp=document.doc.modelspace()
        made=[]
        muros={m['id']:m for e in msp if (m:=metadata(e)or{}).get('kind')=='wall'}
        for wid,ops in getattr(self,'opening_records',{}).items():
            spec=self.opening_specs.get(wid)
            if spec is None:
                continue
            for o in ops:
                capa=self._capa_de_fase(document, OP.SYMBOL_LAYER,
                                        fase_efectiva(o, muros.get(wid), estricta=False))
                try:
                    simbolo=OP.plan_symbol(spec,o)
                except ValueError as exc:
                    # un registro imposible (editado a mano, importado) no
                    # puede impedir regenerar todo el dibujo: se avisa y se
                    # deja sin símbolo; ARQVALIDAR lo señala (revisión 24-11)
                    self.issues.append(f"{o.get('name') or OP.NAMES.get(o.get('type'),'Carpintería')}: "
                                       f"sin símbolo en planta ({exc})")
                    continue
                for item in simbolo:
                    attribs={'layer':capa}
                    if item[0]=='line':
                        d=msp.add_line(item[1],item[2],dxfattribs=attribs)
                    elif item[0]=='poly':
                        d=msp.add_lwpolyline(item[1],close=item[2],dxfattribs=attribs)
                    else:
                        d=msp.add_arc(item[1],item[2],item[3],item[4],dxfattribs=attribs)
                    _xdata(msp,d,{'kind':'opening_symbol','schema':1,'opening_id':o['id']})
                    made.append(d)
        return made
    def _apply_spaces(self,document,which):
        from .architectural import _xdata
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
        from .architectural import metadata,_xdata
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
    def _asegurar_capa_contorno(self, document, nombre, color=8, linetype='Continuous'):
        from core.layers import DeleteLayerCommand, NewLayerCommand

        if nombre in document.doc.layers:
            return
        if nombre in self.capas_contorno:
            # Rehacer enlaza la misma capa, con su identidad y propiedades.
            self.capas_contorno[nombre].undo(document)
        else:
            if linetype not in document.doc.linetypes:
                linetype = 'Continuous'
            NewLayerCommand(nombre, color=color, linetype=linetype).do(document)
            capa = document.doc.layers.get(nombre)
            from .fases import CAPAS, DESCRIPCIONES
            fase = next((f for f, c in CAPAS.items() if c == nombre), None)
            if fase is not None:
                capa.description = DESCRIPCIONES[fase]
            self.capas_contorno[nombre] = DeleteLayerCommand(nombre)
        self.capas_contorno_aplicadas.append(self.capas_contorno[nombre])

    def _capa_de_fase(self, document, prefijo, fase):
        """La capa del trazo según su fase de reforma (fases.py); la crea."""
        from .fases import CAPAS, COLORES, TIPOS_LINEA
        if fase not in CAPAS:
            return prefijo
        self._asegurar_capa_contorno(document, CAPAS[fase], color=COLORES[fase],
                                     linetype=TIPOS_LINEA[fase])
        return CAPAS[fase]

    def _new_lines(self,document,segments,display_level_id=None):
        msp = self.space(document)
        from .architectural import _xdata
        made=[]
        from .architectural import metadata
        from .wall_categories import category,layer_name
        from .fases import fase, fase_comun
        records={m['id']:m for e in msp if (m:=metadata(e)or{}).get('kind')=='wall'}
        for item in segments:
            ids=item[5] if item[0]=='arc' else item[3]
            layers=sorted({layer_name(category(records.get(i,{})),msp.doc.layers) for i in ids}) or ['ARQ-MUROS']
            for layer in layers:
                self._asegurar_capa_contorno(document, layer)
            layer=self._capa_de_fase(document, layers[0],
                                     fase_comun(fase(records.get(i), estricta=False) for i in ids))
            if item[0]=='arc':
                _k,c,r,t0,t1,ids=item[:6]
                e=msp.add_arc(c,r,t0,t1,dxfattribs={'layer':layer})
            else:
                _k,a,b,ids=item
                e=msp.add_line(a,b,dxfattribs={'layer':layer})
            self.added.append(e)        # journalled at once: a failure further on removes it
            _xdata(msp,e,{'kind':'junction_edge','schema':3,'wall_ids':ids,**({'display_level_id':display_level_id}if display_level_id else{})})
            made.append(e)
        return made
    def _write_meta(self,document,which):
        from .architectural import _xdata
        msp=document.doc.modelspace()
        from .frame import FRAME_APPID
        items=self.sync if which=='new' else list(reversed(self.sync))
        for e,old,new,old_frame in items:
            if e.is_alive:
                if new.get('kind') in ('furniture', 'stair', 'ramp', 'elevator', 'drain') and e.dxftype() == 'INSERT':
                    from ezdxf.math import Vec3
                    actual = e.ocs().to_wcs(e.dxf.insert)
                    suelo = (new['base'] - new.get('level_offset', 0) if which == 'new'
                             else self.suelos_bloques[e.dxf.handle])
                    e.dxf.insert = e.ocs().from_wcs(Vec3(actual.x, actual.y, suelo))
                _xdata(msp,e,new if which=='new' else old)
                if which!='new' and old_frame is not None:
                    # back to the frame IngeCAD's transformation left, so its
                    # own undo (it applies the inverse) finds it as it was
                    marco = self.marcos_deshacer.get(e.dxf.handle, old_frame)
                    e.set_xdata(FRAME_APPID, marco)
    def _group_lines(self,document):
        from .architectural import metadata
        from . import sync as SY
        SY.vaciar_grupos(document.doc)
        by_wall={}
        for e in self.added:
            for ident in (metadata(e) or {}).get('wall_ids') or []:
                by_wall.setdefault(ident,[]).append(e)
        preferred = self.group_handles if self.group_handles is not None else self.old_group_handles
        self.groups=SY.build_wall_groups(document.doc,by_wall,preferred)
        # a steel or covered column: its outline + the drawn profile, one pick
        details={}
        for e in self.added_labels:
            md=metadata(e) or {}
            cid=md.get('column_id') or md.get('opening_id')
            if cid: details.setdefault(cid,[]).append(e)
        for e in self._current(document.doc.modelspace(),'opening'):
            m=metadata(e)
            if m.get('id') in details:
                name=SY.GROUP_PREFIX+str(e.dxf.handle).upper()
                SY.create_group(document.doc,name,[e,*details[m['id']]],
                                f"{m.get('name') or 'Carpinteria'} BIM {m['id'][:8]} (Arquitectura)",handle=preferred.get(name))
                self.groups.append(name)
        for e in self._current(document.doc.modelspace(),'column'):
            m=metadata(e)
            if m.get('id') in details:
                name=SY.GROUP_PREFIX+str(e.dxf.handle).upper()
                SY.create_group(document.doc,name,[e,*details[m['id']]],
                                f"{m.get('name') or 'Pilar'} BIM {m['id'][:8]} (Arquitectura)",handle=preferred.get(name))
                self.groups.append(name)
        self.group_handles = {name: group.dxf.handle for name, group in SY.arq_groups(document.doc)}
        # Un muro borrado no deja un grupo vacío en la lista. El diario conserva
        # el objeto sin destruirlo: BORRA lo necesita para devolver sus miembros.
        diccionario = document.doc.rootdict.get('ACAD_GROUP')
        if diccionario is not None:
            for nombre, grupo in SY.arq_groups(document.doc):
                if not list(grupo):
                    diccionario.discard(nombre)
    def _new_elevators(self, document):
        """Símbolo de cada ascensor en las paradas por encima de la de su INSERT."""
        from . import ascensores as AS
        from .architectural import _xdata
        from .levels import load

        msp = document.doc.modelspace()
        catalogo = load(document.doc)
        # Antes de repartir capas por planta todas se dibujan juntas: basta el símbolo del INSERT.
        if not catalogo.get('layer_managed'):
            return []
        niveles, hechos = catalogo['levels'], []
        for entidad in self._current(msp, AS.KIND):
            try:
                datos = AS.leer(entidad)
            except ValueError as exc:
                self.issues.append(str(exc))
                continue
            for cota in AS.paradas(datos, [float(n['elevation']) for n in niveles])[1:]:
                nivel = next((n for n in niveles if abs(float(n['elevation']) - cota) <= AS.TOL_PARADA), None)
                if nivel is None:
                    continue        # sin planta en esa cota no hay plano en el que dibujarlo
                for trazo in AS.simbolo(datos):
                    dibujo = msp.add_lwpolyline([AS.a_planta(datos, p) for p in trazo['points']], close=trazo['closed'],
                                                dxfattribs={'layer': entidad.dxf.layer.partition('@')[0]})
                    _xdata(msp, dibujo, {'kind': 'elevator_symbol', 'schema': 1, 'elevator_id': datos['id'],
                                         'display_level_id': nivel['id']})
                    hechos.append(dibujo)
        return hechos
    def _new_drains(self, document):
        """Rótulo de cada bajante en todas sus plantas, y su símbolo por encima de la de su INSERT."""
        from . import bajantes as BA
        from .architectural import _xdata
        from .levels import load

        if not self.bajantes:
            return []
        msp = document.doc.modelspace()
        catalogo = load(document.doc)
        hechos = []
        for entidad in self.bajantes:
            try:
                datos = BA.leer(entidad)
            except ValueError as exc:
                self.issues.append(str(exc))
                continue
            capa = entidad.dxf.layer.partition('@')[0]
            texto, punto = BA.rotulo(datos)
            # Antes de repartir capas por planta todas se dibujan juntas: basta un rótulo.
            cotas = BA.plantas(datos, [float(n['elevation']) for n in catalogo['levels']]) \
                if catalogo.get('layer_managed') else []
            niveles = [primero((n for n in catalogo['levels'] if float(n['elevation']) == c), "el nivel no figura en el catálogo de niveles") for c in cotas] or [None]
            for orden, nivel in enumerate(niveles):
                comun = {'schema': 1, 'drain_id': datos['id'], **({'display_level_id': nivel['id']} if nivel else {})}
                rotulo = msp.add_text(texto, height=BA.ROTULO, dxfattribs={'layer': capa, 'insert': punto})
                _xdata(msp, rotulo, {'kind': 'drain_label', **comun})
                hechos.append(rotulo)
                if orden == 0:
                    continue
                for trazo in BA.simbolo(datos):
                    dibujo = msp.add_lwpolyline([BA.a_planta(datos, p) for p in trazo['points']], close=trazo['closed'],
                                                dxfattribs={'layer': capa})
                    _xdata(msp, dibujo, {'kind': 'drain_symbol', **comun})
                    hechos.append(dibujo)
        return hechos
    def _new_details(self,document):
        """Plan drawing of what is inside a column's outline: the steel
        profile(s), or the concrete section inside its covering."""
        from .architectural import metadata,_xdata
        from .sections import column_geometry
        msp=document.doc.modelspace()
        made=[]
        for e in self._current(msp,'column'):
            m=metadata(e)
            if m.get('shape')!='steel' and not float(m.get('cover') or 0):
                continue
            try:
                secs=column_geometry(m['center'],m)['sections']
            except (ValueError, KeyError, TypeError) as exc:
                self.issues.append(f"Pilar {m.get('name') or m['id'][:8]}: sin detalle en planta ({exc})")
                continue
            for sec in secs:
                d=msp.add_lwpolyline(sec,close=True,dxfattribs={'layer':e.dxf.layer})
                _xdata(msp,d,{'kind':'column_detail','schema':1,'column_id':m['id']})
                made.append(d)
            from .recubrimientos_pilar import capas_geometricas
            from .geom import polygon as poligonos
            cota = float(m.get('base', 0)) + 1e-7
            for papel, franjas in capas_geometricas(m, self.result).items():
                for franja in franjas:
                    if not franja['base'] <= cota < franja['base'] + franja['height']:
                        continue
                    capa = 'ARQ-AISLAMIENTOS' if papel == 'INSULATION' else 'ARQ-PARTICIONES'
                    for exterior, huecos in poligonos.merge(franja['pieces']):
                        for contorno in [exterior, *huecos]:
                            # El DXF puede traer solo los portadores. Cada capa nace
                            # al dibujarla y comparte el diario reversible de contornos.
                            color = 3 if papel == 'INSULATION' else 8
                            self._asegurar_capa_contorno(document, capa, color=color)
                            detalle = msp.add_lwpolyline(contorno, close=True, dxfattribs={'layer': capa})
                            _xdata(msp, detalle, {'kind': 'column_detail', 'schema': 1,
                                                'column_id': m['id'], 'cover_role': papel,
                                                'material': franja['material']})
                            made.append(detalle)
        return made
    def _do(self,document):
        import copy
        from .architectural import metadata,WALL_LAYER
        msp=self.space(document)
        first=self.removed is None
        # what there was before, to leave it exactly so if anything fails (0006)
        baseline_handles={e.dxf.handle for e in msp}
        baseline_layers={layer.dxf.name for layer in document.doc.layers}
        if first:
            from . import sync as SY
            self.removed=self._current(msp)
            self.opening_edits=[];self.orphans=[]
            self.old_groups=SY.snapshot_groups(document.doc)
            self.grupos_anteriores = dict(SY.arq_groups(document.doc))
            self.old_group_handles = {name: group.dxf.handle for name, group in SY.arq_groups(document.doc)}
            self.old_layer_off=document.doc.layers.get(WALL_LAYER).is_off() if WALL_LAYER in document.doc.layers else False
            self.sync_notes=[]
            from .frame import FRAME_APPID
            def _frame(e):
                try:
                    # El marco contiene vectores y también números escalares. Si se
                    # pierden estos últimos, Deshacer aplica dos veces el inverso.
                    if not e.has_xdata(FRAME_APPID):
                        return None
                    return [(t.code, copy.deepcopy(t.value)) for t in e.get_xdata(FRAME_APPID)]
                except ERRORES_ORDEN:
                    return None
            self.sync=[(e,copy.deepcopy(metadata(e)),new,_frame(e))
                       for e,new in SY.sync_changes(document.doc, notes=self.sync_notes, marcos=self.marcos_operacion)]
            self.suelos_bloques = {e.dxf.handle: e.ocs().to_wcs(e.dxf.insert).z
                                     for e, _anterior, nuevo, _marco in self.sync
                                     if nuevo.get('kind') in ('furniture', 'stair', 'ramp', 'elevator', 'drain') and e.dxftype() == 'INSERT'}
            # Rehacer puede recrear el eje con otro manejador CAD. Su identidad BIM
            # debe ser la de la primera copia, antes de derivar sus caras y vínculos.
            for entidad, anterior, nuevo, marco in self.sync:
                identidad = self.identidades_copias.get(entidad.dxf.handle)
                if identidad is not None:
                    nuevo.update(copy.deepcopy(identidad))
            SY.vincular_copias(self.sync)
            # Las bajantes se leen en el mismo recorrido del dibujo que los detalles por retirar.
            detalles = self._por_tipos(
                msp, ('space_label', 'column_detail', 'opening_symbol', 'opening_mark', 'elevator_symbol',
                      'drain_symbol', 'drain_label', 'drain'))
            self.bajantes = [e for e in detalles if metadata(e)['kind'] == 'drain']
            self.removed_labels = [e for e in detalles if metadata(e)['kind'] != 'drain']
            from .architectural import OPENING_LAYER
            from .capas_dxf import capa as _capa
            _huecos = _capa(document.doc, OPENING_LAYER)
            self.old_opening_layer_off = _huecos.is_off() if _huecos is not None else None
        completado = False
        try:
            self._write_meta(document,'new')
            if first:
                # v1.6: one footprint per element from geom.junctions (the same
                # polygons go to IngeTrazo through exchange.py). CAD axes first.
                from .exchange import read_model
                from .geom import junctions as J
                self.avisos_recubrimiento = []
                records, columns, _ops, issues = read_model(
                    document.doc, strict=False, avisos_recubrimiento=self.avisos_recubrimiento)
                specs = J.walls_from_records(records)
                from .geom.bands import solve_records
                from . import particiones_virtuales as VP
                result = solve_records(records, columns, VP.read(document.doc))   # by height bands
                from .superficies import useful_result
                self.useful = useful_result(specs, columns, records=records,
                                            partitions=result.virtual_partitions)
                from .parameters_arq import general_options
                self.by_use = general_options(document.doc)["usar_usos"]
                self.issues = issues + result.warnings + getattr(self,'sync_notes',[])
                self.result = result
                self._plan_columns(document, columns)
                walls = [w for w in result.walls.values() if w["area"] > 0]
                self._plan_openings(document,records)
                segments = J.plan_items(result, self._opening_cuts())
                from .levels import load
                from .geom import spaces as SP
                data=load(document)
                self.level_segments=None
                if data.get('layer_managed'):
                    self.level_segments=[(lv['id'],J.plan_items(SP.network_at(result,lv['elevation']+1e-7),
                        self._cortes_de_planta(document.doc,lv,dict(records))))for lv in data['levels']]
                frentes_completos = {
                    ident for ident, huecos in self.opening_records.items()
                    if any(hueco.get('cabinet_mode') == 'tabique'
                           and hueco['offset'] <= 1e-7
                           and hueco['offset'] + hueco['width'] >= self.opening_specs[ident].length - 1e-7
                           for hueco in huecos)
                }
                if walls and not segments and not set(result.walls).issubset(frentes_completos):
                    raise ValueError('No se obtuvo contorno exterior: se conserva la geometría original')
                self.has_walls = bool(walls)
            self._apply_columns(document, 'new')
            from . import sync as SY
            SY.vaciar_grupos(document.doc)
            for e in self.removed:
                if e.is_alive and e.dxf.owner is not None:
                    msp.unlink_entity(e)
            for e in self.removed_labels:
                if e.is_alive and e.dxf.owner is not None:
                    msp.unlink_entity(e)
            for e in self.orphans:
                if e.is_alive and e.dxf.owner is not None:
                    msp.unlink_entity(e)
            self._apply_spaces(document,'new')
            self._apply_openings(document,'new')
            if first:
                self._plan_spaces(document, self.result)
                self._apply_spaces(document, 'new')
            from . import memoria_modelo
            from .memoria_plano import crear_rotulos
            if first and memoria_modelo.catalogo(document.doc)[0] is not None:
                _, self.memoria_change = memoria_modelo.preparar(document.doc)
            if self.memoria_change is not None:
                self.memoria_change.do(document)
                self.memoria_applied = True
            from .openings import SYMBOL_LAYER
            from core.layers import NewLayerCommand
            if self.orden_capa_simbolos is None and SYMBOL_LAYER not in document.doc.layers:
                # La capa derivada pertenece a esta regeneración y a su Deshacer.
                self.orden_capa_simbolos = NewLayerCommand(SYMBOL_LAYER, color=6)
            if self.orden_capa_simbolos is not None:
                self.orden_capa_simbolos.do(document)
                self.capa_simbolos_aplicada = True
            if first:
                if self.level_segments is None:self.added=self._new_lines(document,segments)
                else:
                    for ident,items in self.level_segments:self._new_lines(document,items,ident)
                self.added_labels=(self._new_labels(document)+self._new_details(document)
                                   +self._new_symbols(document)+crear_rotulos(document)
                                   +self._new_elevators(document)+self._new_drains(document))
            else:
                for nombre in self.capas_contorno:
                    self._asegurar_capa_contorno(document, nombre)
                for e in self.added+self.added_labels:
                    msp.add_entity(e)
            self._group_lines(document)
            from .level_layers import RouteLevels
            if self.layer_routes is None:self.layer_routes=RouteLevels()
            self.layer_routes.do(document)
            from .capas_dxf import capa as _capa
            if self.has_walls and _capa(document.doc, WALL_LAYER) is not None:
                _capa(document.doc, WALL_LAYER).off()
            from .architectural import OPENING_LAYER
            if getattr(self,'opening_records',None) and _capa(document.doc, OPENING_LAYER) is not None:
                _capa(document.doc, OPENING_LAYER).off()
            self.removed_handles=[e.dxf.handle for e in self.removed]
            self.new_count=len(self.added)
            document.dirty=True
            completado = True
        finally:
            if not completado:
                # A failed derived update must not leave the model invisible
                # nor half-synchronised: whatever was created before the failure
                # goes too (also what a helper made but did not hand back).
                for entity in list(msp):
                    if (entity.dxf.handle not in baseline_handles and entity not in self.added
                            and entity not in self.added_labels):
                        self.added_labels.append(entity)
                self._revert(document)
                fallos_capas=[]
                for layer in list(document.doc.layers):
                    if layer.dxf.name not in baseline_layers:
                        try:
                            document.doc.layers.remove(layer.dxf.name)
                        except ERRORES_ORDEN as exc:  # se informa abajo, sin ocultar el error original
                            fallos_capas.append(f'{layer.dxf.name}: {exc}')
                if fallos_capas:
                    import logging
                    logging.getLogger(__name__).warning('Capas no retiradas al revertir: %s', '; '.join(fallos_capas))
                if first:
                    for entity in self.added+self.added_labels:
                        if entity.is_alive and entity.dxf.get('owner') is None:
                            document.doc.entitydb.delete_entity(entity)
                    self.added=[];self.added_labels=[]
                    self.removed=None
    def _revert(self,document):
        from .architectural import WALL_LAYER
        from . import sync as SY
        msp=self.space(document)
        if self.layer_routes is not None:self.layer_routes.undo(document)
        SY.vaciar_grupos(document.doc)
        anteriores = {nombre for nombre, miembros, descripcion in self.old_groups or ()}
        for nombre, grupo in SY.arq_groups(document.doc):
            if nombre not in anteriores:
                document.doc.groups.delete(nombre)
        for e in self.added+self.added_labels:
            if e.is_alive and e.dxf.owner is not None:
                msp.unlink_entity(e)
        if self.capa_simbolos_aplicada:
            self.orden_capa_simbolos.undo(document)
            self.capa_simbolos_aplicada = False
        for e in (self.removed or [])+getattr(self,'removed_labels',[]):
            if e.is_alive and e.dxf.owner is None:
                msp.add_entity(e)
        if self.memoria_applied:
            self.memoria_change.undo(document)
            self.memoria_applied = False
        self._apply_spaces(document,'old')
        self._apply_openings(document,'old')
        for e in self.orphans:
            if e.is_alive and e.dxf.owner is None:
                msp.add_entity(e)
        from .architectural import OPENING_LAYER
        if OPENING_LAYER in document.doc.layers and self.old_opening_layer_off is not None:
            layer=document.doc.layers.get(OPENING_LAYER)
            layer.off() if self.old_opening_layer_off else layer.on()
        db=document.doc.entitydb
        for name,handles,desc in self.old_groups or []:
            grupo = self.grupos_anteriores.get(name)
            if grupo is not None and grupo.is_alive and name not in document.doc.groups:
                document.doc.rootdict['ACAD_GROUP'][name] = grupo
            SY.create_group(document.doc,name,[db.get(h) for h in handles],desc,handle=self.old_group_handles.get(name))
        if WALL_LAYER in document.doc.layers and self.old_layer_off is not None:
            layer=document.doc.layers.get(WALL_LAYER)
            layer.off() if self.old_layer_off else layer.on()
        self._apply_columns(document, 'old')
        if self.sync:
            self._write_meta(document,'old')
        self.removed_handles=[e.dxf.handle for e in self.added if e.is_alive]
        for retirar in reversed(self.capas_contorno_aplicadas):
            if retirar.layer_name in document.doc.layers:
                retirar.do(document)
        self.capas_contorno_aplicadas = []
        document.dirty=True
    def undo(self,document):
        self._revert(document)
        if self.cubiertas is not None:
            self.cubiertas.undo(document)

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


def _MIDDLE_CENTER():
    from ezdxf.enums import TextEntityAlignment
    return TextEntityAlignment.MIDDLE_CENTER


def sync_report(cmd):
    """Human summary of what UNIONESARQ repaired before regenerating."""
    copies=sum(1 for _e,o,n,_f in (cmd.sync or []) if (o or {}).get('id')!=n.get('id'))
    moved=len(cmd.sync or [])-copies
    return copies, moved, len(getattr(cmd,'groups',[]) or [])
