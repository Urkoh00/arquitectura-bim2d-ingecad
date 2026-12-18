# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha única de la selección (FICHAARQ) y sección «Arquitectura» del menú del botón derecho (v1.49.43).
import pytest
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_usabilidad1_agarres import Session, module

plugin = integracion.plugin


def _escena(plugin):
    sesion = Session(plugin)
    arq, tr = module(sesion, 'architectural_v10'), module(sesion, 'transactions')
    ctx = sesion.tool('MURO').ctx
    muros = []
    for a, b, h in (((0, 0), (6, 0), 3.0), ((0, 4), (6, 4), 2.7), ((0, 0), (0, 4), 3.0)):
        cambio = arq.create_wall(a, b, .2, h, 0, 'eje')
        tr.apply_architectural_change(ctx, cambio)
        muros.append(cambio.entity)
    ventanas = []
    for x in (1.0, 3.5):
        cambio = arq.create_opening(muros[0], x, 1.2, .9, 1.2, 'window')
        tr.apply_architectural_change(ctx, cambio, kind='opening')
        ventanas.append(cambio.entity)
    return sesion, ctx, muros, ventanas


def test_grupos_de_una_mezcla(plugin):
    sesion, ctx, muros, ventanas = _escena(plugin)
    FU = modulo(plugin, 'ficha_unica')
    grupos = FU.grupos(ctx, [*muros, *ventanas])
    assert [FU.etiqueta(g, len(m)) for g, m in grupos] == ['Muros (3)', 'Ventanas (2)']


def test_varios_iguales_solo_cambia_lo_cambiado(plugin):
    sesion, ctx, muros, ventanas = _escena(plugin)
    FU = modulo(plugin, 'ficha_unica')
    antes = dict(sesion.meta(muros[0]))
    despues = {**antes, 'thickness': .3, 'material': 'Ladrillo', 'a': [9, 9], '_wall_spec': object()}
    assert FU.cambios(antes, despues) == {'thickness': .3, 'material': 'Ladrillo'}
    assert FU.aplicar_grupo(ctx, muros, antes, despues) == 3
    assert [sesion.meta(m)['thickness'] for m in muros] == [.3, .3, .3]
    assert [sesion.meta(m)['height'] for m in muros] == [3.0, 2.7, 3.0]      # lo suyo se conserva
    assert [sesion.meta(m)['a'] for m in muros] == [[0, 0], [0, 4], [0, 0]]
    sesion.history.undo()                                                     # un solo Deshacer
    assert [sesion.meta(m)['thickness'] for m in muros] == [.2, .2, .2]
    # Ventanas: el ancho de una sola no viaja; la altura cambiada, sí.
    v0 = dict(sesion.meta(ventanas[0]))
    assert FU.aplicar_grupo(ctx, ventanas, v0, {**v0, 'height': 1.3}) == 2
    assert [sesion.meta(v)['height'] for v in ventanas] == [1.3, 1.3]
    assert [sesion.meta(v)['offset'] for v in ventanas] == [1.0, 3.5]


def test_el_cuadro_de_grupos():
    from PySide6.QtWidgets import QApplication

    from arquitectura_ingecad import ficha_unica as FU

    app = QApplication.instance() or QApplication([])
    lista = [(('wall', ''), [1, 2]), (('opening', 'ventana'), [3])]
    dialogo, elegir = FU.formulario(type('C', (), {'services': None})(), lista)
    assert dialogo._arq['lista'].count() == 2
    dialogo._arq['lista'].setCurrentRow(1)
    dialogo._arq['solo'].click()
    assert elegir() == ('seleccionar', 1)
    assert not dialogo.grab().isNull()
    app.processEvents()


def test_las_entradas_segun_la_seleccion():
    from arquitectura_ingecad import menu_contextual as M

    un_muro = [o for _t, o in M.entradas({'wall'}, 1)]
    assert un_muro[0] == 'FICHAARQ' and 'COTAVECINO' in un_muro and 'MOVERCARP' not in un_muro
    varios = [o for _t, o in M.entradas({'wall', 'opening'}, 4)]
    assert 'COTAVECINO' not in varios and 'FICHAARQ' in varios and 'COPIARPLANTA' in varios
    assert 'MOVERCARP' in [o for _t, o in M.entradas({'opening'}, 1)]


def test_la_seccion_se_anade_arriba_y_lanza_la_orden():
    from PySide6.QtWidgets import QApplication, QMenu

    from arquitectura_ingecad import menu_contextual as M

    app = QApplication.instance() or QApplication([])
    menu = QMenu()
    menu.addAction('Borrar')
    lanzadas = []
    ctx = type('C', (), {'run_command': lambda self, *o: lanzadas.extend(o)})()
    M.completar(menu, ctx, [('Ficha…', 'FICHAARQ'), ('Cota a los muros vecinos', 'COTAVECINO')])
    textos = [a.text() for a in menu.actions()]
    assert textos[:3] == ['Arquitectura', 'Ficha…', 'Cota a los muros vecinos'] and textos[-1] == 'Borrar'
    menu.actions()[2].trigger()
    assert lanzadas == ['COTAVECINO']
    app.processEvents()


def test_ficha_texto_lleva_lo_cambiado_a_todo_el_grupo(plugin):
    sesion, ctx, muros, _ventanas = _escena(plugin)
    herramienta = sesion.tool('-FICHAARQ')
    herramienta.on_selection(muros)
    assert herramienta._grupo == muros
    datos = dict(sesion.meta(muros[0]))
    assert herramienta._aplicar_a_varios({**datos, 'material': 'Bloque'})
    assert [sesion.meta(m)['material'] for m in muros] == ['Bloque'] * 3
