# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la variante de texto retira restricciones y orden de capas que ya no están activos.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_auditoria3_p1_partir import muro_de_prueba
from tests.test_wall_tools import Session

plugin = integracion.plugin


def responder(herramienta, cambios):
    for _ in range(60):
        if herramienta._campos_texto is None:
            return
        campo = herramienta._campos_texto[herramienta._indice_texto]
        if campo.clave in cambios:
            texto = campo.mostrar(cambios[campo.clave], herramienta._valores_texto)
            herramienta.on_option(texto)
        else:
            herramienta.on_enter()
    pytest.fail("El cuestionario no termina: " + str(herramienta._valores_texto))


@pytest.mark.parametrize("modo", ["nivel", "cubierta"])
def test_altura_fija_no_arrastra_referencias_del_modo_previo(plugin, modo):
    sesion, original = muro_de_prueba(plugin, modo)
    datos = sesion.meta(original)
    herramienta = sesion.tool("-MURO")
    responder(
        herramienta,
        {k: datos[k] for k in modulo(plugin, "wall_constraints").KEYS if k in datos},
    )
    assert herramienta.bim["height_constraint"] == datos["height_constraint"]
    herramienta._configurar_texto()
    responder(herramienta, {"height_constraint": "fixed", "height": 2.6})
    obsoletas = (
        "top_level_id",
        "top_offset",
        "base_offset",
        "roof_id",
        "top_reference",
        "top_slab_id",
    )
    assert not set(obsoletas).intersection(herramienta.bim)
    herramienta.on_point((0, 7))
    herramienta.on_point((6, 7))
    nuevo = next(e for e in sesion.walls().values() if sesion.meta(e)["a"] == [0, 7])
    registro = sesion.meta(nuevo)
    assert registro["height_constraint"] == "fixed" and registro["height"] == 2.6
    assert not set(obsoletas).intersection(registro)


def test_cambiar_tipo_elimina_orden_de_capas_sin_alterar_catalogo(plugin):
    sesion = Session(plugin)
    parametros = modulo(plugin, "parameters_arq")
    valores = parametros.load_defaults(sesion.document)
    valores["wall_types"] = [
        {
            "name": "Con orden",
            "layers": [[0.3, "Hoja"]],
            "orden_capas": "exterior-interior",
        },
        {"name": "Sin orden", "layers": [[0.3, "Hoja"]]},
    ]
    sesion.history.execute(parametros.SetArchitecturalDefaults(valores))
    catalogo = deepcopy(parametros.load_defaults(sesion.document)["wall_types"])
    herramienta = sesion.tool("-MURO")
    responder(herramienta, {"_tipo_elegido": "Con orden"})
    assert herramienta.bim["orden_capas"] == "exterior-interior"
    herramienta._configurar_texto()
    responder(herramienta, {"_tipo_elegido": "Sin orden"})
    assert "orden_capas" not in herramienta.bim
    assert herramienta.bim["type_name"] == "Sin orden"
    assert herramienta.bim["level"]
    assert parametros.load_defaults(sesion.document)["wall_types"] == catalogo
