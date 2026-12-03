# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sustituir carpintería rechaza armarios antes de construir un registro híbrido.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests import test_r41_armarios as armarios
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def caso(plugin):
    sesion = Session(plugin)
    armarios.muro(sesion)
    armarios.insertar(sesion, cabinet_mode="adosado", offset=0.4, width=1.2)
    entidad = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("cabinet")
    )
    return sesion, entidad


@pytest.mark.parametrize("orden", ["CARPINTERIA", "PUERTAARQ", "VENTANAARQ"])
def test_designar_armario_informa_su_orden_sin_sustituirlo(plugin, orden):
    sesion, armario = caso(plugin)
    antes = deepcopy(sesion.meta(armario))
    huella = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)
    herramienta = sesion.tool(orden)
    sesion.services.pick_entity = lambda _punto: armario
    profundidad = sesion.history.depth
    herramienta.on_point((1.2, 0.05))
    assert sesion.meta(armario) == antes
    assert sesion.history.depth == profundidad
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == huella
    assert herramienta.first is None
    assert any(
        "ARMARIOBIM" in str(texto) and "PROPIEDADESARQ" in str(texto)
        for texto in sesion.out
    )


def test_api_de_sustitucion_no_hereda_banderas_de_armario(plugin):
    sesion, armario = caso(plugin)
    antes = deepcopy(sesion.meta(armario))
    with pytest.raises(ValueError, match="ARMARIOBIM"):
        modulo(plugin, "architectural_v10").edit_opening(armario, type="window")
    assert sesion.meta(armario) == antes
