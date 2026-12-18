# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorrido en la ventana real: zona por municipio, cota a vecinos con candado, menú contextual, ficha única y escaleras (v1.49.43).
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


def capturar_viewport(nombre):
    app.processEvents()
    assert ventana.viewport.grab().save(str(salida / nombre))


def esperar_popup(accion, limite=10):
    """Ejecuta ``accion(menu o diálogo)`` sobre el siguiente desplegable o cuadro modal y lo cierra."""
    fin = time.monotonic() + limite

    def mirar():
        emergente = QApplication.activePopupWidget() or QApplication.activeModalWidget()
        if emergente is None:
            assert time.monotonic() < fin, 'No apareció el menú o el cuadro esperado'
            QTimer.singleShot(30, mirar)
            return
        accion(emergente)

    QTimer.singleShot(60, mirar)


# 1. PROYECTOARQ: la zona sale del municipio (documento reconocido de Extremadura)
def emplazamiento(dialogo):
    a = dialogo._arq
    a['provincia'].setCurrentIndex(a['provincia'].findData('Badajoz'))
    a['municipio'].setEditText('Fregenal de la Sierra')
    app.processEvents()
    assert 'DR-052/16' in a['resultado'].text() and 'C3' in a['resultado'].text(), a['resultado'].text()
    dialogo.resize(900, 900)


aceptar_ficha(emplazamiento, 'ficha_proyecto.png')
orden('PROYECTOARQ')
esperar()
general = mod('parameters_arq').general_options(ventana.document)
assert (general['zona_cte'], general['severidad_verano']) == ('C', 3), general
assert general['emplazamiento']['origen_zona'] == 'documento', general['emplazamiento']

# 2. Cotas a los vecinos del tabique: escribir una medida y poner el candado
from PySide6.QtCore import QObject
cotas = mod('cotas_seleccion_modelo')
tabique, oeste = muros[4], muros[3]
contexto.select(cotas.representantes(contexto, tabique))
QTest.qWait(500)
controlador = ventana.viewport.findChild(QObject, 'arq_cotas_seleccion')
assert controlador is not None and controlador.datos is not None, mensajes[-3:]
assert set(controlador.datos['vecinos']) == {'vecino_a', 'vecino_b'}, controlador.datos.get('vecinos')
assert controlador.botones['vecino_b'].isVisible() and controlador.candados['vecino_a'].isVisible()
capturar_viewport('cotas_vecinos.png')


def foto_cotas(nombre, caja, datos):
    """Planta con las cotas de la selección encima, como se ven al seleccionar el muro."""
    from ezdxf.addons.drawing import Frontend, RenderContext, config
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ancho, alto = caja[2] - caja[0], caja[3] - caja[1]
    figura = plt.figure(figsize=(12, 12 * alto / ancho), dpi=150)
    ejes = figura.add_axes([0, 0, 1, 1])
    Frontend(RenderContext(ventana.document.doc), MatplotlibBackend(ejes), config=config.Configuration(
        background_policy=config.BackgroundPolicy.WHITE, color_policy=config.ColorPolicy.BLACK,
        lineweight_scaling=0.6)).draw_layout(ventana.document.doc.modelspace(), finalize=False)
    pixel = ancho / 1800
    titulos = {'vecino_a': 'Vecino A', 'vecino_b': 'Vecino B', 'longitud': 'Longitud', 'espesor': 'Espesor'}
    for rol, dim in cotas.dimensiones(datos, pixel, ventana.document).items():
        for a, b in dim.segments(pixel):
            ejes.plot([a[0], b[0]], [a[1], b[1]], color='#1f5f8b', linewidth=1.2)
        (x, y), angulo, _alto = dim.text_place(pixel)
        candado = ' (con candado)' if datos.get('candados', {}).get(rol) else ''
        ejes.text(x, y, f"{titulos.get(rol, rol)}: {dim.text}{candado}".replace('.', ','), rotation=angulo,
                  ha='center', va='bottom', fontsize=9, color='#0f141b',
                  bbox={'facecolor': 'white', 'edgecolor': '#1f5f8b', 'pad': 2})
    ejes.set_aspect('auto')
    ejes.axis('off')
    ejes.set_xlim(caja[0], caja[2])
    ejes.set_ylim(caja[1], caja[3])
    figura.savefig(salida / nombre)
    plt.close(figura)


foto_cotas('cotas_vecinos_planta.png', (-0.5, -0.5, 12.5, 5.5), controlador.datos)
controlador.editar('vecino_b')
controlador.editor.setText('5')
controlador.confirmar()
esperar()
assert abs(meta(tabique)['a'][0] - (11.85 - 0.15 - 5.0 - 0.15)) < 1e-6, (meta(tabique)['a'], mensajes[-3:])
QTest.qWait(400)
controlador.candados['vecino_a'].click()
esperar()
assert meta(tabique).get('candados'), mensajes[-3:]
QTest.qWait(400)
capturar_viewport('candado.png')
x_tabique = meta(tabique)['a'][0]
mod('paleta_arq').aplicar(contexto, [oeste], 'centro_x', -0.35)
esperar()
assert abs(meta(oeste)['a'][0] + 0.35) < 1e-6
assert abs(meta(tabique)['a'][0] - (x_tabique - 0.5)) < 1e-6, (meta(tabique)['a'], mensajes[-3:])
ventana.history.undo()
esperar()
assert abs(meta(tabique)['a'][0] - x_tabique) < 1e-6 and abs(meta(oeste)['a'][0] - 0.15) < 1e-6

# 3. Menú del botón derecho con un muro seleccionado
contexto.select(cotas.representantes(contexto, muros[0]))
QTest.qWait(300)
vistos = []


def leer_menu(menu):
    vistos.extend(a.text() for a in menu.actions())
    assert menu.grab().save(str(salida / 'menu_contextual.png'))
    menu.close()


esperar_popup(leer_menu)
centro = ventana.viewport.rect().center()
QTest.mouseClick(ventana.viewport, Qt.RightButton, Qt.NoModifier, centro)
QTest.qWait(300)
assert vistos[:2] == ['Arquitectura', 'Ficha…'], vistos
assert 'Cota a los muros vecinos' in vistos and 'Copiar a otras plantas' in vistos, vistos

# 4. FICHAARQ con una mezcla de muros y ventanas: quedarse solo con las ventanas
ventanas = [e for e, m in de_clase('opening') if m['type'] == 'window']
contexto.select([*cotas.representantes(contexto, muros[0]), *(e for v in ventanas for e in cotas.representantes(contexto, v))])
QTest.qWait(200)


def solo_ventanas(dialogo):
    lista = dialogo._arq['lista']
    textos = [lista.item(k).text() for k in range(lista.count())]
    assert textos[0].startswith('Muros') and any(t.startswith('Ventanas') for t in textos), textos
    lista.setCurrentRow(next(k for k, t in enumerate(textos) if t.startswith('Ventanas')))
    dialogo.resize(600, 320)
    app.processEvents()
    assert dialogo.grab().save(str(salida / 'ficha_mezcla.png'))
    dialogo._arq['solo'].click()


esperar_popup(solo_ventanas)
orden('FICHAARQ')
esperar()
elegidos = {meta(e)['id'] for e in contexto.selection if (meta(e) or {}).get('kind') == 'opening'}
assert elegidos and all(meta(e)['type'] == 'window' for e in contexto.selection if (meta(e) or {}).get('kind') == 'opening')

# 5. Escalera de caracol con su ficha
contexto.select([])
QTest.qWait(200)


def caracol(dialogo):
    a = dialogo._arq
    a['stair_type'].setCurrentIndex(a['stair_type'].findData('caracol'))
    a['width'].setValue(0.9)
    a['turn'].setValue(300.0)
    a['core'].setValue(0.10)
    a['risers'].setValue(15)
    a['rise'].setValue(2.8)
    dialogo.resize(660, 900)


aceptar_ficha(caracol, 'ficha_caracol.png')
orden('ESCALERAARQ')
herramienta = ventana.tools.tool
assert herramienta is not None and herramienta.name == 'ESCALERAARQ', mensajes[-4:]
herramienta.on_point((15.0, 1.0))
herramienta.on_point((16.0, 1.0))
esperar()
(escalera, datos_escalera), = de_clase('stair')
assert datos_escalera['stair_type'] == 'caracol' and datos_escalera['turn'] == 300.0, datos_escalera
assert mod('escaleras').tipo_ifc(mod('escaleras').leer(escalera)) == 'SPIRAL_STAIR'

# 6. Escalera por su recorrido y punto nuevo con PUNTOESCALERA
ET = mod('escalera_tools')
arranque, angulo, local = ET.en_local([(14.0, 5.0), (17.0, 5.0), (17.0, 7.0)])
ET.insertar(contexto, arranque, angulo, {'stair_type': 'trazado', 'corner': 'compensada', 'path': local,
                                         'risers': 18, 'rise': 2.8})
esperar()
recorrido = next(e for e, m in de_clase('stair') if m['stair_type'] == 'trazado')
agarres = mod('muros_agarres').AgarresArquitectura().grips(recorrido)
assert sum(1 for g in agarres if g[2] == mod('escaleras_agarres').NUEVO) == 2
contexto.select([recorrido])
QTest.qWait(200)
orden('PUNTOESCALERA')
ventana.tools.tool.on_point((18.5, 8.5))
esperar()
intro()
esperar()
assert len(mod('escaleras').leer(recorrido)['path']) == 4, mensajes[-3:]
ventana.history.undo()
esperar()
assert len(mod('escaleras').leer(recorrido)['path']) == 3
ventana.history.redo()
esperar()
contexto.select([])
foto('planta.png', (-1.5, -1.5, 20.0, 10.5), 'BLACK')

contrato = mod('exchange').build(ventana.document.doc)
assert not contrato['issues'], contrato['issues']
assert 'SPIRAL_STAIR' in {e['enums']['PredefinedType'] for e in contrato['elements'] if e['ifc_class'] == 'IfcStair'}
ventana.document.doc.saveas(salida / 'casa.dxf')
assert not errores, errores
print('RECORRIDO CORRECTO')
os._exit(0)
