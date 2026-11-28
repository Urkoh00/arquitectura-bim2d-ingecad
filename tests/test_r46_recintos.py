# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el anfitrión requiere la huella completa y conserva las capas y estados nativos.
import pytest

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_r46_edicion import reactores  # noqa: F401
from tests.test_r46_modelo import insertar

SPEC = cargar_perfil()


def recinto(sesion):
    puntos = [(0, 0), (5, 0), (5, 5), (0, 5)]
    room = {'outer': puntos, 'holes': [], 'area': 25, 'perimeter': 20}
    orden, datos = modulo('wall_tools').create_space(
        (2, 2), room, name='Estancia sintética', number='1', height=2.7,
        boundary_mode='polyline')
    modulo('transactions').apply_architectural_change(sesion.ctx, orden, kind='space')
    return datos


@pytest.mark.parametrize('tipo,y', [('inodoro', -0.5), ('mesa_comedor', -0.25)])
def test_no_asocia_si_solo_una_parte_del_simbolo_esta_dentro(tipo, y):
    sesion = Sesion(SPEC)
    recinto(sesion)
    pieza = insertar(sesion, tipo, punto=(0.5, y)).entity
    assert sesion.datos(pieza)['space_id'] is None


def test_pieza_contenida_conserva_capa_de_mobiliario_y_recalcula_anfitrion(reactores):
    from core import actions

    sesion = Sesion(SPEC)
    datos = recinto(sesion)
    modulo('levels').apply(sesion.ctx, modulo('levels').load(sesion.document))
    pieza = insertar(sesion, 'inodoro', punto=(1, 1)).entity
    assert sesion.datos(pieza)['space_id'] == datos['id']
    assert pieza.dxf.layer.startswith('ARQ-MOBILIARIO@')
    sesion.history.execute(actions.move_entities([pieza], 10, 0))
    assert sesion.datos(pieza)['space_id'] is None
    sesion.history.undo()
    assert sesion.datos(pieza)['space_id'] == datos['id']


@pytest.mark.parametrize('propiedad', ('locked', 'frozen', 'on'))
def test_nivel_inactivo_o_bloqueado_rechaza_insercion_sin_dejar_bloque(propiedad):
    sesion = Sesion(SPEC)
    niveles = modulo('levels')
    niveles.apply(sesion.ctx, niveles.load(sesion.document))
    nivel = niveles.load(sesion.document)['active']
    modulo('level_layers').set_state(sesion.ctx, nivel, propiedad, propiedad != 'on')
    bloques = {b.name for b in sesion.document.doc.blocks}
    profundidad = sesion.history.depth
    with pytest.raises(ValueError):
        insertar(sesion)
    assert sesion.history.depth == profundidad
    assert {b.name for b in sesion.document.doc.blocks} == bloques
    assert not any((sesion.datos(e) or {}).get('kind') == 'furniture'
                   for e in sesion.document.doc.modelspace())
