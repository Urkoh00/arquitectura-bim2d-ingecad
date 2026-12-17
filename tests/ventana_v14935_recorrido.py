# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorrido en la ventana real: cuatro muros, carpinterías, cotas, etiquetas, copia de planta y alzados.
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


# Plantas
catalogo = mod('levels').load(ventana.document)
baja = catalogo['active']
catalogo['levels'] += [{'id': 'primera', 'name': 'Planta primera', 'elevation': 3.0},
                       {'id': 'segunda', 'name': 'Planta segunda', 'elevation': 6.2}]
mod('levels').apply(contexto, catalogo)
esperar()

# 1. Cuatro muros por dos esquinas, y un cuerpo saliente que forma una L
aceptar_ficha()
orden('MURO', 'U', '0,0', '10x7')
assert len(de_clase('wall')) == 4
profundidad = len(ventana.history._undo) if hasattr(ventana.history, '_undo') else None
orden('4,7', '10,10')
intro()
intro()
assert ventana.tools.tool is None, mensajes[-3:]
esperar()
assert len(de_clase('wall')) == 7, 'el lado común con el primer rectángulo no se repite'
ventana.history.undo()
assert len(de_clase('wall')) == 4, 'un rectángulo se deshace en un paso'
ventana.history.redo()

# 2. Carpinterías
sur = next(e for e, m in de_clase('wall') if m['a'] == [0.0, 0.0] and m['b'][0] == 10)
este = next(e for e, m in de_clase('wall') if m['a'][0] == 10 and m['b'] == [10.0, 7.0])
for muro, sitio, ancho, antepecho, alto, tipo in ((sur, 1.5, 1.2, .9, 1.2, 'window'), (sur, 4.5, .9, 0, 2.1, 'door'),
                                                  (sur, 7, 1.6, .9, 1.2, 'window'), (este, 3, 1.2, .9, 1.2, 'window')):
    mod('transactions').apply_architectural_change(contexto, mod('architectural_v10').create_opening(
        muro, sitio, ancho, antepecho, alto, kind=tipo), kind='opening')
esperar()

# 3. Todo el exterior acotado con un Intro
orden('COTAEXTERIOR')
intro()
esperar()
cotas = mod('cotas_exteriores').puestas(ventana.document.doc)
assert cotas and all(c[0].dxf.layer == 'ARQ-COTAS@P00' for c in cotas), mensajes[-2:]

# 4. Etiquetas: todas las carpinterías y un muro
orden('ETIQUETAARQ', 'T')
ventana.tools.tool.on_point((2.0, 6.85))
ventana.tools.tool.on_point((4.2, 5.2))
intro()
esperar()
etiquetas = mod('etiquetas').etiquetas(ventana.document.doc)
assert len(etiquetas) == 5, mensajes[-6:]
foto('planta.png', (-2.3, -2.3, 12.4, 12.4), 'BLACK')

# 5. La planta entera a las otras dos, con la ficha real
def marcar(dialogo):
    lista = dialogo._arq['plantas']
    for i in range(lista.count()):
        lista.item(i).setCheckState(Qt.Checked)


antes = len(de_clase('wall'))
aceptar_ficha(marcar, 'ficha_copiar.png')
orden('COPIARPLANTA')
esperar()
assert len(de_clase('wall')) == 3 * antes, mensajes[-6:]
alturas = {m['level']: m['height'] for _e, m in de_clase('wall')}
print(alturas)
assert len(mod('cotas_exteriores').puestas(ventana.document.doc)) == len(cotas)

# 6. Los cuatro alzados
orden('ALZADOARQ', 'U')
ventana.tools.tool.preview_segments((0, 0))
orden('20,0')
esperar()
vistas = mod('vistas_arq').vistas(ventana.document.doc)
assert sorted(m['nombre'] for _e, m in vistas) == ['ESTE', 'NORTE', 'OESTE', 'SUR'], mensajes[-3:]
foto('alzados.png', (19, -2, 87, 11))
ventana.document.doc.saveas(salida / 'recorrido.dxf')
assert not errores, errores
print('\n'.join(m for m in mensajes if m.split(':')[0] in ('COTAEXTERIOR', 'ETIQUETAARQ', 'COPIARPLANTA', 'ALZADOARQ')))
print('RECORRIDO CORRECTO')
