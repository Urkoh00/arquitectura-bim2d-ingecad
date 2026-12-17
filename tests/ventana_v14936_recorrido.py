# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorrido en la ventana real: apertura sobre dibujos, contraventanas y persianas, memoria, alzados, guardar y abrir.
# ruff: noqa: E402
# El anfitrión y sus módulos Qt se importan después de configurar sus rutas y directorios de prueba.
import faulthandler
import os
import sys
import time
from pathlib import Path

faulthandler.dump_traceback_later(300, exit=True)
raiz = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(raiz)]
salida = Path(sys.argv[1]).resolve()
salida.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('XDG_CONFIG_HOME', str(salida / 'config'))
os.environ.setdefault('XDG_DATA_HOME', str(salida / 'datos'))
from core.plugins import PluginContext, load_plugin
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo

app = QApplication([])
cargado = load_plugin(raiz / 'arquitectura_ingecad', bundled=False)
assert cargado.available, cargado.reason
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.resize(1700, 1050)
ventana.new_document()
ventana.show()
QTest.qWaitForWindowExposed(ventana, 10000)
mensajes = []
eco = ventana.command_line.echo
ventana.command_line.echo = lambda texto, *a, **k: (mensajes.append(str(texto)), eco(texto, *a, **k))[1]
contexto = PluginContext(host=ventana, echo=ventana.command_line.echo)


def mod(nombre):
    return modulo(cargado.spec, nombre)


meta = mod('architectural').metadata
errores = []
original = sys.excepthook
sys.excepthook = lambda *a: (errores.append(str(a[1])), original(*a))


def esperar():
    limite = time.monotonic() + 20
    while time.monotonic() < limite:
        app.processEvents()
        timer = getattr(ventana.tools, '_regen_timer', None)
        if getattr(ventana, '_regen_worker', None) is None and not (timer is not None and timer.isActive()):
            QTest.qWait(80)
            return
        QTest.qWait(20)
    raise AssertionError('No terminó de regenerar la ventana')


def aceptar_ficha(preparar=None, captura=None):
    limite = time.monotonic() + 10

    def responder():
        dialogo = QApplication.activeModalWidget()
        if dialogo is None:
            assert time.monotonic() < limite, 'No apareció la ficha esperada'
            QTimer.singleShot(30, responder)
            return
        if preparar is not None:
            preparar(dialogo)
        if captura:
            app.processEvents()
            assert dialogo.grab().save(str(salida / captura))
        QTest.mouseClick(dialogo.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok), Qt.LeftButton)

    QTimer.singleShot(70, responder)


def orden(*textos):
    for texto in textos:
        contexto.run_command(texto)
        app.processEvents()


def intro():
    ventana.tools.tool.on_enter()
    app.processEvents()


def de_clase(clase):
    return [(e, m) for e in ventana.document.doc.modelspace() if (m := meta(e) or {}).get('kind') == clase]


def foto(nombre, caja, color='COLOR'):
    """Guarda en PNG la zona ``caja`` del dibujo, con las capas tal como están."""
    from ezdxf.addons.drawing import Frontend, RenderContext, config
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ancho, alto = caja[2] - caja[0], caja[3] - caja[1]
    figura = plt.figure(figsize=(12, 12 * alto / ancho), dpi=150)
    ejes = figura.add_axes([0, 0, 1, 1])
    Frontend(RenderContext(ventana.document.doc), MatplotlibBackend(ejes), config=config.Configuration(
        background_policy=config.BackgroundPolicy.WHITE, color_policy=config.ColorPolicy[color],
        lineweight_scaling=0.6)).draw_layout(ventana.document.doc.modelspace(), finalize=False)
    ejes.set_aspect('auto')
    ejes.axis('off')
    ejes.set_xlim(caja[0], caja[2])
    ejes.set_ylim(caja[1], caja[3])
    figura.savefig(salida / nombre)
    plt.close(figura)


def pulsar(dialogo, lamina, titulo):
    boton = next(b for b in dialogo._arq[lamina].botones() if b.text() == titulo)
    QTest.mouseClick(boton, Qt.LeftButton)
    app.processEvents()
    assert boton.isChecked(), titulo


# 1. Cuatro muros
aceptar_ficha()
orden('MURO', 'U', '0,0', '12x6')
intro()
intro()
esperar()


# 2. Tres ventanas con la ficha: se eligen los dibujos y se marca el sitio
def elegir(apertura, proteccion, **valores):
    def preparar(dialogo):
        assert dialogo.height() <= 920
        pulsar(dialogo, 'dibujos', apertura)
        pulsar(dialogo, 'dibujos_proteccion', proteccion)
        for clave, valor in valores.items():
            control = dialogo._arq[clave]
            control.setValue(valor) if hasattr(control, 'setValue') else control.setCurrentIndex(control.findData(valor))
    return preparar


for sitio, apertura, proteccion, valores in (
        (1.5, 'Dos hojas', 'Mallorquina', {}), (5.2, 'Corredera', 'Persiana', {'proteccion_bajada': 40}),
        (8.8, 'Oscilob. doble', 'Contrav. corredera', {})):
    aceptar_ficha(elegir(apertura, proteccion, **valores), 'ficha_ventana.png' if proteccion == 'Mallorquina' else None)
    orden('VENTANAARQ')
    ventana.tools.tool.on_point((sitio, 0.3))
    if ventana.tools.tool is not None and ventana.tools.tool.first is not None:
        ventana.tools.tool.on_point((sitio + 1, 1.0))
    intro()
    esperar()
huecos = [m for _e, m in de_clase('opening')]
assert [m.get('proteccion') for m in huecos] == ['mallorquina', 'persiana', 'contraventana'], (huecos, mensajes[-5:])
assert [m['operation'] for m in huecos] == ['SIDEHUNG', 'SLIDING', 'TILTANDTURN']
assert huecos[1]['proteccion_cierre'] == 0.4 and huecos[2]['proteccion_apertura'] == 'corredera'

# 3. Deshacer y rehacer
ventana.history.undo()
esperar()
assert len(de_clase('opening')) == 2
ventana.history.redo()
esperar()
assert len(de_clase('opening')) == 3

# 4. Memoria de carpintería
aceptar_ficha()
orden('MEMORIACARP')
ventana.tools.tool.on_point((0.0, -4.0))
esperar()
textos = ' '.join(e.text if e.dxftype() == 'MTEXT' else e.dxf.text
                  for e in ventana.document.doc.modelspace().query('TEXT MTEXT'))
for palabra in ('Mallorquina abatible de madera, 2 hojas', 'Persiana enrollable de aluminio', 'Contraventana corredera'):
    assert palabra in textos.replace('\\P', ' '), palabra

# 5. Alzado
orden('ALZADOARQ', 'U', '20,0')
esperar()
from ezdxf import bbox
vistas = [m for _e, m in mod('vistas_arq').vistas(ventana.document.doc)]
assert len(vistas) == 4, mensajes[-3:]
sur = next(m for m in vistas if m['nombre'] == 'SUR')
x, y = sur['insert'][:2]
foto('planta.png', (-1.2, -1.2, 13.2, 6.8), 'BLACK')
foto('alzado.png', (x - 2.2, y - 1.2, x + 16, y + 3.6), 'BLACK')
memoria = [e for e in ventana.document.doc.modelspace() if e.dxf.layer.startswith('ARQ-MEMORIA')]
if memoria:
    c = bbox.extents(memoria)
    foto('memoria.png', (c.extmin.x - .2, c.extmin.y - .2, c.extmax.x + .2, c.extmax.y + .2), 'BLACK')

# 6. IFC y fichero
contrato = mod('exchange').build(ventana.document.doc)
assert sum(e['ifc_class'] == 'IfcShadingDevice' for e in contrato['elements']) == 3 and not contrato['issues'], contrato['issues']
ruta = salida / 'casa.dxf'
ventana.document.doc.saveas(ruta)
import ezdxf
leido = ezdxf.readfile(ruta)
guardados = [meta(e) for e in leido.modelspace() if (meta(e) or {}).get('kind') == 'opening']
assert [m.get('proteccion') for m in guardados] == ['mallorquina', 'persiana', 'contraventana']
assert not errores, errores
print('RECORRIDO CORRECTO')
os._exit(0)
