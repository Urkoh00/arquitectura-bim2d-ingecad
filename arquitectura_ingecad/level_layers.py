# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Estados de los niveles (encendido, inutilizado, bloqueado) sobre las capas nativas de
#   IngeCAD, y el selector de nivel de la barra.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Level controls backed exclusively by native DXF layer states."""
import hashlib
import json

from core.commands import Command
from .architectural import metadata
from .levels import load
from .identidad_plugin import IDENTIFICADOR
from .incidencias_ejecucion import ERRORES_ORDEN
from .incidencias_ejecucion import primero
from .indice_orden import entidades as entidades_de_orden, memoria_lectura


def suffix(datos, ident):
    """Sufijo legible de las capas del nivel: ``@`` y su código (``@P00``)."""
    codigo=next((v['codigo'] for v in datos['levels'] if v['id']==ident),None)
    # Un nivel que no está en el catálogo (elemento traído de otro dibujo) no tiene
    # capas propias: se devuelve el sufijo anterior, que no las encuentra, en vez de
    # abortar la creación con un StopIteration que ningún ``except ValueError`` captura.
    return '@'+codigo if codigo is not None else sufijo_anterior(ident)


def sufijo_anterior(ident):
    """Sufijo de las versiones hasta la 1.49.07: 12 cifras del SHA-256 del id.
    Solo se lee, para renombrar esas capas la próxima vez que se repartan."""
    return '@'+hashlib.sha256(ident.encode()).hexdigest()[:12]


def capa_de_nivel(capas, datos, prefijo, ident):
    """Nombre de la capa existente del nivel para ``prefijo`` (nueva o anterior), o None."""
    for nombre in (prefijo+suffix(datos, ident), prefijo+sufijo_anterior(ident)):
        if nombre in capas:
            return nombre
    return None


def names(document, ident):
    finales = (suffix(load(document), ident), sufijo_anterior(ident))
    return [ly.dxf.name for ly in document.doc.layers if ly.dxf.name.endswith(finales)]


def state(document, ident):
    layers=[document.doc.layers.get(n) for n in names(document,ident)]
    if not layers:return {'on':True,'frozen':False,'locked':False}
    def common(values):return values[0] if all(v==values[0]for v in values) else None
    return {key:common([getattr(ly,method)() for ly in layers]) for key,method in
            (('on','is_on'),('frozen','is_frozen'),('locked','is_locked'))}


def require_new(drawing, record):
    from .levels import bind
    if not load(drawing).get('layer_managed'):return
    record=bind(drawing,record)
    ident=record.get('level_id')
    if record.get('kind')=='opening' and record.get('wall_id'):
        wall=next((metadata(e) for e in drawing.modelspace() if (metadata(e)or{}).get('id')==record['wall_id']),{})
        ident=opening_level(drawing,record,wall)['id']
    if ident:
        doc=type('Drawing',(),{'doc':drawing})()
        st=state(doc,ident)
        if st['locked'] is not False or st['frozen'] is not False or st['on'] is not True:
            raise ValueError('El nivel de destino está apagado, inutilizado, bloqueado o tiene estados mixtos')


def _any_locked(document):
    """Fast exit: with no locked layer nothing can be protected."""
    return any(ly.is_locked() for ly in document.doc.layers)


def require_unlocked(document, entity, snapshot=None):
    """``snapshot``: the locked_snapshot already taken by the caller, so a
    command with many entities scans the drawing once, not once per entity."""
    if not _any_locked(document):return
    if snapshot is None:snapshot=locked_snapshot(document)
    if (entity.dxf.layer in document.doc.layers and document.doc.layers.get(entity.dxf.layer).is_locked())or entity.dxf.handle in snapshot:
        raise ValueError('El elemento pertenece a una capa o nivel bloqueado')


def locked_snapshot(document):
    if not _any_locked(document):return {}
    rows=[(e,metadata(e)or{})for e in document.doc.modelspace()]
    ids=set()
    for e,m in rows:
        if e.dxf.layer not in document.doc.layers or not document.doc.layers.get(e.dxf.layer).is_locked():continue
        if m.get('id'):ids.add(m['id'])
        ids.update(m.get('wall_ids')or[])
        if m.get('kind') != 'furniture':
            ids.update(m[k]for k in ('opening_id','space_id','column_id','roof_id')if m.get(k))
    return {e.dxf.handle:fingerprint(e) for e,m in rows
            if m.get('kind')in('wall','column','opening','space','slab','roof','furniture','stair','ramp','elevator','drain') and
            (m.get('id')in ids or m.get('wall_id')in ids)}


def fingerprint(entity):
    points=list(entity.get_points()) if entity.dxftype()=='LWPOLYLINE' else None
    return json.dumps([entity.dxf.all_existing_dxf_attribs(),points,metadata(entity)],sort_keys=True,default=str)


def check_locked(document, before):
    for handle,old in before.items():
        entity=document.doc.entitydb.get(handle)
        if entity is None or not entity.is_alive or entity.dxf.owner is None or fingerprint(entity)!=old:
            raise ValueError('La operación modificaría elementos de una capa o nivel bloqueado')


def _estado_capa_nueva(capas, prefijo, estado_nivel, tiene_capas_nivel):
    """Resuelve los mismos estados nativos al crear y al designar una capa."""
    estado = estado_nivel
    if not tiene_capas_nivel and prefijo in capas:
        capa_base = capas.get(prefijo)
        estado = {
            'on': capa_base.is_on(),
            'frozen': capa_base.is_frozen(),
            'locked': capa_base.is_locked(),
        }
    # Un estado mixto no impone un valor a la categoría nueva, como al crearla.
    return {
        'on': estado['on'] is not False,
        'frozen': estado['frozen'] is True,
        'locked': estado['locked'] is True,
    }


class RouteLevels(Command):
    """Assign native layers to sources and their representations; exact undo."""
    name='ARQ capas de nivel'
    needs_regen=True
    def __init__(self):self.before=[];self.created=[];self.descriptions={};self.retiradas=[]
    def do(self, document):
        from .indice_orden import lectura

        # Solo se reasignan capas; no cambia el catálogo ni los datos BIM.
        with lectura(document.doc):
            return self._aplicar(document)

    def _aplicar(self,document):
        data=load(document)
        if not data.get('layer_managed'):return
        catalog={lv['id']:lv for lv in data['levels']}
        oldstates={i:state(document,i) for i in catalog}
        existing_levels={i:bool(names(document,i))for i in catalog}
        sources={m['id']:(e,m) for e in entidades_de_orden(document.doc) if (m:=metadata(e)or{}).get('id')}
        anteriores={}
        def ensure(prefix,ident):
            target=prefix+suffix(data,ident)
            if target not in document.doc.layers:
                anterior=prefix+sufijo_anterior(ident)
                if anterior in document.doc.layers:
                    # Capa con el nombre anterior (@ y 12 cifras): la nueva hereda
                    # sus propiedades y estados; la anterior se retira al quedar vacía.
                    vieja=document.doc.layers.get(anterior)
                    layer=document.doc.layers.new(target,dxfattribs=vieja.dxfattribs(drop={'handle','owner','name'}))
                    layer.transparency=vieja.transparency
                    anteriores[anterior]=target
                    self.created.append(target)
                else:
                    base=document.doc.layers.get(prefix)if prefix in document.doc.layers else None
                    attrs={'color':abs(base.dxf.color),'linetype':base.dxf.linetype,'lineweight':base.dxf.get('lineweight',-3),'plot':base.dxf.get('plot',1)}if base else {'color':8}
                    layer=document.doc.layers.new(target,dxfattribs=attrs)
                    layer.description='Nivel: '+catalog[ident]['name']
                    st = _estado_capa_nueva(
                        document.doc.layers, prefix, oldstates[ident], existing_levels[ident]
                    )
                    if st['on'] is False:layer.off()
                    if st['frozen'] is True:layer.freeze()
                    if st['locked'] is True:layer.lock()
                    self.created.append(target)
            layer=document.doc.layers.get(target)
            description='Nivel: '+catalog[ident]['name']
            if layer.description!=description:
                self.descriptions.setdefault(target,layer.description);layer.description=description
            return target
        self.before=[];self.created=[];self.descriptions={};self.retiradas=[]
        for ident in catalog:
            ensure('ARQ-MUROS',ident)
            # Toda capa anterior del nivel se renombra, aunque hoy no tenga elementos.
            for capa in list(document.doc.layers):
                nombre=capa.dxf.name
                if nombre.endswith(sufijo_anterior(ident)):
                    ensure(nombre[:-len(sufijo_anterior(ident))],ident)
        completado=False
        try:
            for e in document.doc.modelspace():
                m=metadata(e)or{};source=m;opening_ident=None;opening=None
                if m.get('kind')=='junction_edge':
                    ids=m.get('wall_ids')or[]
                    source=next((sources[i][1] for i in ids if i in sources),{})
                else:
                    key=next((m[k]for k in ('opening_id','space_id','column_id','roof_id','elevator_id','drain_id') if m.get(k)),None)
                    if key in sources and m.get('kind') != 'furniture':source=sources[key][1]
                if source.get('kind')=='opening':
                    opening=source
                    source=sources.get(source.get('wall_id'),(None,{}))[1]
                    opening_ident=opening_level(document.doc,opening,source)['id']
                    prefix='ARQ-CARPINTERIA-MARCAS' if m.get('kind')=='opening_mark' else 'ARQ-CARPINTERIA'
                elif source.get('kind')=='wall':
                    from .wall_categories import category,layer_name
                    prefix=layer_name(category(source),document.doc.layers)
                elif source.get('kind') == 'column' and m.get('cover_role') in ('CLADDING', 'INSULATION'):
                    prefix = 'ARQ-AISLAMIENTOS' if m['cover_role'] == 'INSULATION' else 'ARQ-PARTICIONES'
                else:prefix={'column':'ARQ-PILARES','space':'ARQ-RECINTOS','slab':'ARQ-FORJADOS','roof':'ARQ-CUBIERTAS','furniture':'ARQ-MOBILIARIO','stair':'ARQ-ESCALERAS','ramp':'ARQ-RAMPAS','elevator':'ARQ-ASCENSORES','drain':'ARQ-SANEAMIENTO'}.get(source.get('kind'))
                if prefix:prefix=_prefijo_fase(prefix,m,source,sources,opening)
                ident=m.get('display_level_id')or opening_ident or source.get('level_id')
                if not prefix or ident not in catalog:continue
                target=ensure(prefix,ident)
                invisible=e.dxf.get('invisible') if e.dxf.hasattr('invisible')else None
                self.before.append((e,e.dxf.layer,invisible))
                e.dxf.layer=target
                if m.get('kind')in('wall','opening'):e.dxf.invisible=1
            self._retirar_anteriores(document,anteriores)
            document.dirty=True
            completado=True
        finally:
            if not completado:self.undo(document)
    def _retirar_anteriores(self,document,anteriores):
        """Pasa a la capa nueva lo que quede en cada capa anterior del espacio
        modelo y retira la anterior si ya nada la usa (Deshacer la repone)."""
        from ezdxf.entities import DXFGraphic
        doc=document.doc
        for anterior,nueva in sorted(anteriores.items()):
            for e in doc.modelspace():
                if e.dxf.layer==anterior:
                    self.before.append((e,anterior,e.dxf.get('invisible') if e.dxf.hasattr('invisible') else None))
                    e.dxf.layer=nueva
            en_uso=any(isinstance(e,DXFGraphic) and e.is_alive and e.dxf.layer==anterior
                       for e in doc.entitydb.values())
            if en_uso or doc.header.get('$CLAYER')==anterior:continue
            capa=doc.layers.get(anterior)
            self.retiradas.append((anterior,capa.dxfattribs(drop={'handle','owner','name'}),capa.transparency))
            doc.layers.remove(anterior)
    def undo(self,document):
        for nombre,atributos,transparencia in reversed(self.retiradas):
            if nombre not in document.doc.layers:
                capa=document.doc.layers.new(nombre,dxfattribs=atributos);capa.transparency=transparencia
        self.retiradas=[]
        for e,layer,invisible in self.before:
            if e.is_alive:
                e.dxf.layer=layer
                if invisible is None:e.dxf.discard('invisible')
                else:e.dxf.invisible=invisible
        for name,value in self.descriptions.items():
            if name in document.doc.layers:document.doc.layers.get(name).description=value
        for name in reversed(self.created):
            if name in document.doc.layers and not any(e.dxf.layer==name for e in document.doc.modelspace()):document.doc.layers.remove(name)
        document.dirty=True


def _prefijo_fase(prefix, m, source, sources, opening=None):
    """La capa de fase (fases.py) de una representación; ``prefix`` si no tiene.

    Los portadores del muro y de la carpintería no cambian de capa (son
    invisibles); sí sus contornos y símbolos, y la entidad propia del resto."""
    from .fases import CAPAS, fase, fase_comun, fase_efectiva
    kind = m.get('kind')
    if kind in ('wall', 'opening', 'opening_mark', 'space', 'space_label') or m.get('cover_role'):
        return prefix
    if kind == 'junction_edge':
        f = fase_comun(fase(sources.get(i, (None, {}))[1], estricta=False)
                       for i in m.get('wall_ids') or [])
    elif kind == 'opening_symbol' and opening is not None:
        f = fase_efectiva(opening, source, estricta=False)
    else:
        f = fase(source, estricta=False)
    return CAPAS.get(f, prefix)


def set_state(ctx, ident, prop, value):
    from .compat import require_document
    from .levels import catalog_steps
    from .transactions import SafeArchitecturalCommand
    from core.commands import DeferredCommand
    from core.layers import LayerPropertyCommand
    doc=require_document(ctx);data=load(doc)
    if ident not in {lv['id']for lv in data['levels']}:raise ValueError('Nivel inexistente')
    if prop not in ('on','frozen','locked') or type(value)is not bool:raise ValueError('Estado de nivel no válido')
    was_managed=bool(data.get('layer_managed'))
    data['layer_managed']=True
    def native(_):return SafeArchitecturalCommand('Estado de capas',[
        LayerPropertyCommand(n,prop,value)for n in names(doc,ident)])
    change=SafeArchitecturalCommand('ARQ estado de nivel',[
        *catalog_steps(doc,data),RouteLevels(),DeferredCommand('Capas nativas',native)])
    if was_managed:ctx.execute(change)
    else:
        # la primera activación reparte los contornos por nivel en la misma
        # operación, como el diálogo de niveles (revisión del 24-11)
        from .transactions import apply_architectural_change
        apply_architectural_change(ctx,change)


def barra_nativa():
    """True si IngeCAD coloca él mismo los controles del plugin (``BarControl``, nivel 3)."""
    try:
        from core.plugins import BarControl  # noqa: F401
    except ImportError:
        return False
    return True


def install_toolbar(ctx, *_):
    """Public 0.8 toolbar handle; on 0.7 the commands remain available.
    Con el nivel 3 del contrato no hace nada: el selector es un ``BarControl``."""
    if barra_nativa():return
    getter=getattr(ctx,'toolbar',None)
    if not callable(getter):return
    _monitor_toolbar(ctx)
    try:bar=getter(IDENTIFICADOR)
    except (AttributeError,TypeError):return
    if bar is None or bar.property('arq_levels_installed'):return
    from PySide6.QtCore import QTimer
    widget=selector_de_nivel(ctx,bar)
    bar.addWidget(widget);bar.setProperty('arq_levels_installed',True)
    bar._arq_level_controls=widget._arq_controles
    timer=QTimer(widget);timer.timeout.connect(widget._arq_controles['refresh']);timer.start(500)
    widget._timer=timer
    widget._arq_controles['refresh']()


def selector_de_nivel(ctx,padre=None):
    """El selector de nivel (nivel activo y estado de sus capas) como un widget.

    En IngeCAD con ``bar_controls`` (nivel 3 del contrato) el anfitrión lo coloca
    junto a la capa actual y llama a :func:`refrescar_selector` cuando cambian el
    dibujo, la selección o las capas: no hace falta temporizador. En IngeCAD 0.8 se
    añade a la barra propia del plugin y un temporizador lo refresca."""
    from PySide6.QtWidgets import QWidget,QHBoxLayout,QLabel,QComboBox,QToolButton
    widget=QWidget(padre);row=QHBoxLayout(widget);row.setContentsMargins(4,0,4,0)
    current_layer=QLabel();row.addWidget(current_layer)
    row.addWidget(QLabel('Nivel:'));combo=QComboBox();combo.setMinimumContentsLength(14);row.addWidget(combo)
    controls={}
    for prop,label in (('on','Encendido'),('frozen','Inutilizado'),('locked','Bloqueado')):
        button=QToolButton();button.setCheckable(True);button.setText(label);row.addWidget(button);controls[prop]=button
        def toggle(value,key=prop):
            try:set_state(ctx,combo.currentData(),key,value)
            except ValueError as exc:ctx.echo(str(exc))
            refresh()
        button.clicked.connect(toggle)
    def refresh():
        doc=ctx.document
        if doc is None:widget.setEnabled(False);return
        from .levels import CatalogoNivelesInvalido
        try:data=load(doc)
        except CatalogoNivelesInvalido as exc:
            # Sin traza cada 500 ms: la barra se desactiva y dice por qué.
            widget.setEnabled(False);widget.setToolTip(str(exc));return
        widget.setEnabled(True);widget.setToolTip('')
        from core.layers import current_layer_name
        current_layer.setText('Capa: '+current_layer_name(doc))
        wanted=[(lv['name'],lv['id'])for lv in data['levels']]
        if [(combo.itemText(i),combo.itemData(i))for i in range(combo.count())]!=wanted:
            combo.blockSignals(True);combo.clear()
            for text,ident in wanted:combo.addItem(text,ident)
            combo.blockSignals(False)
        if combo.currentData()!=data['active']:
            combo.blockSignals(True);combo.setCurrentIndex(max(0,combo.findData(data['active'])));combo.blockSignals(False)
        for prop,value in state(doc,data['active']).items():
            controls[prop].setChecked(value is True)
            words={'on':('Apagado','Encendido'),'frozen':('Utilizable','Inutilizado'),'locked':('Desbloqueado','Bloqueado')}
            controls[prop].setText(words[prop][value is True]+(' (mixto)' if value is None else ''))
            controls[prop].setToolTip('Estado nativo de capas'+(' (mixto)' if value is None else ''))
    def active(_):
        from .levels import apply
        data=load(ctx.document);data['active']=combo.currentData()
        try:apply(ctx,data)
        except ValueError as exc:ctx.echo(str(exc))
        refresh()
    combo.currentIndexChanged.connect(active)
    widget._arq_controles={'widget':widget,'active':combo,'current_layer':current_layer,**controls,'refresh':refresh}
    return widget


def refrescar_selector(_ctx,widget):
    """``BarControl.refresh``: el anfitrión avisa de que el dibujo o sus capas cambiaron."""
    controles=getattr(widget,'_arq_controles',None)
    if controles is not None:controles['refresh']()


def tagged(command,record):
    command.arq_record=record
    return command


def preflight(document,command,_snapshot=None):
    """Reject known locked edits before a derived command can touch groups.
    The locked snapshot is taken once for the whole command tree."""
    if _snapshot is None:_snapshot=locked_snapshot(document)
    if hasattr(command,'arq_record'):require_new(document.doc,command.arq_record)
    entity=getattr(command,'entity',None)
    if entity is not None and getattr(entity,'is_alive',False):
        require_unlocked(document,entity,_snapshot)
        before=getattr(command,'old_record',getattr(command,'before',{}))
        after=getattr(command,'new_record',getattr(command,'after',{}))
        if isinstance(before,dict)and isinstance(after,dict)and(before.get('level_id')!=after.get('level_id')or before.get('wall_category')!=after.get('wall_category')):
            require_new(document.doc,after)
    for entity in getattr(command,'entities',[]):
        if getattr(entity,'is_alive',False):require_unlocked(document,entity,_snapshot)
    for child in getattr(command,'commands',[]):preflight(document,child,_snapshot)


def target_available(drawing,record):
    """Geometric picking fallbacks must respect the native layer view too."""
    data=load(drawing)
    if not data.get('layer_managed'):return True
    lv=primero((v for v in data['levels']if v['id']==data['active']), "el nivel no figura en el catálogo de niveles")
    base=float(record.get('base',0));height=float(record.get('height',0))
    if not base-1e-8<=lv['elevation']<base+height-1e-8:return False
    from .wall_categories import category,layer_name
    prefix=layer_name(category(record),drawing.layers) if record.get('kind')=='wall' else 'ARQ-PILARES'
    name=capa_de_nivel(drawing.layers,data,prefix,lv['id'])
    if name is not None:
        layer = drawing.layers.get(name)
        return layer.is_on() and not layer.is_frozen() and not layer.is_locked()
    # El elemento puede nacer más abajo y atravesar la planta activa sin tener
    # todavía una capa de su categoría allí. Consultar no debe crear esa capa.
    documento = type('Drawing', (), {'doc': drawing})()
    estado = _estado_capa_nueva(
        drawing.layers, prefix, state(documento, lv['id']), bool(names(documento, lv['id']))
    )
    return estado['on'] and not estado['frozen'] and not estado['locked']


def before_command(ctx, event):
    # The public veto hook covers save/undo/close; it never vetoes them.
    install_toolbar(ctx)
    return None


_MONITOR_OWNER=object()


def _monitor_toolbar(ctx):
    """Discover a toolbar enabled later, through its public handle only.

    Timers are owned by Qt and hold weak host references; reload replaces the
    old monitor. This watches view availability, never stores layer state.
    """
    import weakref
    from PySide6.QtCore import QObject,QTimer
    from PySide6.QtWidgets import QApplication
    if not isinstance(ctx.host,QObject):return
    app=QApplication.instance()
    if app is None:return
    registry=getattr(app,'arquitectura_level_monitors',None)
    if registry is None:registry=app.arquitectura_level_monitors={}
    key=id(ctx.host);old=registry.get(key)
    if old is not None and old.arq_owner is _MONITOR_OWNER:return
    if old is not None:old.stop();old.deleteLater()
    host_ref=weakref.ref(ctx.host);context_type=type(ctx);owner=_MONITOR_OWNER
    try:echo_ref=weakref.WeakMethod(ctx.echo)
    except TypeError:echo_ref=lambda:None
    timer=QTimer(app);timer.arq_owner=_MONITOR_OWNER;registry[key]=timer
    def tick():
        import sys
        host=host_ref();alive=host is not None
        if alive:
            try:host.objectName()
            except (RuntimeError,ReferenceError):alive=False
        if not alive or getattr(sys.modules.get(__name__),'_MONITOR_OWNER',None)is not owner:
            timer.stop()
            if registry.get(key)is timer:registry.pop(key,None)
            timer.deleteLater();return
        try:
            fresh=context_type(host=host,echo=echo_ref()or(lambda _:None))
            install_toolbar(fresh)
        except ERRORES_ORDEN:  # a host change must not raise every tick
            timer.stop()
            if registry.get(key)is timer:registry.pop(key,None)
            timer.deleteLater()
    timer.timeout.connect(tick);timer.start(500)


@memoria_lectura
def opening_level(drawing,record,wall):
    """A hosted opening belongs to the floor at its actual elevation."""
    from .levels import KEY
    if KEY not in drawing.rootdict:
        return {'id':wall.get('level_id'),'name':wall.get('level')or'Planta baja','elevation':float(wall.get('base',0))}
    from .wall_constraints import resolve
    data=load(drawing);wall=resolve(wall,data,drawing)
    z=float(wall.get('base',0))+float(record.get('sill',0))
    from .amueblado_limites import nivel_hueco
    return nivel_hueco(drawing, wall, z, data)
