# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorrido en la ventana real: fijos, brochales, memoria de carpintería y agarres de la escalera.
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
        cambio = V.create_wall(a, b, 0.3, base=cota, level_id=nivel, **extra)
        aplicar(contexto, cambio)
        muros.append(cambio.entity)
for muro, sitio, ancho, antepecho, alto, clase in (
        (0, 1.5, 1.4, 1.0, 1.2, 'ventana'), (0, 8.2, 1.4, 1.0, 1.2, 'ventana'), (0, 4.9, 1.0, 0.0, 2.1, 'puerta'),
        (1, 3.5, 1.4, 1.0, 1.2, 'ventana'), (6, 3.6, 1.4, 0.9, 1.2, 'ventana'), (2, 5.0, 1.6, 1.0, 1.2, 'ventana')):
    aplicar(contexto, V.create_opening(muros[muro], sitio, ancho, antepecho, alto, clase), kind='opening')
esperar()


# 1. Puerta con fijos laterales y montante, desde su ficha
def con_fijos(dialogo):
    a = dialogo._arq
    a['fijo_inicio'].setValue(0.40)
    a['fijo_final'].setValue(0.40)
    a['fijo_superior'].setValue(0.45)
    a['height'].setValue(2.55)
    a['leaf'].setValue(0.885)
    dialogo.resize(1100, 860)


puerta, = [e for e, m in de_clase('opening') if m['type'] == 'door']
aceptar_ficha(con_fijos, 'ficha_puerta.png')
assert mod('double_click').on_double_click(contexto, puerta)
esperar()
datos = meta(puerta)
assert (datos['fijo_inicio'], datos['fijo_superior']) == (0.40, 0.45) and abs(datos['width'] - (0.885 + 0.06 + 0.8)) < 1e-9, datos
grande = [e for e, m in de_clase('opening') if m['width'] == 1.6][0]
aplicar(contexto, V.edit_opening(grande, width=2.4, fijo_inicio=0.5, fijo_final=0.5, proteccion='persiana'), kind='opening')
esperar()

# 2. Ventanas de la cubierta, sus brochales y los recintos
aceptar_ficha(None)
orden('BUHARDILLA')
ventana.tools.tool.on_point((3.5, 1.0))
esperar()
intro()
aceptar_ficha(None)
orden('VENTANATEJADO')
for punto in ((8.5, 2.2), (10.2, 2.2)):
    ventana.tools.tool.on_point(punto)
    esperar()
intro()
barras = [b for b in E.generar(CAD.leer(cubierta)) if b['role'] == 'brochal']
assert len(barras) == 6, len(barras)
foto('brochales.png', (-1.2, -1.2, 13.2, 5.5), 'BLACK')
catalogo = mod('levels').load(ventana.document)
catalogo['active'] = 'primera'
mod('levels').apply(contexto, catalogo)
spaces, bands = mod('geom.spaces'), mod('geom.bands')
red = bands.solve_records(*mod('exchange').read_model(ventana.document.doc)[:2])
red = bands.solve_records([m for m in mod('exchange').read_model(ventana.document.doc)[0] if m[1]['level_id'] == 'primera'], [])
sala, motivo = spaces.space_at(red, (6.0, 6.0))
assert sala is not None, motivo
aplicar(contexto, mod('wall_tools').create_space((6.0, 6.0), sala, name='Estudio', number=1, height=2.5, base=3.0,
                                                 level_id='primera', level='Planta primera')[0], kind='space')
esperar()

# 3. Escalera por su recorrido: agarre real, con vista previa, Esc y soltar
escaleras, ET = mod('escaleras'), mod('escalera_tools')
catalogo['active'] = baja
mod('levels').apply(contexto, catalogo)
arranque, angulo, local = ET.en_local([(7.5, 1.6), (10.4, 1.6), (10.4, 4.2)])
ET.insertar(contexto, arranque, angulo, {'stair_type': 'trazado', 'corner': 'compensada', 'path': local, 'risers': 18, 'rise': 3.0,
                                         'slab_hole': 'todo', 'handrail_outer': 'pasamanos'})
esperar()
(escalera, _m), = de_clase('stair')
PREVIA = mod('escaleras_agarres').PREVIA
ventana.tools.selection = {escalera.dxf.handle} if isinstance(ventana.tools.selection, set) else [escalera.dxf.handle]
agarres = ventana.tools.grip_points()
assert len(agarres) == 4, agarres
ultimo = agarres[2]
assert abs(ultimo[0] - 10.4) < 1e-6 and abs(ultimo[1] - 4.2) < 1e-6
ventana.tools.begin_grip_drag(ultimo)
anchos = set()
for y in (4.5, 5.0, 5.6):
    ventana.tools.update_grip_drag(10.4, y)
    app.processEvents()
    anchos.add(len(ventana.document.doc.blocks.get(PREVIA)))
    caja = __import__('ezdxf').bbox.extents(escalera.virtual_entities())
    assert abs(caja.extmax.y - y) < 0.35, (y, caja)
ventana.grab().save(str(salida / 'agarre_en_curso.png'))
ventana.tools.finish_grip_drag(10.4, 5.2)
esperar()
puntos = mod('escaleras_agarres').en_planta(escaleras.leer(escalera))
assert abs(puntos[2][1] - 5.2) < 1e-6 and abs(puntos[0][0] - 7.5) < 1e-6, puntos
assert PREVIA not in ventana.document.doc.blocks
assert any(m.startswith('Escalera: ') for m in mensajes), mensajes[-4:]
ventana.history.undo()
esperar()
assert abs(mod('escaleras_agarres').en_planta(escaleras.leer(escalera))[2][1] - 4.2) < 1e-6
ventana.history.redo()
esperar()
foto('escalera.png', (6.2, 0.2, 12.4, 6.4), 'BLACK')

# 4. Memoria de carpintería con todo
MP = mod('memoria_plano')
MP.generar(contexto, {'accion': 'generar', 'modo': 'todo', 'planta': 'all', 'agrupar': 'marca', 'escala': 50, 'huecos': True,
                      'rotulos': True, 'seccion': True}, (16.0, 12.0))
esperar()
(_ancla, plano), = MP.planos(ventana.document.doc)
marcas = {f['marca']: f for f in plano['rows']}
assert marcas['T1']['unidades'] == 2 and marcas['T1']['recintos'] == ['Estudio'], marcas
assert not MP.avisos(ventana.document.doc)
import ezdxf.bbox
caja = ezdxf.bbox.extents([e for e in ventana.document.doc.modelspace() if (meta(e) or {}).get('schedule_id') == plano['id']])
foto('memoria.png', (caja.extmin.x - .3, caja.extmin.y - .3, caja.extmax.x + .3, caja.extmax.y + .3), 'BLACK')
foto('planta.png', (-1.2, -1.2, 13.2, 10.2), 'BLACK')
aire = mod('habitabilidad').luz_y_aire([r for r in mod('planta_recintos').leer(ventana.document.doc)['recintos']][0])
assert aire[0] > 0.9 + 2 * 0.78 * 1.18 - 1e-6, aire

contrato = mod('exchange').build(ventana.document.doc)
assert not contrato['issues'], contrato['issues']
ventana.document.doc.saveas(salida / 'casa.dxf')
assert not errores, errores
print('RECORRIDO CORRECTO')
os._exit(0)
