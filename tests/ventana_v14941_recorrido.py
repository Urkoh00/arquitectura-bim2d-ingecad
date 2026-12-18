# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorrido en la ventana real: clima de referencia, OBSTACULOARQ, doble carpintería y sombra geométrica (v1.49.41).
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
os.environ['ARQ_PERFIL'] = 'térmico'
os.environ['ARQ_CONFIG_CLIMAS'] = str(salida / 'climas.json')
from core.plugins import PluginContext, load_plugin
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from views.main_window import MainWindow

from tests.clima_sintetico import sintetico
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


# 0. La carpeta de climas y los datos del proyecto
climas = salida / 'climas'
climas.mkdir(exist_ok=True)
(climas / 'zonaC3.met').write_text(sintetico(40.0, 'C3_peninsula'), encoding='latin-1')
orden(f'BIBLIOTECAHE climas {climas}')
assert any('1 climas' in m for m in mensajes), mensajes[-3:]
P = mod('parameters_arq')
valores = P.load_defaults(ventana.document)
valores['general'].update(zona_cte='C', severidad_verano=3)
valores['general']['emplazamiento'].update(provincia='Madrid')
P.guardar_parametros(contexto, valores)
general = P.general_options(ventana.document)

# 1. El bloque de enfrente: polilínea y OBSTACULOARQ con su ficha
contorno = ventana.document.doc.modelspace().add_lwpolyline([(-4, -14), (16, -14), (16, -22), (-4, -22)], close=True)


def ficha_obstaculo(dialogo):
    dialogo._arq['height'].setValue(11.0)
    dialogo._arq['name'].setText('Bloque de enfrente')


aceptar_ficha(ficha_obstaculo, 'ficha_obstaculo.png')
orden('OBSTACULOARQ')
ventana.tools.tool.on_selection([contorno])
esperar()
(vecino, datos_vecino), = de_clase('shade_obstacle')
assert datos_vecino['height'] == 11.0 and datos_vecino['name'] == 'Bloque de enfrente', datos_vecino
assert contorno.dxf.handle not in {e.dxf.handle for e in ventana.document.doc.modelspace()}
ventana.history.undo()
esperar()
assert not de_clase('shade_obstacle')
ventana.history.redo()
esperar()


# 2. Doble carpintería desde la ficha de la ventana de la izquierda
def con_doble(dialogo):
    a = dialogo._arq
    a['doble'].setChecked(True)
    a['doble_uh'].setValue(5.7)
    a['doble_rs'].setValue(0.17)
    dialogo.resize(1100, 1000)
    from PySide6.QtWidgets import QScrollArea
    for area in dialogo.findChildren(QScrollArea):
        area.ensureWidgetVisible(a['doble_rs'], 50, 400)


ventanas = [e for e, m in de_clase('opening') if m['type'] == 'window']
primera = min(ventanas, key=lambda e: meta(e)['offset'] if meta(e)['wall_id'] == meta(muros[0])['id'] else 99)
aceptar_ficha(con_doble, 'ficha_doble.png')
assert mod('double_click').on_double_click(contexto, primera)
esperar()
datos = meta(primera)
assert datos['doble'] and datos['doble_operation'] == 'SLIDING' and datos['doble_uh'] == 5.7, datos

# 3. La sombra geométrica de las ventanas de la fachada sur
HE, HH = mod('he_envolvente'), mod('he_huecos')
modelo_he = HE.preparar(ventana.document.doc)
sur = sorted((e for e in ventanas if meta(e)['wall_id'] == meta(muros[0])['id']), key=lambda e: meta(e)['offset'])
resultados = []
for hueco in sur:
    geometria = HE.contexto({**meta(hueco), 'he_g_vidrio': 0.6, 'he_uh': 5.7}, modelo_he, general)
    assert 'sombra' in geometria, geometria.get('motivo_clima')
    solares = HH.factores_solares({**meta(hueco), 'he_g_vidrio': 0.6}, geometria)
    assert solares['causa'] == 'cálculo geométrico', solares
    resultados.append(geometria['sombra'])
    assert 'Bloque de enfrente' in geometria['sombra']['nombres'].values(), geometria['sombra']['nombres']
print('Fsh geométrico de la fachada sur:', [round(r['Fsh'], 3) for r in resultados])
assert HH.uh_efectiva({**meta(primera), 'he_uh': 5.7})[0] < 3.0
ventana.document.doc.saveas(salida / 'casa.dxf')
orden(f'BIBLIOTECAHE perfil {salida / "perfiles.csv"}')
print(mensajes[-2:])
HE.escribir_csv(ventana.document.doc, salida / 'envolvente.csv')
assert (salida / 'perfiles.csv').read_text(encoding='utf-8-sig').count('\n') > 18
foto('planta.png', (-1.5, -3.0, 12.5, 2.0), 'BLACK')
foto('emplazamiento.png', (-6.0, -24.0, 18.0, 10.0), 'BLACK')

contrato = mod('exchange').build(ventana.document.doc)
assert not contrato['issues'], contrato['issues']
rellenos = [e for e in contrato['elements'] if e['ifc_class'] == 'IfcWindow' and e['id'].startswith(datos['id'])]
assert len(rellenos) == 2 and len({e['fills'] for e in rellenos}) == 1, [e['id'] for e in rellenos]
assert [e['params'].get('shading_kind') for e in contrato['elements'] if e['ifc_class'] == 'IfcShadingDevice'] == ['obstaculo']
ventana.document.doc.saveas(salida / 'casa.dxf')
assert not errores, errores
print('RECORRIDO CORRECTO')
os._exit(0)
