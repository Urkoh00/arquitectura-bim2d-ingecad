# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Deshacer conserva también la ausencia del atributo DXF de visibilidad.
import pytest
from ezdxf.lldxf.tagwriter import TagCollector

from tests.test_r12_conversion import module
from tests.test_wall_tools import Session

pytest_plugins = ['tests.test_ingecad_integration']


@pytest.mark.parametrize('visibilidad', [None, 0, 1])
def test_editar_deshacer_restituye_las_etiquetas_de_visibilidad(plugin, visibilidad):
    sesion = Session(plugin)
    arquitectura = module(sesion, 'architectural_v10')
    muro = arquitectura.create_wall((0, 0), (6, 0), .2, 3, 0, 'eje')
    sesion.history.execute(muro)
    vano = arquitectura.create_opening(muro.entity, 2, .9, 0, 2.1, kind='puerta')
    sesion.history.execute(vano)
    if visibilidad is None:
        vano.entity.dxf.discard('invisible')
    else:
        vano.entity.dxf.invisible = visibilidad
    antes = TagCollector.dxftags(vano.entity)
    sesion.history.execute(arquitectura.edit_opening(vano.entity, offset=3))
    sesion.history.undo()
    assert TagCollector.dxftags(vano.entity) == antes
    sesion.history.redo()
    assert sesion.meta(vano.entity)['offset'] == 3
