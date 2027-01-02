# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Niveles del edificio (NIVELES, NIVELASIGNAR): catálogo guardado en el dibujo y referencias
#   estables de los elementos.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Document-owned BIM levels, native commands and stable references."""
from __future__ import annotations
import copy,json,math,re,uuid
from core.commands import Command
from .architectural import metadata
from .indice_orden import memoria_lectura

KEY='ARQ_BIM_LEVELS'
KINDS=('wall','column','space','slab','roof','furniture','stair','ramp','elevator','drain')
#: Código corto del nivel: da nombre a sus capas (ARQ-MUROS@P00).
PATRON_CODIGO=re.compile(r'^[A-Z0-9]{1,8}$')


def nivel_de_referencia(niveles):
    """El nivel más próximo a cota cero (la planta baja aunque no se llame así)."""
    return min(niveles, key=lambda nivel: (abs(nivel['elevation']), nivel['elevation'], nivel['id']))


def completar_codigos(niveles):
    """Da código a los niveles que no lo tienen, sin tocar los ya asignados.

    Desde el nivel de referencia hacia arriba, P00, P01…; por debajo, S01, S02…
    (sótanos). Un código ya usado se salta: un nivel añadido después nunca
    cambia el nombre de las capas de los demás."""
    usados={v['codigo'] for v in niveles if v.get('codigo')}
    referencia=nivel_de_referencia(niveles)['elevation']
    orden=sorted(niveles,key=lambda v:(v['elevation'],v['id']))
    arriba=[v for v in orden if v['elevation']>=referencia]
    abajo=[v for v in reversed(orden) if v['elevation']<referencia]
    for letra,grupo,inicio in (('P',arriba,0),('S',abajo,1)):
        for posicion,nivel in enumerate(grupo,inicio):
            if nivel.get('codigo'):continue
            numero=posicion
            while f'{letra}{numero:02d}' in usados:numero+=1
            nivel['codigo']=f'{letra}{numero:02d}';usados.add(nivel['codigo'])


def default_catalog(drawing):
    seed=str(drawing.header.get('$FINGERPRINTGUID',''))
    ident=uuid.uuid5(uuid.NAMESPACE_URL,'arqbim:'+seed+':ground').hex
    return {'schema':1,'active':ident,'levels':[{'id':ident,'name':'Planta baja','elevation':0.,'codigo':'P00'}]}


ORDINALES=('primera','segunda','tercera','cuarta','quinta','sexta','séptima','octava','novena','décima')


def nombre_planta(k):
    """Nombre habitual de la planta k (0 baja, negativa bajo rasante)."""
    if k==0:return 'Planta baja'
    if k<0:return f'Sótano {-k}'if k<-1 else 'Sótano'
    return f'Planta {ORDINALES[k-1]}'if k<=len(ORDINALES)else f'Planta {k}'


def generar_plantas(sobre,bajo=0,altura_libre=2.70,canto=0.30,*,cubierta=True,altura_sotano=None):
    """[(nombre, cota, canto)] de un edificio de ``sobre`` plantas sobre rasante (con la baja)
    y ``bajo`` sótanos. La cota de cada planta es la cara superior de su forjado, así que la
    altura de planta es la altura libre más el canto del forjado de encima. Con ``cubierta``
    se añade el nivel de la cubierta sobre la última planta."""
    if isinstance(sobre,bool)or isinstance(bajo,bool)or int(sobre)!=sobre or int(bajo)!=bajo:raise ValueError('Número de plantas entero')
    sobre,bajo=int(sobre),int(bajo)
    if not 1<=sobre<=60 or not 0<=bajo<=10:raise ValueError('Entre 1 y 60 plantas sobre rasante y hasta 10 sótanos')
    altura_sotano=altura_libre if altura_sotano is None else altura_sotano
    for valor in (altura_libre,canto,altura_sotano):
        if not math.isfinite(float(valor))or float(valor)<=0:raise ValueError('Alturas libres y canto positivos')
    salida=[(nombre_planta(-k),-k*(altura_sotano+canto),canto)for k in range(bajo,0,-1)]
    salida+=[(nombre_planta(k),k*(altura_libre+canto),canto)for k in range(sobre)]
    if cubierta:salida.append(('Cubierta',sobre*(altura_libre+canto),canto))
    return salida


def combinar_generadas(data,generadas):
    """El catálogo con las plantas generadas: un nivel que ya está a esa cota conserva su
    identidad y su código (sus capas y elementos) y toma el nombre y el canto; los demás se
    añaden. Los niveles existentes que no se generan se conservan."""
    nuevo=copy.deepcopy(data)
    for nombre,cota,canto in generadas:
        nivel=next((v for v in nuevo['levels']if abs(float(v['elevation'])-cota)<=1e-6),None)
        if nivel is None:
            nivel={'id':uuid.uuid4().hex,'elevation':cota};nuevo['levels'].append(nivel)
        otro=next((v for v in nuevo['levels']if v is not nivel and v['name'].casefold()==nombre.casefold()),None)
        if otro is not None:otro['name']=f"{otro['name']} ({otro['elevation']:g} m)"
        nivel.update(name=nombre,slab_thickness=canto)
    nuevo['levels'].sort(key=lambda v:float(v['elevation']))
    return validate(nuevo)


def validate(data):
    data=copy.deepcopy(data)
    if not isinstance(data,dict)or type(data.get('schema'))is not int or data['schema']!=1 or not isinstance(data.get('levels'),list)or not data['levels']:raise ValueError('Catálogo de niveles no válido')
    ids=set();names=set()
    for v in data['levels']:
        if not isinstance(v,dict)or not isinstance(v.get('name'),str):raise ValueError('Registro de nivel no válido')
        ident=v.get('id');name=str(v.get('name','')).strip()
        try:z=float(v.get('elevation',float('nan')))
        except (TypeError,ValueError):raise ValueError('Cota de nivel no numérica') from None
        if not isinstance(ident,str)or not ident or ident in ids or not name or name.casefold()in names or not math.isfinite(z):raise ValueError('Nivel duplicado, sin nombre/ID o cota no finita')
        ids.add(ident);names.add(name.casefold());v.update(name=name,elevation=z)
        if 'slab_thickness' in v:
            # Espesor genérico del forjado cuya cara superior es la cota de la planta.
            try:espesor=float(v['slab_thickness'])
            except (TypeError,ValueError):raise ValueError('Espesor genérico de forjado no numérico') from None
            if not math.isfinite(espesor) or espesor<=0:raise ValueError('El espesor genérico de forjado debe ser positivo y finito')
            v['slab_thickness']=espesor
    codigos=[v['codigo'] for v in data['levels'] if 'codigo' in v]
    if any(not isinstance(c,str) or not PATRON_CODIGO.match(c) for c in codigos) or len(codigos)!=len(set(codigos)):
        raise ValueError('Código de nivel no válido o repetido (A-Z y 0-9, hasta 8)')
    completar_codigos(data['levels'])
    if data.get('active')not in ids:raise ValueError('Nivel activo inexistente')
    return data


class CatalogoNivelesInvalido(ValueError):
    """El documento necesita recuperar un catálogo válido antes de exportarse."""


@memoria_lectura
def load(drawing):
    drawing = getattr(drawing, 'doc', drawing)
    if KEY not in drawing.rootdict:
        return default_catalog(drawing)
    try:
        record = drawing.rootdict.get(KEY)
        texto = ''.join(str(tag.value) for tag in record.tags if tag.code == 1)
        return validate(json.loads(texto))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as error:
        raise CatalogoNivelesInvalido(
            f'Catálogo de niveles inválido: {error}. '
            'Repare el catálogo restaurando una copia válida antes de exportar o modificar el modelo.'
        ) from error


def bind(drawing,record):
    """Optional linkage; reading an old document never writes a registry."""
    if record.get('kind') == 'roof':
        return record
    if record.get('kind')not in KINDS or KEY not in drawing.rootdict:return record
    data=load(drawing);byid={v['id']:v for v in data['levels']}
    level=byid.get(record.get('level_id'))
    if level is None:
        # validate() exige nombres únicos sin distinguir mayúsculas: la búsqueda, igual.
        nombre=str(record.get('level','')).casefold()
        level=next((v for v in data['levels']if v['name'].casefold()==nombre),None)
    if level is None and not record.get('level'):level=byid[data['active']]
    if level:
        record={**record,'level_id':level['id'],'level':level['name'],
                'level_offset':float(record.get('base',0))-level['elevation']}
    return record


class StoreCatalog(Command):
    name='ARQ CATÁLOGO DE NIVELES'
    def __init__(self,data):self.data=validate(data);self.before=None;self.first=True
    def do(self,document):
        d=document.doc;r=d.rootdict.get(KEY)
        if self.first:self.before=list(r.tags)if r else None;self.first=False
        if r is None:r=d.rootdict.add_xrecord(KEY)
        text=json.dumps(self.data,ensure_ascii=True,separators=(',',':'))
        r.reset([(1,text[i:i+240])for i in range(0,len(text),240)]);document.dirty=True
    def undo(self,document):
        d=document.doc;r=d.rootdict.get(KEY)
        if self.before is None:
            if r is not None:d.rootdict.discard(KEY);d.entitydb.delete_entity(r)
        else:
            if r is None:r=d.rootdict.add_xrecord(KEY)
            r.reset(self.before)
        document.dirty=True


def catalog_steps(document,data):
    from .architectural_v10 import EditArchitecturalCommand
    from .parameters_arq import load_defaults,SetArchitecturalDefaults
    data=validate(data);old=load(document.doc);oldids={v['id']:v for v in old['levels']};newids={v['id']:v for v in data['levels']}
    # La adopción inicial usa el nivel más próximo a cota cero, sin nombres reservados.
    nivel_adopcion = nivel_de_referencia(data['levels'])
    edits=[];index=None
    for e in document.doc.modelspace():
        m=metadata(e)or{}
        if m.get('kind')not in KINDS:continue
        if m['kind'] == 'roof':
            if m.get('level_id') not in newids:
                raise ValueError('No se puede eliminar un nivel con cubiertas asociadas')
            continue
        if m['kind']=='slab':
            from .slabs import read
            m=read(e)
        else:
            from .frame import reconcile
            m=reconcile(e,m)
        new=copy.deepcopy(m);ident=m.get('level_id')
        if ident:
            if ident not in oldids or ident not in newids:raise ValueError('No se puede eliminar un nivel con elementos asociados')
            level=newids[ident];offset=float(m.get('base',0))-oldids[ident]['elevation']
            new.update(base=level['elevation']+offset,level_offset=offset)
        else:
            level = nivel_adopcion
            # Vincular un elemento sin nivel nunca cambia su cota absoluta.
            new['level_offset'] = float(m.get('base', 0)) - level['elevation']
            if m.get('level')and m['level']!=level['name']:new.setdefault('legacy_level',m['level'])
        new.update(level_id=level['id'],level=level['name'])
        if new['kind'] in ('elevator', 'drain'):
            # La última parada, o el remate de la bajante, sigue a su planta si esta cambia de cota.
            arriba=float(m['base'])+float(m['rise'])
            ultimo=next((v for v in old['levels'] if abs(v['elevation']-arriba)<=0.05 and v['id'] in newids),None)
            if ultimo:new['rise']=newids[ultimo['id']]['elevation']-float(new.get('base',0))
            if new['rise']<=0:raise ValueError(('El ascensor' if new['kind'] == 'elevator' else 'La bajante') + ' quedaría sin recorrido: revise las cotas de sus plantas')
        if new['kind'] in ('wall', 'column'):
            from .wall_constraints import resolve,validate_openings,openings_by_wall
            if index is None:index=openings_by_wall(document.doc)
            new=resolve(new,data,document.doc)
            if new['kind'] == 'wall':
                validate_openings(document.doc,new,index)
        if new!=m:
            if m['kind']=='slab':
                from .slabs import read,EditSlab
                edits.append(EditSlab(e,new))
            else:edits.append(EditArchitecturalCommand(e,new))
    active=newids[data['active']];defaults=load_defaults(document)
    for kind in ('wall','column'):defaults[kind].update(level=active['name'],base=active['elevation'])
    return [StoreCatalog(data),*edits,SetArchitecturalDefaults(defaults)]



class AplicarCatalogoPreparado(Command):
    """Calcula las referencias después de aplicar los espesores, dentro del mismo diario."""
    name = 'ARQ niveles con forjados propuestos'
    needs_regen = True

    def __init__(self, datos):
        self.datos = copy.deepcopy(datos)
        self.interno = None

    def do(self, documento):
        from .transactions import SafeArchitecturalCommand
        if self.interno is None:
            self.interno = SafeArchitecturalCommand(self.name, catalog_steps(documento, self.datos))
        self.interno.do(documento)

    def undo(self, documento):
        if self.interno is not None:
            self.interno.undo(documento)


def _cambios_espesor(documento, espesores):
    from .slabs import EditSlab, read

    fuentes = {}
    for entidad in documento.doc.modelspace():
        registro = metadata(entidad) or {}
        if registro.get('kind') == 'slab':
            fuentes.setdefault(registro['id'], []).append(entidad)
    cambios = []
    for identificador, espesor in espesores.items():
        candidatas = fuentes.get(identificador, [])
        if len(candidatas) != 1:
            raise ValueError('Forjado editado inexistente o con identidad duplicada')
        entidad = candidatas[0]
        registro = read(entidad)
        superior = registro['base'] + registro['thickness']
        cambios.append(EditSlab(entidad, {**registro, 'thickness': float(espesor),
                                         'base': superior - float(espesor)}))
    return cambios

def apply(ctx,data):
    from .compat import require_document
    from .transactions import SafeArchitecturalCommand,apply_architectural_change
    document=require_document(ctx)
    data=copy.deepcopy(data)
    espesores = data.pop('_forjados_espesores', {})
    old_catalog = load(document)
    was_managed = old_catalog.get('layer_managed', False)
    data['layer_managed'] = True
    levels_changed={v['id']for v in old_catalog['levels']}!={v['id']for v in data['levels']}
    from .level_layers import RouteLevels
    if espesores:
        # La altura se prepara con la nueva cara inferior, nunca con el espesor viejo.
        pasos = [*_cambios_espesor(document, espesores), AplicarCatalogoPreparado(data),
                 RouteLevels()]
        cambio = SafeArchitecturalCommand('ARQ niveles y espesores', pasos)
        apply_architectural_change(ctx, cambio)
        return
    steps=[*catalog_steps(document,data),RouteLevels()];change=SafeArchitecturalCommand('ARQ niveles y migración',steps)
    def base_changed(command):
        before=getattr(command,'old_record',getattr(command,'before',None))
        after=getattr(command,'new_record',getattr(command,'after',None))
        return isinstance(before,dict)and isinstance(after,dict)and (float(before.get('base',0))!=float(after.get('base',0))or float(before.get('height',0))!=float(after.get('height',0)))
    moved=any(base_changed(c)for c in steps)
    if any((metadata(e) or {}).get('kind') == 'roof' for e in document.doc.modelspace()):
        anteriores = {v['id']: v['elevation'] for v in old_catalog['levels']}
        moved = moved or any(anteriores.get(v['id']) != v['elevation'] for v in data['levels'])
    # La primera activación cambia los contornos por nivel aunque no cambie
    # ninguna cota; deben quedar listos en esta misma operación.
    if moved or levels_changed or not was_managed:apply_architectural_change(ctx,change)
    else:ctx.execute(change)


def form(ctx,data):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QTableWidget,QTableWidgetItem,QDoubleSpinBox,QComboBox,QPushButton,QHBoxLayout,QMessageBox
    from .bim_dialogs import crear_dialogo as _dialog
    dlg,layout,buttons=_dialog(ctx,'ARQBIM-CTEX — Niveles',
        'Al aceptar se vinculan los elementos sin nivel al nivel más próximo a cota cero sin moverlos. Cambiar una cota desplaza solo sus elementos asociados. El nivel activo configura los nuevos muros y pilares.')
    table=QTableWidget(0,2);table.setHorizontalHeaderLabels(['Nombre','Cota nominal (m)']);layout.addWidget(table)
    active=QComboBox();layout.addWidget(active)
    def refresh():
        current=active.currentData()or data['active'];active.clear()
        for i in range(table.rowCount()):active.addItem(table.item(i,0).text(),table.item(i,0).data(Qt.UserRole))
        active.setCurrentIndex(max(0,active.findData(current)))
    def row(v):
        # Sin señales hasta que la fila tiene nombre y cota: itemChanged leería una fila a medias.
        bloqueado=table.blockSignals(True)
        try:
            i=table.rowCount();table.insertRow(i);item=QTableWidgetItem(v['name']);item.setData(Qt.UserRole,v['id']);table.setItem(i,0,item)
            z=QDoubleSpinBox();z.setRange(-1e6,1e6);z.setDecimals(4);z.setValue(v['elevation']);table.setCellWidget(i,1,z)
        finally:
            table.blockSignals(bloqueado)
        z.valueChanged.connect(lambda *_: dibujar())
    for v in data['levels']:row(v)
    refresh();table.itemChanged.connect(lambda *_:refresh())
    toolbar=QHBoxLayout();add=QPushButton('Añadir nivel');delete=QPushButton('Quitar nivel');toolbar.addWidget(add);toolbar.addWidget(delete);layout.addLayout(toolbar)
    def add_row():
        z=table.cellWidget(table.rowCount()-1,1).value()+3 if table.rowCount()else 0
        row({'id':uuid.uuid4().hex,'name':f'Nivel {table.rowCount()}','elevation':z});refresh()
    def remove():
        if table.currentRow()>=0:table.removeRow(table.currentRow());refresh()
    add.clicked.connect(add_row);delete.clicked.connect(remove)
    generar=QPushButton('Generar plantas…');toolbar.addWidget(generar)

    def generar_plantas_ficha():
        """Plantas sobre y bajo rasante, altura libre y canto: rellena la tabla."""
        from PySide6.QtWidgets import QDialog,QFormLayout,QSpinBox,QCheckBox,QDialogButtonBox
        ficha=QDialog(dlg);ficha.setWindowTitle('Generar plantas');forma=QFormLayout(ficha)
        sobre=QSpinBox();sobre.setRange(1,60);sobre.setValue(2)
        bajo=QSpinBox();bajo.setRange(0,10)
        def medida(valor):
            control=QDoubleSpinBox();control.setRange(.01,100);control.setDecimals(3);control.setSuffix(' m');control.setValue(valor);return control
        libre,libre_sotano,canto=medida(2.70),medida(2.50),medida(.30)
        cubierta=QCheckBox('Añadir el nivel de la cubierta');cubierta.setChecked(True)
        for titulo,control in (('Plantas sobre rasante, con la baja:',sobre),('Sótanos:',bajo),('Altura libre:',libre),
                               ('Altura libre de los sótanos:',libre_sotano),('Canto del forjado:',canto),('',cubierta)):
            forma.addRow(titulo,control)
        forma.addRow(QLabel('La cota de cada planta es la cara superior de su forjado. Un nivel que ya está a esa\n'
                            'cota conserva sus elementos y toma el nombre; los demás niveles no se tocan.'))
        botones=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel);forma.addRow(botones)
        botones.accepted.connect(ficha.accept);botones.rejected.connect(ficha.reject)
        if ficha.exec()!=1:return
        try:
            actual={**copy.deepcopy(data),'active':active.currentData(),
                    'levels':[{'id':table.item(i,0).data(Qt.UserRole),'name':table.item(i,0).text(),
                               'elevation':table.cellWidget(i,1).value(),
                               **({'codigo':codigos[table.item(i,0).data(Qt.UserRole)]}
                                  if table.item(i,0).data(Qt.UserRole) in codigos else{})}
                              for i in range(table.rowCount())]}
            nuevo=combinar_generadas(actual,generar_plantas(sobre.value(),bajo.value(),libre.value(),canto.value(),
                                                            cubierta=cubierta.isChecked(),altura_sotano=libre_sotano.value()))
        except ValueError as exc:
            QMessageBox.warning(dlg,'Niveles',str(exc));return
        table.blockSignals(True);table.setRowCount(0)
        for v in nuevo['levels']:
            row(v)
            if 'slab_thickness'in v:genericos[v['id']]=v['slab_thickness']
        table.blockSignals(False);refresh();dibujar()
    generar.clicked.connect(generar_plantas_ficha)
    espesores = {}
    # Espesor genérico de cada planta (sin forjado real); se guarda con el nivel.
    genericos = {v['id']: v['slab_thickness'] for v in data['levels'] if 'slab_thickness' in v}
    # El código del nivel no se edita aquí: se conserva para que sus capas no cambien de nombre.
    codigos = {v['id']: v['codigo'] for v in data['levels'] if v.get('codigo')}
    def read():
        datos = {**copy.deepcopy(data), 'schema': 1, 'active': active.currentData(),
                 'levels': [{'id': table.item(i, 0).data(Qt.UserRole),
                             'name': table.item(i, 0).text(),
                             'elevation': table.cellWidget(i, 1).value(),
                             **({'codigo': codigos[table.item(i, 0).data(Qt.UserRole)]}
                                if table.item(i, 0).data(Qt.UserRole) in codigos else {}),
                             **({'slab_thickness': genericos[table.item(i, 0).data(Qt.UserRole)]}
                                if table.item(i, 0).data(Qt.UserRole) in genericos else {})}
                            for i in range(table.rowCount())]}
        if espesores:
            datos['_forjados_espesores'] = dict(espesores)
            from .wall_constraints import resolve
            from .frame import reconcile
            documento_actual = document_of(ctx)
            if documento_actual is not None:
                for entidad in documento_actual.doc.modelspace():
                    registro = metadata(entidad) or {}
                    if (registro.get('kind') in ('wall', 'column')
                            and registro.get('height_constraint') == 'level'):
                        resolve(reconcile(entidad, registro), datos, documento_actual.doc)
        return validate(datos)
    def accept():
        try:read()
        except ValueError as exc:QMessageBox.warning(dlg,'Niveles',str(exc));return
        dlg.accept()
    buttons.accepted.disconnect();buttons.accepted.connect(accept);layout.addWidget(buttons)
    from .compat import document_of
    from .altura_ficha import forjados_disponibles
    from .niveles_esquema import crear_widget, datos_esquema
    from PySide6.QtWidgets import QFormLayout, QLabel, QVBoxLayout

    documento = document_of(ctx)
    dibujo = documento.doc if documento is not None else None
    panel = QHBoxLayout()
    controles = QVBoxLayout()
    formulario = QFormLayout()
    selector = QComboBox()
    espesor = QDoubleSpinBox()
    espesor.setRange(.000001, 100000)
    espesor.setDecimals(6)
    espesor.setSuffix(' m')
    from .parameters_arq import load_defaults, parametros_forjado
    habitual = (float(parametros_forjado(load_defaults(documento)).get('thickness', .3))
                if documento is not None else .3)
    etiqueta_espesor = QLabel('Espesor genérico del forjado:')
    formulario.addRow('Forjado real de la planta:', selector)
    formulario.addRow(etiqueta_espesor, espesor)
    controles.addLayout(formulario)
    # La tabla existente mantiene sus identificadores y sus editores de cota.
    layout.removeWidget(table)
    controles.insertWidget(0, table)
    panel.addLayout(controles, 1)
    esquema = crear_widget(dlg)
    panel.addWidget(esquema, 1)
    layout.insertLayout(1, panel)

    def dibujar(*_):
        try:
            fila = table.currentRow()
            if fila < 0:
                esquema.actualizar(error='Seleccione una planta de la tabla.')
                return
            identificador = table.item(fila, 0).data(Qt.UserRole)
            datos = datos_esquema(dibujo, read(), identificador, selector.currentData())
            esquema.actualizar(datos)
            # Con un forjado real se edita su espesor; sin él, el genérico de la planta.
            real = datos['forjado_id'] is not None
            etiqueta_espesor.setText('Espesor del forjado real:' if real
                                     else 'Espesor genérico del forjado:')
            bloqueado = espesor.blockSignals(True)
            espesor.setValue(datos['espesor'] if datos['espesor'] is not None
                             else genericos.get(identificador, habitual))
            espesor.blockSignals(bloqueado)
        except ValueError as error:
            esquema.actualizar(error=str(error))

    def seleccionar(*_):
        fila = table.currentRow()
        elegido = selector.currentData()
        opciones = (forjados_disponibles(dibujo, table.item(fila, 0).data(Qt.UserRole))
                    if fila >= 0 else [])
        ids = {ident for _titulo, ident in opciones}
        if elegido not in ids:
            elegido = opciones[0][1] if len(opciones) == 1 else None
        bloqueado = selector.blockSignals(True)
        selector.clear()
        selector.addItem('Sin forjado seleccionado', None)
        for titulo, identificador in opciones:
            selector.addItem(titulo, identificador)
        selector.setCurrentIndex(max(0, selector.findData(elegido)))
        selector.blockSignals(bloqueado)
        dibujar()

    def cambiar_espesor(valor):
        identificador = selector.currentData()
        if identificador is not None:
            espesores[identificador] = valor
        elif table.currentRow() >= 0:
            genericos[table.item(table.currentRow(), 0).data(Qt.UserRole)] = valor
        else:
            return
        dibujar()

    table.currentCellChanged.connect(seleccionar)
    table.itemChanged.connect(dibujar)
    active.currentIndexChanged.connect(dibujar)
    selector.currentIndexChanged.connect(dibujar)
    espesor.valueChanged.connect(cambiar_espesor)
    inicial = next((i for i in range(table.rowCount())
                    if table.item(i, 0).data(Qt.UserRole) == data['active']), 0)
    table.setCurrentCell(inicial, 0)
    seleccionar()
    dlg._arq = {'table': table, 'active': active, 'add': add, 'remove': delete,
                'esquema': esquema, 'forjado': selector, 'espesor_forjado': espesor,
                'etiqueta_espesor': etiqueta_espesor}
    dlg.resize(1000, 650)
    return dlg,read


def niveles(ctx,*args):
    from .level_layers import install_toolbar
    install_toolbar(ctx)
    from .compat import require_document
    document=require_document(ctx)
    if args and str(args[0]).upper()=='ESTADO':
        from .level_layers import set_state
        if len(args)!=4:raise ValueError('NIVELES ESTADO id on|frozen|locked 0|1')
        set_state(ctx,str(args[1]),str(args[2]).lower(),str(args[3])=='1');return
    if args and str(args[0]).upper()=='MIGRAR':apply(ctx,load(document));return
    from .bim_dialogs import available
    if not available(ctx):
        ctx.echo('NIVELES: la ficha requiere una ventana; use -NIVELES para responder por texto.')
        return
    dlg,read=form(ctx,load(document))
    if dlg.exec()==1:apply(ctx,read())


def assign(ctx,entities,level_id,keep_absolute=True):
    from .compat import require_document
    from .architectural_v10 import EditArchitecturalCommand
    from .transactions import SafeArchitecturalCommand,apply_architectural_change
    doc=require_document(ctx);data=load(doc);target=next((v for v in data['levels']if v['id']==level_id),None)
    if target is None:raise ValueError('Nivel de destino inexistente')
    changes=[];index=None
    for e in entities:
        m=metadata(e)or{}
        if m.get('kind')not in KINDS:continue
        if m['kind'] == 'roof':
            from .cubiertas_cad import leer, editar, nivel
            nueva = leer(e, data)
            cota_actual = nivel(nueva, data)['elevation'] + nueva['base_offset']
            nueva['level_id'] = target['id']
            if keep_absolute:
                nueva['base_offset'] = cota_actual - target['elevation']
            changes.append(editar(e, nueva))
            continue
        if m['kind']=='slab':
            from .slabs import read,EditSlab
            m=read(e)
        else:
            from .frame import reconcile
            m=reconcile(e,m)
        base=float(m.get('base',0))if keep_absolute else target['elevation']-(m['thickness']if m['kind']=='slab'else 0.)
        if m['kind'] == 'furniture' and not keep_absolute:
            base = target['elevation'] + float(m.get('level_offset', 0))
        new={**m,'base':base,'level_id':target['id'],'level':target['name'],'level_offset':base-target['elevation']}
        if m['kind'] in ('wall', 'column') and m.get('height_constraint') in ('level', 'roof'):
            from .wall_constraints import resolve,validate_openings,openings_by_wall
            if index is None:index=openings_by_wall(doc.doc)
            new['base_offset']=base-target['elevation']
            new=resolve(new,data,doc.doc)
            if new['kind'] == 'wall':
                validate_openings(doc.doc,new,index)
        changes.append(EditSlab(e,new)if m['kind']=='slab'else EditArchitecturalCommand(e,new))
    if not changes:raise ValueError('Seleccione fuentes BIM de muros, pilares, recintos o forjados')
    apply_architectural_change(ctx,SafeArchitecturalCommand('ARQ asignar nivel',changes))


def asignar(ctx,*args):
    from .compat import require_document
    from .bim_dialogs import crear_dialogo as _dialog
    from .bim_dialogs import available
    if not available(ctx):
        ctx.echo('NIVELASIGNAR: la ficha requiere una ventana; use -NIVELASIGNAR para responder por texto.')
        return
    from PySide6.QtWidgets import QComboBox,QCheckBox
    data=load(require_document(ctx));selection=getattr(ctx,'selection',None)
    if callable(selection):selection=selection()
    if selection is None:
        tools=getattr(getattr(ctx,'host',None),'tools',None)
        selection=list(tools.selected_entities())if tools else[]
    dlg,layout,buttons=_dialog(ctx,'ARQBIM-CTEX — Asignar nivel','Seleccione fuentes BIM antes de ejecutar la orden. Los huecos siguen a su muro anfitrión.')
    box=QComboBox()
    for v in data['levels']:box.addItem(v['name'],v['id'])
    box.setCurrentIndex(max(0,box.findData(data['active'])));layout.addWidget(box)
    keep=QCheckBox('Conservar cota absoluta (desactivado: alinear la base/cara superior al nivel)');keep.setChecked(True);layout.addWidget(keep);layout.addWidget(buttons)
    if dlg.exec()==1:
        try:assign(ctx,selection,box.currentData(),keep.isChecked())
        except ValueError as exc:ctx.echo(f'NIVELASIGNAR: {exc}')
