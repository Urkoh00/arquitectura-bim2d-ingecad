# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el panel no modal no usa manejadores ni exporta resultados de otro dibujo.
from pathlib import Path

import pytest
from PySide6.QtWidgets import QPushButton, QTreeWidget, QWidget

from tests import test_fichas_tipos_usos as fichas
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo

plugin = integracion.plugin
qapp = fichas.qapp


@pytest.fixture
def contexto_panel(plugin, qapp, tmp_path, monkeypatch):
    from core.document import Document
    from core.plugins import PluginContext
    modulo_panel = modulo(plugin, 'cumplimiento_tools')
    modulo_panel._PANEL.clear()
    documentos = []
    for nombre in ['Primero', 'Segundo']:
        doc = Document.new()
        doc.path = tmp_path / (nombre + '.dxf')
        doc.doc.modelspace().add_point((1, 2))
        documentos.append(doc)
    ventana = QWidget()
    ventana.document = documentos[0]
    avisos = []
    ctx = PluginContext(host=ventana, echo=avisos.append)
    selecciones = []

    def evaluar(doc):
        nombre = Path(doc.path).stem
        entidad = next(iter(doc.doc.modelspace()))
        return [{'clave': 'prueba', 'exigencia': nombre, 'estado': 'PENDIENTE',
                 'semaforo': 'ambar', 'valor': nombre, 'limite': '', 'articulo': '',
                 'ayuda': False, 'alcance': 'Prueba de contexto',
                 'detalle': [{'texto': nombre, 'estado': 'PENDIENTE',
                              'handles': [entidad.dxf.handle]}]}]

    monkeypatch.setattr(modulo_panel.C, 'evaluar', evaluar)
    monkeypatch.setattr(modulo(plugin, 'integrity'), 'highlight',
                        lambda activo, handles: selecciones.append((activo.document, handles)) or True)
    yield modulo_panel, ctx, documentos, selecciones, avisos
    cuadro = modulo_panel._PANEL.get('cuadro')
    if cuadro is not None:
        cuadro.close()
    ventana.close()
    qapp.processEvents()
    modulo_panel._PANEL.clear()


def test_cambiar_pestana_no_selecciona_el_mismo_handle_del_otro_dibujo(contexto_panel):
    panel, ctx, documentos, selecciones, _avisos = contexto_panel
    cuadro = panel.panel(ctx)
    arbol = cuadro.findChild(QTreeWidget)
    detalle = arbol.topLevelItem(0).child(0)
    ctx.host.document = documentos[1]
    arbol.itemDoubleClicked.emit(detalle, 0)
    assert selecciones == []
    assert arbol.topLevelItem(0).text(0) == 'Segundo'
    arbol.itemDoubleClicked.emit(arbol.topLevelItem(0).child(0), 0)
    assert selecciones[0][0] is documentos[1]


def test_reentrada_actualiza_con_el_dibujo_activo(contexto_panel):
    panel, ctx, documentos, _selecciones, _avisos = contexto_panel
    cuadro = panel.panel(ctx)
    ctx.host.document = documentos[1]
    assert panel.panel(ctx) is cuadro
    assert cuadro.findChild(QTreeWidget).topLevelItem(0).text(0) == 'Segundo'


def test_segunda_ventana_no_reutiliza_un_panel_del_primer_propietario(contexto_panel, qapp):
    from core.plugins import PluginContext
    panel, ctx, documentos, _selecciones, avisos = contexto_panel
    primero = panel.panel(ctx)
    segunda = QWidget()
    segunda.document = documentos[1]
    ctx2 = PluginContext(host=segunda, echo=avisos.append)
    nuevo = panel.panel(ctx2)
    assert nuevo is not primero
    assert nuevo.parent() is segunda
    assert nuevo.findChild(QTreeWidget).topLevelItem(0).text(0) == 'Segundo'
    nuevo.close()
    segunda.close()
    qapp.processEvents()


def test_cierre_documento_no_exporta_ni_lanza_error(contexto_panel, monkeypatch):
    from PySide6.QtWidgets import QFileDialog
    panel, ctx, _documentos, _selecciones, _avisos = contexto_panel
    cuadro = panel.panel(ctx)
    ctx.host.document = None
    monkeypatch.setattr(QFileDialog, 'getSaveFileName', lambda *_a: pytest.fail('Abrió selector sin dibujo'))
    boton = next(b for b in cuadro.findChildren(QPushButton) if b.text() == 'Exportar informe…')
    errores = []
    import sys
    monkeypatch.setattr(sys, 'excepthook', lambda *args: errores.append(args))
    boton.click()
    assert errores == []


@pytest.mark.parametrize('cerrar', [False, True])
def test_cambio_durante_selector_no_exporta_otro_proyecto(contexto_panel, monkeypatch, tmp_path, cerrar):
    from PySide6.QtWidgets import QFileDialog
    panel, ctx, documentos, _selecciones, _avisos = contexto_panel
    cuadro = panel.panel(ctx)
    exportaciones = []
    monkeypatch.setattr(panel, 'exportar', lambda activo, ruta: exportaciones.append(activo.document) or 'guardado')

    def seleccionar(*_args):
        ctx.host.document = None if cerrar else documentos[1]
        return str(tmp_path / 'primero.html'), 'Informe HTML (*.html)'

    monkeypatch.setattr(QFileDialog, 'getSaveFileName', seleccionar)
    boton = next(b for b in cuadro.findChildren(QPushButton) if b.text() == 'Exportar informe…')
    boton.click()
    assert exportaciones == []
    arbol = cuadro.findChild(QTreeWidget)
    if cerrar:
        assert arbol.topLevelItemCount() == 0
    else:
        assert arbol.topLevelItem(0).text(0) == 'Segundo'


@pytest.mark.parametrize('tipo', ['orden', 'herramienta'])
def test_localizacion_real_admite_los_dos_contextos_publicos(plugin, tipo):
    from types import SimpleNamespace

    from core.document import Document
    from core.plugins import PluginContext
    from tools.base import ToolContext
    doc = Document.new()
    entidad = doc.doc.modelspace().add_point((9, 9))
    seleccionados = []
    encuadres = []
    ventana = SimpleNamespace(document=doc)
    servicios = SimpleNamespace(window=ventana,
                                select_entities=lambda entidades: seleccionados.extend(entidades),
                                zoom_to_window=encuadres.append)
    ventana.tools = servicios
    if tipo == 'orden':
        contexto = PluginContext(host=ventana, echo=lambda _mensaje: None)
    else:
        contexto = ToolContext(execute=lambda _c: None, prompt=lambda _p: None,
                               echo=lambda _m: None, finish=lambda: None, services=servicios)
    assert modulo(plugin, 'integrity').highlight(contexto, [entidad.dxf.handle])
    assert seleccionados == [entidad]
    assert len(encuadres) == 1
