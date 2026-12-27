# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: regeneracion carpinterias; participa en el mismo diario de regeneración atómica.
from __future__ import annotations
from .geom.soldadura import TOLERANCIA
from .architectural import marco_guardado, restaurar_marco


def hueco_espejado(host, s, pts):
    """¿La polilínea portadora del hueco va en sentido contrario al muro? Se
    compara con la TANGENTE LOCAL en la estación ``s`` (``host.tangent(s)``), no
    con la cuerda ``host.u``: en un muro curvo de barrido amplio la cuerda puede
    ir en sentido contrario cerca de los extremos sin que la carpintería esté
    espejada, y compararla con la cuerda volteaba su mano sin motivo."""
    dx, dy = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
    tx, ty = host.tangent(s)
    return dx * tx + dy * ty < 0

# Alias interno conservado para los módulos que aún usan este nombre.
_hueco_espejado = hueco_espejado


class RegeneracionCarpinterias:
    """Métodos especializados; el comando dueño inicializa y revierte su diario."""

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
        from .architectural import guardar_datos_bim as _xdata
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
        from .architectural import guardar_datos_bim as _xdata, metadata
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
