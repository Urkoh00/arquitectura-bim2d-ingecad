# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorrido en la ventana real: ventana de tejado, buhardilla, sección quebrada y cotas de alturas.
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


# Casa de dos plantas con muros hasta la cubierta
catalogo = mod('levels').load(ventana.document)
catalogo['levels'].append({'id': 'primera', 'name': 'Planta primera', 'elevation': 3.0})
mod('levels').apply(contexto, catalogo)
V = mod('architectural_v10')
aplicar = mod('transactions').apply_architectural_change
baja = catalogo['levels'][0]['id']
C, CAD = mod('cubiertas'), mod('cubiertas_cad')
modelo = C.crear_fuente([(0, 0), (12, 0), (12, 9), (0, 9)], nivel_id='primera', pendiente=0.6, vuelo=0.5, espesor=0.25,
                        desfase=1.2, nombre='Tejado')
for lado in (modelo['edges'][1], modelo['edges'][3]):
    lado.update(role='gable', slope=None, overhang=0.3)
for altura in (0.0, 3.0):
    mod('slabs').apply_new(contexto, [(0, 0), (12, 0), (12, 9), (0, 9)], thickness=0.3, top_offset=altura)
aplicar(contexto, CAD.crear(C.resolver(modelo)), kind='roof')
esperar()
(cubierta, datos), = de_clase('roof')
esquinas = [(.15, .15), (11.85, .15), (11.85, 8.85), (.15, 8.85)]
muros = []
for nivel, cota, extra in ((baja, 0.0, {'height': 2.7}), ('primera', 3.0, {'height_constraint': 'roof', 'roof_id': datos['id']})):
    tabiques = [((6, .3), (6, 4.6))] if nivel == baja else []
    for a, b in [*zip(esquinas, esquinas[1:] + esquinas[:1]), *tabiques]:
        cambio = V.create_wall(a, b, 0.3, base=cota, level_id=nivel, **extra)
        aplicar(contexto, cambio)
        muros.append(cambio.entity)
for muro, sitio, ancho, antepecho, alto, clase in (
        (0, 1.5, 1.4, 1.0, 1.2, 'ventana'), (0, 8.2, 1.4, 1.0, 1.2, 'ventana'), (0, 4.9, 1.0, 0.0, 2.1, 'puerta'),
        (1, 3.5, 1.4, 1.0, 1.2, 'ventana'), (6, 3.6, 1.4, 0.9, 1.2, 'ventana'), (2, 5.0, 1.6, 1.0, 1.2, 'ventana')):
    aplicar(contexto, V.create_opening(muros[muro], sitio, ancho, antepecho, alto, clase))
esperar()


# 1. Buhardilla y ventanas de tejado, con su ficha y el punto en planta
def buhardilla(dialogo):
    dialogo._arq['width'].setValue(2.0)
    dialogo._arq['win_width'].setValue(1.2)
    dialogo.resize(470, 820)


aceptar_ficha(buhardilla, 'ficha_buhardilla.png')
orden('BUHARDILLA')
herramienta = ventana.tools.tool
assert herramienta is not None and herramienta.name == 'BUHARDILLA', mensajes[-4:]
assert len(herramienta.preview_segments((4.0, 1.0))) > 10 and len(herramienta.preview_segments((4.0, 4.0))) == 2
herramienta.on_point((4.0, 1.0))
esperar()
intro()
aceptar_ficha(None, 'ficha_ventana.png')
orden('VENTANATEJADO')
for punto in ((8.0, 1.8), (10.0, 1.8), (6.0, 7.0)):
    ventana.tools.tool.on_point(punto)
    esperar()
intro()
assert len(de_clase('roof_opening')) == 4, mensajes[-6:]

# 2. Mover y deshacer con las órdenes de IngeCAD; agarre de la pieza
from core.actions import EraseCommand, move_entities
H = mod('cubiertas_huecos')
pieza = lambda ident: next(p for p in H.lista(CAD.leer(cubierta)) if p['id'] == ident)
portador, marca = next((e, m) for e, m in de_clase('roof_opening') if abs(m['anchor'][0] - 10) < 1e-6)
ventana.history.execute(move_entities([portador], -0.4, 0.3))
esperar()
assert abs(pieza(marca['opening_id'])['xy'][0] - 9.6) < 1e-6
ventana.history.undo()
esperar()
portador, marca = next((e, m) for e, m in de_clase('roof_opening') if abs(m['anchor'][1] - 7) < 1e-6)
ventana.history.execute(EraseCommand([portador]))
esperar()
assert len(H.lista(CAD.leer(cubierta))) == 3 and len(de_clase('roof_opening')) == 3
ventana.history.undo()
esperar()
assert len(H.lista(CAD.leer(cubierta))) == 4


# 3. Doble clic: la ficha de la pieza, no la de la cubierta
def mas_larga(dialogo):
    assert dialogo.windowTitle() == 'Ventana de tejado'
    dialogo._arq['length'].setValue(1.4)


portador, marca = next((e, m) for e, m in de_clase('roof_opening') if abs(m['anchor'][0] - 8) < 1e-6)
aceptar_ficha(mas_larga)
assert mod('double_click').on_double_click(contexto, portador)
esperar()
assert pieza(marca['opening_id'])['length'] == 1.4
foto('planta_tejado.png', (-1.2, -1.2, 13.2, 10.2), 'BLACK')

# 4. Alzados del edificio y sección quebrada, con cotas de alturas
orden('ALZADOARQ', 'cOtas', 'cUatro')
ventana.tools.tool.on_point((20, 0))
esperar()
assert len(mod('vistas_arq').vistas(ventana.document.doc)) == 4, mensajes[-6:]
orden('SECCIONARQ', 'Quebrada')
for punto in ((8.0, -1.2), (8.0, 4.0), (4.0, 4.1), (4.1, 10.2)):
    ventana.tools.tool.overlay(punto)
    ventana.tools.tool.on_point(punto)
intro()
ventana.tools.tool.on_point((0, 5))
ventana.tools.tool.on_point((20, -14))
esperar()
(ancla, seccion), = [(e, m) for e, m in mod('vistas_arq').vistas(ventana.document.doc) if m['tipo'] == 'seccion']
assert len(seccion['quiebros']) == 1 and seccion['cotas_alturas'] == ['huecos', 'niveles', 'total'], mensajes[-6:]
estados = mod('vistas_estado').estados(ventana.document.doc)
assert all(e['estado'] == 'al día' for *_x, e in estados), estados
foto('alzados.png', (16, -3, 16 + 80, 11), 'BLACK')
foto('alzado.png', (57, -2.2, 78, 9.5), 'BLACK')
foto('seccion.png', (16.5, -16.5, 35.5, -4.5), 'BLACK')
foto('linea.png', (-2.6, -2.4, 13.2, 11.6), 'BLACK')

# 5. Quitar las cotas con COTASVISTA y deshacer
orden('COTASVISTA', 'Quitar', 'toDas')
esperar()
assert not [1 for _e, m in de_clase('arq_view_detail') if m['role'] == 'cota']
ventana.history.undo()
esperar()
assert [1 for _e, m in de_clase('arq_view_detail') if m['role'] == 'cota']
contrato = mod('exchange').build(ventana.document.doc)
assert not contrato['issues'], contrato['issues']
assert sum(e['ifc_class'] == 'IfcWindow' for e in contrato['elements']) == 5 + 4
ventana.document.doc.saveas(salida / 'casa.dxf')
import ezdxf
leido = ezdxf.readfile(salida / 'casa.dxf')
guardada, = [meta(e) for e in leido.modelspace() if (meta(e) or {}).get('kind') == 'roof']
assert len(guardada['openings']) == 4
assert not errores, errores
print('RECORRIDO CORRECTO')
os._exit(0)
