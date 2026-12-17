# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorrido en la ventana real: escalera por puntos con compensados, pasamanos, hueco del forjado, edición y alzados.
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


# Plantas, muros y forjado
catalogo = mod('levels').load(ventana.document)
catalogo['levels'].append({'id': 'primera', 'name': 'Planta primera', 'elevation': 3.0})
mod('levels').apply(contexto, catalogo)
aceptar_ficha()
orden('MURO', 'U', '0,0', '8x6')
intro()
intro()
esperar()
mod('slabs').apply_new(contexto, [(0, 0), (8, 0), (8, 6), (0, 6)], thickness=0.3, top_offset=3.0)
esperar()


# 1. Escalera por puntos, junto a dos muros, con la ficha
def preparar(dialogo):
    for clave, valor in (('stair_type', 'trazado'), ('corner', 'compensada'), ('handrail_inner', 'barandilla'),
                         ('handrail_outer', 'pasamanos'), ('slab_hole', 'todo')):
        control = dialogo._arq[clave]
        control.setCurrentIndex(control.findData(valor))
    dialogo.resize(660, 900)


def segmentos():
    return ventana.tools.tool.preview_segments((5.0, 0.8))


aceptar_ficha(preparar, 'ficha.png')
orden('ESCALERAARQ')
herramienta = ventana.tools.tool
assert herramienta is not None and herramienta.name == 'ESCALERAARQ', mensajes[-4:]
herramienta.on_point((3.6, 0.65))
assert len(segmentos()) > 10
herramienta.on_point((7.35, 0.65))
herramienta.on_point((7.35, 3.0))
orden('J')
esperar()
(escalera, datos), = de_clase('stair')
assert datos['corner'] == 'compensada' and abs(mod('escaleras').huella(mod('escaleras').leer(escalera)) - 0.28) < 1e-9, mensajes[-6:]
forjado = mod('slabs').read(de_clase('slab')[0][0])
assert len(forjado['holes']) == 1, mensajes[-6:]

# 2. Deshacer y Rehacer: la escalera y su hueco van juntos
ventana.history.undo()
esperar()
assert not de_clase('stair') and not mod('slabs').read(de_clase('slab')[0][0])['holes']
ventana.history.redo()
esperar()
(escalera, datos), = de_clase('stair')
assert len(mod('slabs').read(de_clase('slab')[0][0])['holes']) == 1

# 3. Moverla con la orden de IngeCAD: el hueco la sigue
antes = sorted(mod('slabs').read(de_clase('slab')[0][0])['holes'][0])
from core.actions import TransformCommand
from ezdxf.math import Matrix44
ventana.history.execute(TransformCommand('DESPLAZA', [escalera], Matrix44.translate(-0.2, 0.1, 0)))
esperar()
despues = sorted(mod('slabs').read(de_clase('slab')[0][0])['holes'][0])
assert all(abs(a[0] - 0.2 - b[0]) < 1e-6 and abs(a[1] + 0.1 - b[1]) < 1e-6 for a, b in zip(antes, despues))
ventana.history.undo()
esperar()
foto('planta.png', (2.6, -0.6, 8.6, 4.4), 'BLACK')

# 4. Una sección que mira a la escalera
mod('vistas_arq').generar(contexto, {'tipo': 'seccion', 'nombre': 'A', 'p': [-1, 4.5], 'q': [9, 4.5], 'lado': [4, 0],
                                     'profundidad': None, 'insert': [14, 0]})
esperar()
foto('seccion.png', (13.0, -0.8, 25, 4.6), 'BLACK')
contrato = mod('exchange').build(ventana.document.doc)
assert not contrato['issues'], contrato['issues']
assert sum(e['ifc_class'] == 'IfcRailing' for e in contrato['elements']) == 2
ventana.document.doc.saveas(salida / 'casa.dxf')
import ezdxf
leido = ezdxf.readfile(salida / 'casa.dxf')
guardadas = [meta(e) for e in leido.modelspace() if (meta(e) or {}).get('kind') == 'stair']
assert len(guardadas) == 1 and len(guardadas[0]['path']) == 3
assert not errores, errores
print('RECORRIDO CORRECTO')
os._exit(0)
