# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la vinculación inicial no depende del nombre y rechaza niveles inexistentes.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_r16_levels_slabs import wall
from tests.test_wall_tools import Session

plugin = integracion.plugin


def test_adoptar_elemento_sin_nivel_usa_nivel_renombrado_sin_moverlo(plugin):
    sesion = Session(plugin)
    entidad = wall(sesion, base=1.25, level='Acceso')
    niveles = modulo(plugin, 'levels')
    antes = deepcopy(sesion.meta(entidad))
    datos = niveles.load(sesion.document)
    datos['levels'][0].update(name='Acceso', elevation=3.0)
    profundidad = sesion.history.depth
    niveles.apply(sesion.tool('MURO').ctx, datos)
    despues = deepcopy(sesion.meta(entidad))
    assert despues['level_id'] == datos['active']
    assert despues['level'] == 'Acceso'
    assert despues['base'] == antes['base']
    assert despues['level_offset'] == pytest.approx(-1.75)
    assert despues['id'] == antes['id']
    assert despues['a'] == antes['a']
    assert despues['b'] == antes['b']
    assert sesion.history.depth == profundidad + 1
    sesion.history.undo()
    assert sesion.meta(entidad) == antes
    sesion.history.redo()
    assert sesion.meta(entidad) == despues


def test_editar_id_inexistente_da_error_de_dominio_sin_cambios(plugin):
    sesion = Session(plugin)
    herramienta = sesion.tool('-NIVELES')
    profundidad = sesion.history.depth
    with pytest.raises(ValueError, match='inexistente'):
        herramienta._guardar_niveles({
            'accion': 'editar', 'nivel': 'no-existe', 'nombre': 'Acceso',
            'cota': 0.0, 'activar': False,
        })
    assert sesion.history.depth == profundidad
