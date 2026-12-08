# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: captura las fichas por perfil sobre el mismo modelo guardado en Planos 2D.
import faulthandler
import json
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace

faulthandler.dump_traceback_later(90, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(RAIZ)]
from PySide6.QtCore import QTimer, qVersion
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox
from core.document import Document
from core.plugins import load_plugin
from views.main_window import MainWindow
from tests.escenarios_r27 import modulo
from tests.test_r29b_fichas_perfil import CASOS, campos_identificacion, crear_modelo
from tests.test_r29_h_diagnostico import estado_lectura

salida = Path(sys.argv[1])
modelo_dxf = Path(sys.argv[2])
salida.mkdir(parents=True, exist_ok=True)
app = QApplication([])
fallos = []


def registrar_excepcion(tipo, error, traza):
    texto = ''.join(traceback.format_exception(tipo, error, traza))
    fallos.append(texto)
    sys.stderr.write(texto)


sys.excepthook = registrar_excepcion
cargado = load_plugin(RAIZ / 'arquitectura_ingecad', bundled=False)
assert cargado.available, cargado.reason
perfil = os.environ['ARQ_PERFIL']
intercambio = modulo(cargado.spec, 'exchange')
metadata = modulo(cargado.spec, 'architectural').metadata
if perfil == 'planos':
    sesion, creados, _ = crear_modelo(cargado.spec)
    documento = sesion.document
    modelo_dxf.parent.mkdir(parents=True, exist_ok=True)
    documento.save_as(modelo_dxf)
    ids = {caso: metadata(entidad)['id'] for caso, entidad in creados.items()}
    contrato_original = intercambio.build(documento.doc)
    (modelo_dxf.parent / 'ORIGINAL.json').write_text(json.dumps({'ids': ids, 'contrato': contrato_original}))
else:
    documento = Document.load(modelo_dxf)
    original = json.loads((modelo_dxf.parent / 'ORIGINAL.json').read_text())
    ids = original['ids']
    contrato_original = original['contrato']
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document('Modelo sintético R29B: fichas por perfil')
ventana.document = documento
ventana.tools.attach_document(documento)
ventana.plugins.document_opened(documento)
ventana.show()
QTest.qWaitForWindowExposed(ventana, 5000)
QTest.qWait(200)
contexto = SimpleNamespace(document=documento, host=ventana, services=ventana.tools)
fichas = modulo(cargado.spec, 'bim_dialogs')
antes = estado_lectura(cargado.spec, documento)
profundidad = ventana.history.depth
sucio = documento.dirty
recorrido = []
for caso in CASOS:
    registro = next(metadata(e) for e in documento.doc.modelspace()
                    if (metadata(e) or {}).get('id') == ids[caso])
    if caso == 'muro':
        cuadro, leer = fichas.wall_form(contexto, registro)
    elif caso == 'pilar':
        cuadro, leer = fichas.column_form(contexto, registro)
    else:
        cuadro, leer = fichas.carpentry_form(contexto, registro)

    def atender(cuadro=cuadro, caso=caso):
        campos = campos_identificacion(cuadro)
        for nombre in ('Nombre', 'Material' if caso in ('puerta', 'ventana') else 'Material principal', 'Clase IFC'):
            etiqueta, control = campos[nombre]
            assert control.isVisible() == (perfil != 'planos'), (caso, nombre)
            assert etiqueta.isVisible() == (perfil != 'planos'), (caso, nombre)
        assert campos['Nivel'][1].isVisible() and campos['Nivel'][1].text() == 'Planta baja'
        captura = cuadro.screen().grabWindow(cuadro.winId())
        if captura.isNull():
            captura = cuadro.grab()
        assert captura.save(str(salida / (caso + '.png')))
        recorrido.append({'caso': caso, 'nombre_visible': campos['Nombre'][1].isVisible(),
                          'nivel': campos['Nivel'][1].text(), 'captura': caso + '.png'})
        cuadro.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()

    QTimer.singleShot(150, atender)
    assert cuadro.exec() == QDialog.Accepted
    valores = leer()
    assert valores['name'] == registro['name'] and valores['material'] == registro['material']
    cuadro.deleteLater()
    app.processEvents()
assert not fallos
assert estado_lectura(cargado.spec, documento) == antes
assert ventana.history.depth == profundidad and documento.dirty == sucio
assert intercambio.build(documento.doc) == contrato_original
resultado = {'perfil': perfil, 'plataforma': app.platformName(), 'qt': qVersion(),
             'ids': ids, 'recorrido': recorrido, 'modelo_igual': True, 'contrato_igual': True,
             'historial_igual': True, 'marca_modificado_igual': True, 'excepciones': fallos}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n')
documento.dirty = False
ventana.close()
print('RESULTADO ' + json.dumps(resultado, ensure_ascii=False))
