# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: panel «Propiedades de Arquitectura» en IngeTrazo: muestra y cambia tipos y medidas de los
#   elementos importados, los regenera con el código del plugin (arq_shared) y exporta el .arqcambios.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Extension-owned property panel and proposals; host source remains untouched."""
from __future__ import annotations
import copy,importlib.util,json,sys
from pathlib import Path

#: Lo que una acción de la extensión captura para avisar al usuario sin perderla;
#: el mismo criterio que ERRORES_ORDEN en arquitectura_ingecad/incidencias_ejecucion.py
#: (un error de programación de otra clase no se oculta).
ERRORES_ACCION = (ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError,
                  RuntimeError, OSError, ImportError)


def shared():
    name='_arquitectura_shared'
    if name not in sys.modules:
        p=Path(__file__).with_name('arq_shared')
        spec=importlib.util.spec_from_file_location(name,p/'__init__.py',submodule_search_locations=[str(p)])
        module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return __import__(name+'.roundtrip_model',fromlist=['propose'])


def initialise(data):
    origin=copy.deepcopy(data.get('roundtrip'))
    if not origin:return None
    return {'origin':origin,'current':copy.deepcopy(origin),'contract':copy.deepcopy(data),'pending':[]}


def _sincronizador():
    from importlib import import_module
    if __package__:
        return import_module('._arqbim_sync',__package__)
    # Cargado suelto (pruebas, consola): su compañero está en la misma carpeta.
    nombre='_arquitectura_sync_suelto'
    if nombre not in sys.modules:
        spec=importlib.util.spec_from_file_location(nombre,Path(__file__).with_name('_arqbim_sync.py'))
        modulo=importlib.util.module_from_spec(spec);spec.loader.exec_module(modulo);sys.modules[nombre]=modulo
    return sys.modules[nombre]


def leer(app):
    """Los datos de la extensión en el documento, SIN copiarlos: solo para consultar.

    ``app.document_data`` convierte todo el modelo a JSON y lo vuelve a leer; con
    900 elementos tardaba casi dos segundos en cada cambio o selección. Quien
    vaya a modificar algo pide la copia con ``document_data``."""
    datos=getattr(getattr(app,'scene',None),'plugin_data',None)
    if datos is None:
        return app.document_data({})or{}
    return datos.get(getattr(app,'key','arquitectura_ingecad'))or{}


def walk(groups):
    for g in groups:
        yield g
        yield from walk(g.children or [])


def selected(app):
    # Build an ownership index only when the document changes, not every tick.
    stamp=(id(app.scene),getattr(app.scene,'version',0))
    cached=getattr(app,'_arq_selection_index',None)
    if cached is None or cached[0]!=stamp:
        index={}
        for root in app.scene.groups:
            key=((root.ext or {}).get('arquitectura_import')or{}).get('model_key')
            if not key:continue
            for g in walk([root]):
                rec=(g.ext or {}).get('arquitectura_ingecad')or{}
                ident=(rec.get('params')or{}).get('cabinet_id')or rec.get('source_id')
                if ident:index[g]=(key,ident)
        cached=(stamp,index);app._arq_selection_index=cached
    chosen={cached[1][g]for g in app.scene.selection if g in cached[1]}
    return next(iter(chosen))if len(chosen)==1 else (None,None)


#: Piezas que el intercambio deriva de una carpintería: su segunda carpintería
#: (``doble.segunda``) y sus sombras fijas (``exchange._sombras_fijas``).
PIEZAS_HUECO = ('-cuerpo', '-proteccion', '-doble', '-lamas', '-aletas', '-toldo')


def piezas(ident):
    """Identificadores de la escena que cambian al editar ``ident``."""
    return {ident, *(ident + sufijo for sufijo in PIEZAS_HUECO)}


def edit(app,key,ident,values,api,catalog=None):
    M=shared();stored=app.document_data({})          # ya es una copia
    model=stored['models'][key];state=model.get('editing')
    if state is None:raise ValueError('Reimporte el modelo con EXPORTARBIM actualizado para editarlo')
    current,pending=M.propose(state['current'],ident,values)
    if catalog is not None:current['catalog']=copy.deepcopy(catalog)
    if current==state['current']:return None
    pending=pending or ident in state['pending']
    contract=state['contract'] if pending else M.preview_contract(state['contract'],current,ident)
    replacements={};materials={}
    if not pending:
        scene=api.build_scene(contract,offset=stored.get('survey_offset'))
        replacements={g.ext['arquitectura_ingecad']['source_id']:g for g in scene.groups if g.ext['arquitectura_ingecad']['source_id']in piezas(ident)}
        materials=scene.materials
    registro = current['records'][ident]
    # La segunda carpintería y las sombras fijas cambian con el hueco: si la propuesta
    # ya no las trae, quedan marcadas como pendientes en lugar de desfasadas.
    familia = piezas(ident)
    state['current']=current;state['contract']=contract
    if pending and ident not in state['pending']:state['pending'].append(ident)
    from core.history import Command
    class Edit(Command):
        def do(self,scene):
            self.before=copy.deepcopy(scene.plugin_data);self.groups=[];self.materials=dict(scene.materials)
            completado=False
            try:
                roots=[g for g in scene.groups if((g.ext or {}).get('arquitectura_import')or{}).get('model_key')==key]
                if len(roots)!=1:raise ValueError('Contenedor de origen ausente o duplicado')
                for g in walk(roots):
                    source=((g.ext or {}).get('arquitectura_ingecad')or{}).get('source_id')
                    if source in replacements or source in familia or (registro['kind']=='opening'and source==registro['wall_id']):
                        self.groups.append((g,g.mesh,copy.deepcopy(g.ext),g.ifc))
                        if source in replacements:
                            new=replacements[source];g.mesh=new.mesh;g.ifc=new.ifc;g.ext={**g.ext,**new.ext}
                            # La propuesta es la nueva referencia: no es una edición manual.
                            g.ext['arquitectura_import']={**(g.ext.get('arquitectura_import')or{}),'geometry':_sincronizador().huella(new)}
                        if pending or source not in replacements and source!=registro.get('wall_id'):
                            g.ext={**g.ext,'arquitectura_pending':True}
                scene.materials.update(materials);scene.plugin_data['arquitectura_ingecad']=copy.deepcopy(stored);scene.version+=1
                completado=True
            finally:
                if not completado:self.undo(scene)
        def undo(self,scene):
            for g,mesh,ext,ifc in self.groups:g.mesh,g.ext,g.ifc=mesh,ext,ifc
            scene.plugin_data=copy.deepcopy(self.before);scene.materials=dict(self.materials);scene.version+=1
    command=Edit();app.viewport.history.execute(command)
    if app.viewport.history.last_error:raise ValueError(app.viewport.history.last_error)
    notify=getattr(app.viewport,'notify_scene_changed',None)
    if callable(notify):notify()
    app.viewport.update();return command


def aplicar_tipo(vals,t,r):
    """Vuelca un tipo de muro del catálogo sobre los valores: propaga
    `orden_capas` si el tipo lo trae y conserva la categoría del elemento cuando
    el tipo no la declara (no reclasifica a 'fachada' una partición/medianera)."""
    vals['layers']=t['layers']
    vals['wall_category']=t.get('wall_category',r.get('wall_category','fachada'))
    if 'orden_capas' in t:
        vals['orden_capas']=t['orden_capas']
    return vals


def entrada_muro(name,r,vals):
    """Entrada de catálogo para «Guardar como tipo» de un muro, con
    `wall_category` y, si existe, `orden_capas`, para no perderlos al reaplicar."""
    entry={'name':name.strip(),
           'layers':r.get('layers')or[[vals.get('thickness',r['thickness']),vals.get('material',r.get('material',''))]],
           'thickness':vals.get('thickness',r['thickness']),
           'material':vals.get('material',r.get('material','')),
           'wall_category':r.get('wall_category','fachada')}
    if 'orden_capas' in r:
        entry['orden_capas']=r['orden_capas']
    return entry


def estado_editable(app,key):
    """El `editing` (origin/current) del modelo a exportar, validado con un error
    claro: sin modelos, sin selección con varios, clave inexistente o sin edición."""
    models=leer(app).get('models')
    if not models:
        raise ValueError('No hay ningún modelo de Arquitectura cargado para exportar.')
    if key is None or key not in models:
        if len(models)==1:
            key=next(iter(models))
        else:
            raise ValueError('Seleccione el modelo cuyos cambios desea exportar.')
    editing=(models[key]or{}).get('editing')
    if not editing:
        raise ValueError('Ese modelo no tiene cambios de Arquitectura que exportar.')
    if _virtuales_movidas(models[key]):
        raise ValueError('Hay límites virtuales movidos en IngeTrazo y .arqcambios no los '
                         'transporta. Reprodúzcalos en IngeCAD antes de exportar los cambios.')
    return editing


def _virtuales_movidas(modelo):
    """Los límites virtuales movidos en IngeTrazo no tienen campo en arqcambios v1."""
    return (modelo.get('virtual_partitions') or []) != (modelo.get('virtual_partitions_origen') or [])


def comprobar_movidos(app,key):
    """.arqcambios no transporta geometría: un elemento movido a mano no puede salir como si nada."""
    nombres=[str(g.name) for root in app.scene.groups
             if key is None or((root.ext or {}).get('arquitectura_import')or{}).get('model_key')==key
             for g in _sincronizador().movidos(root)]
    if nombres:
        raise ValueError(f'Hay {len(nombres)} elementos movidos o editados a mano en IngeTrazo ('
                         +', '.join(nombres[:5])+('…' if len(nombres)>5 else '')
                         +') y .arqcambios no los transporta. Hágalo en IngeCAD, o reimporte el .arqbim para devolverlos a su sitio.')


def export_changes(app,key,path):
    state=estado_editable(app,key);comprobar_movidos(app,key)
    payload=shared().changes(state['origin'],state['current']);shared().validate_changes(payload)
    shared()  # carga el paquete compartido: su escritura usa un temporal único, nunca «.tmp» fijo
    abrir_atomico=__import__('_arquitectura_shared.escritura',fromlist=['abrir_atomico']).abrir_atomico
    with abrir_atomico(Path(path),modo_json=True) as fichero:
        fichero.write(json.dumps(payload,ensure_ascii=False,allow_nan=False,indent=2))
    return payload


def setup(app,api):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QComboBox,QFormLayout,QDoubleSpinBox,QSpinBox,QLineEdit,QPushButton,QFileDialog,QMessageBox,QInputDialog,QScrollArea
    widget=QWidget();box=QVBoxLayout(widget);status=QLabel('Seleccione un elemento de Arquitectura.');status.setWordWrap(True);box.addWidget(status)
    element=QComboBox();box.addWidget(element);typ=QComboBox();box.addWidget(typ)
    form=QFormLayout();box.addLayout(form);fields={};active=[None,None];last=[None]
    for name,label in [('width','Ancho (m)'),('height','Alto (m)'),('sill','Antepecho (m)'),('thickness','Espesor (m)'),('frame_width','Perfil (m)'),('frame_depth','Fondo de marco (m)'),('leaves','Hojas')]:
        spin=QSpinBox() if name=='leaves'else QDoubleSpinBox()
        if name!='leaves':spin.setDecimals(4)
        spin.setRange(0,128 if name=='leaves'else 10000);form.addRow(label,spin);fields[name]=spin
    operation=QComboBox();form.addRow('Apertura',operation);material=QLineEdit();form.addRow('Material',material)
    materials={}
    for k,label in [('frame_material','Material del marco'),('leaf_material','Material de las hojas'),('glass_material','Material del vidrio'),('body_material','Material del cuerpo')]:
        entry=QLineEdit();materials[k]=entry;form.addRow(label,entry)
    apply=QPushButton('Aplicar propuesta');save_type=QPushButton('Guardar como tipo…');export=QPushButton('Exportar cambios a IngeCAD…')
    for b in(apply,save_type,export):box.addWidget(b)
    box.addStretch(1)
    def state():
        key,ident=active
        if not key:return None
        return (leer(app).get('models',{}).get(key)or{}).get('editing')
    def read():
        st=state();r=st['current']['records'][active[1]]
        allowed=shared().WALL_FIELDS if r['kind']=='wall'else shared().OPEN_FIELDS
        vals={k:spin.value()for k,spin in fields.items()if k in allowed and k in r and spin.isEnabled() and spin.value()!=spin.property('original')}
        if 'leaves'in vals:vals['leaves']=int(vals['leaves'])
        if material.text()!=material.property('original'):vals['material']=material.text()
        vals.update({k:e.text()for k,e in materials.items()if e.isEnabled() and e.text()!=e.property('original')})
        if operation.currentData()is not None and operation.currentData()!=r.get('operation'):vals['operation']=operation.currentData()
        return vals
    def populate(*_):
        st=state();ident=element.currentData()
        if not st or ident not in st['current']['records']:return
        active[1]=ident;r=st['current']['records'][ident];kind=r['kind']
        status.setText(('Armario'if r.get('cabinet')else r.get('type','Muro'))+' · '+('IfcWall'if kind=='wall'else shared().OP.IFC[r['type']])+' · '+ident+ ('\nPendiente de sincronizar en IngeCAD: se actualizarán planta, encuentros y recintos.'if ident in st['pending']else ''))
        typ.blockSignals(True);typ.clear();typ.addItem('Tipo actual: '+(r.get('type_name')or 'sin nombre'),None)
        for t in st['current']['catalog']['wall'if kind=='wall'else 'opening']:
            if kind=='wall'or(t.get('type')==r.get('type')and bool(t.get('cabinet'))==bool(r.get('cabinet'))):typ.addItem(t['name'],t)
        typ.blockSignals(False)
        for k,spin in fields.items():spin.setEnabled(k in r and (k!='height'or r.get('height_constraint','fixed')=='fixed'));spin.setValue(float(r.get(k)or 0));spin.setProperty('original',spin.value())
        material.setText(r.get('material',''));material.setProperty('original',material.text());operation.clear()
        for k,e in materials.items():
            e.setEnabled(kind=='opening' and r.get('type')!='gap' and (k!='body_material'or bool(r.get('cabinet'))))
            role=k.removesuffix('_material');value=(r.get(k)or 'Madera')if role=='body'else shared().OP.part_material(r,role)
            e.setText(value);e.setProperty('original',e.text())
        if kind=='opening':
            M=shared()
            for op in M.OP.OPERATIONS[r['type']]:operation.addItem(M.OP.OPERATION_NAMES.get(op,op).capitalize(),op)
            operation.setCurrentIndex(max(0,operation.findData(r.get('operation'))))
    def refresh():
        key,ident=selected(app);token=(id(app.scene),key,ident,getattr(app.scene,'version',0))
        if token==last[0]:return
        last[0]=token;active[:]=[key,ident];st=state();element.blockSignals(True);element.clear()
        valid=bool(st and ident in st['current']['records']and st['current']['records'][ident]['kind']in('wall','opening'))
        for boton in (apply, save_type):
            boton.setEnabled(valid)
        # Exportar resuelve un modelo completo; no requiere designar uno de sus elementos.
        try:
            estado_editable(app, key)
        except ValueError:
            export.setEnabled(False)
        else:
            export.setEnabled(True)
        if valid:
            r=st['current']['records'][ident];choices=[ident]
            if r['kind']=='wall':choices += [i for i,v in st['current']['records'].items()if v.get('wall_id')==ident]
            for i in choices:
                v=st['current']['records'][i];element.addItem(v.get('name')or v.get('type')or 'Muro',i)
        else:
            modelo = leer(app).get('models', {}).get(key, {})
            error_virtual = modelo.get('virtual_partitions_error')
            if error_virtual:
                status.setText('Recintos pendientes: ' + error_virtual)
            elif any(p['id'] == ident for p in modelo.get('virtual_partitions', [])):
                status.setText('Límite virtual: al moverlo o editar sus vértices se actualizan sus recintos.')
            else:
                status.setText('Seleccione un muro o carpintería importados con la extensión actualizada.')
        element.blockSignals(False)
        if valid:populate()
    def choose(*_):
        t=typ.currentData()
        if not t:return
        vals={k:t[k]for k in('thickness','material')if k in t}if 'layers'in t else t['values']
        for k,v in vals.items():
            if k in fields:fields[k].setValue(float(v))
        material.setText(vals.get('material',material.text()))
        for k,e in materials.items():
            if k in vals:e.setText(vals[k])
        if vals.get('operation'):operation.setCurrentIndex(operation.findData(vals['operation']))
    def commit(new_type=False):
        try:
            vals=read();t=typ.currentData();st=state();r=st['current']['records'][active[1]];cat=None
            if t:
                vals['type_name']=t['name']
                if r['kind']=='wall':aplicar_tipo(vals,t,r)
                else:vals={**t['values'],**vals}
            if new_type:
                name,ok=QInputDialog.getText(widget,'Guardar tipo','Nombre del tipo')
                if not ok or not name.strip():return
                vals['type_name']=name.strip();candidate,_=shared().propose(st['current'],active[1],vals);r=candidate['records'][active[1]];cat=copy.deepcopy(st['current']['catalog']);group='wall'if r['kind']=='wall'else 'opening'
                entry=entrada_muro(name,r,vals)if group=='wall'else {'name':name.strip(),'type':r['type'],'cabinet':bool(r.get('cabinet')),'values':{k:v for k,v in {**r,**vals}.items()if k in shared().OPEN_FIELDS}}
                cat[group]=[v for v in cat[group]if v['name']!=entry['name']]+[entry]
            anterior = st['current']['records'][active[1]]
            edit(app,*active,vals,api,catalog=cat);last[0]=None;refresh()
            actual = state()['current']['records'][active[1]]
            if anterior.get('layers') and not actual.get('layers'):
                status.setText(status.text() + '\nAviso: se retiraron las capas porque no suman el nuevo espesor.')
        except ERRORES_ACCION as exc:QMessageBox.warning(widget,'Propuesta de Arquitectura',str(exc))
    def export_file():
        try:
            estado_editable(app,active[0]);comprobar_movidos(app,active[0])        # antes de pedir la ruta
            path,_=QFileDialog.getSaveFileName(widget,'Exportar cambios a IngeCAD','','Cambios (*.arqcambios)')
            if path:export_changes(app,active[0],str(Path(path).with_suffix('.arqcambios')))
        except ERRORES_ACCION as exc:QMessageBox.warning(widget,'Exportar cambios',str(exc))
    element.currentIndexChanged.connect(populate);typ.currentIndexChanged.connect(choose);apply.clicked.connect(lambda:commit());save_type.clicked.connect(lambda:commit(True));export.clicked.connect(export_file)
    scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(widget);scroll.setMinimumWidth(280)
    dock=app.add_panel('Propiedades de Arquitectura',scroll)
    app.on_document_changed(refresh)
    # Public API has no selection subscription in 0.6.1/0.6.2: a parented
    # timer reads public scene.selection; stops with the extension widget.
    timer=QTimer(widget);timer.setInterval(250);timer.timeout.connect(lambda:refresh()if widget.isVisible()else None);timer.start()
    app.add_menu_action('Exportar cambios a IngeCAD…',export_file)
    refresh();return widget
