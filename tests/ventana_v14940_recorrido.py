# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorrido en la ventana real: lamas, aletas y toldo en la ficha, BALCON y sombra medida en el modelo.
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
E = mod('cubiertas_estructura')
modelo = C.crear_fuente([(0, 0), (12, 0), (12, 9), (0, 9)], nivel_id='primera', pendiente=0.6, vuelo=0.5, espesor=0.25,
                        desfase=1.2, nombre='Tejado')
for lado in (modelo['edges'][1], modelo['edges'][3]):
    lado.update(role='gable', slope=None, overhang=0.3)
modelo['structure'] = {**E.configuracion(), 'correas': False}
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
        exterior = {} if (a, b) in tabiques else {'cara_exterior': 'derecha'}
        cambio = V.create_wall(a, b, 0.3, base=cota, level_id=nivel, **extra, **exterior)
        aplicar(contexto, cambio)
        muros.append(cambio.entity)
for muro, sitio, ancho, antepecho, alto, clase in (
        (0, 1.5, 1.4, 1.0, 1.2, 'ventana'), (0, 8.2, 1.4, 1.0, 1.2, 'ventana'), (0, 4.9, 1.0, 0.0, 2.1, 'puerta'),
        (1, 3.5, 1.4, 1.0, 1.2, 'ventana'), (6, 3.6, 1.4, 0.9, 1.2, 'ventana'), (2, 5.0, 1.6, 1.0, 1.2, 'ventana')):
    aplicar(contexto, V.create_opening(muros[muro], sitio, ancho, antepecho, alto, clase), kind='opening')
esperar()


# 1. Lamas, aletas y toldo desde la ficha de una ventana
def con_sombras(dialogo):
    a = dialogo._arq
    a['lamas'].setCurrentIndex(a['lamas'].findData('verticales'))
    a['lamas_angulo'].setValue(30.0)
    a['aleta_inicio'].setValue(0.35)
    a['toldo'].setChecked(True)
    dialogo.resize(1100, 1000)


ventanas = [e for e, m in de_clase('opening') if m['type'] == 'window']
primera = min(ventanas, key=lambda e: meta(e)['offset'] if meta(e)['wall_id'] == meta(muros[0])['id'] else 99)
aceptar_ficha(con_sombras, 'ficha_sombras.png')
assert mod('double_click').on_double_click(contexto, primera)
esperar()
datos = meta(primera)
assert (datos['lamas'], datos['lamas_angulo'], datos['aleta_inicio'], datos['toldo']) == ('verticales', 30.0, 0.35, True), datos
assert datos['he_proteccion'] == 'otra'

# 2. BALCON de la planta primera sobre la ventana de la derecha
catalogo = mod('levels').load(ventana.document)
catalogo['active'] = 'primera'
mod('levels').apply(contexto, catalogo)
aceptar_ficha(lambda d: d._arq['vuelo'].setValue(1.2), 'ficha_balcon.png')
orden('BALCON')
for punto in ((8.0, 0.0), (10.2, 0.0), (9.0, -2.0)):
    ventana.tools.tool.on_point(punto)
    esperar()
intro()
(losa, datos_losa), = [(e, m) for e, m in de_clase('slab') if m.get('slab_kind') == 'balcon']
assert len([m for _e, m in de_clase('wall') if m.get('wall_category') == 'defensa']) == 3
ventana.history.undo()
esperar()
assert not [m for _e, m in de_clase('slab') if m.get('slab_kind') == 'balcon']
ventana.history.redo()
esperar()

# 3. La sombra medida en el modelo
HE, HH = mod('he_envolvente'), mod('he_huecos')
modelo_he = HE.preparar(ventana.document.doc)
derecha = max(ventanas, key=lambda e: meta(e)['offset'] if meta(e)['wall_id'] == meta(muros[0])['id'] else -1)
geometria = HE.contexto(meta(derecha), modelo_he, {'norte': 0})
assert geometria['voladizo']['nombre'] == 'Balcón', geometria
assert abs(geometria['voladizo']['vuelo'] - 1.2) < 1e-6 and abs(geometria['voladizo']['separacion'] - 0.65) < 1e-6
sombras, causa = HH.sombras_modelo(meta(derecha), geometria)
assert 'voladizo' in sombras and causa == ('voladizo' if sombras['voladizo'] < sombras['retranqueo'] else 'retranqueo'), sombras
izquierda = HE.contexto(meta(primera), modelo_he, {'norte': 0})
sombras_lamas, causa_lamas = HH.sombras_modelo(meta(primera), izquierda)
assert causa_lamas == 'lamas fijas' and sombras_lamas['lamas'] == 0.47, sombras_lamas
HE.escribir_csv(ventana.document.doc, salida / 'envolvente.csv')
foto('planta.png', (-1.5, -2.5, 12.5, 3.0), 'BLACK')

contrato = mod('exchange').build(ventana.document.doc)
assert not contrato['issues'], contrato['issues']
clases = sorted(e['enums']['PredefinedType'] for e in contrato['elements'] if e['ifc_class'] == 'IfcShadingDevice')
assert clases == ['AWNING', 'JALOUSIE', 'USERDEFINED'], clases
ventana.document.doc.saveas(salida / 'casa.dxf')
assert not errores, errores
print('RECORRIDO CORRECTO')
os._exit(0)
