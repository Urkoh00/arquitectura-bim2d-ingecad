# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: declara variantes y magnitudes sin borrar extensiones ni compartir listas.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo

plugin = integracion.plugin


@pytest.mark.parametrize(
    "tipo",
    ("wall", "column", "opening", "space", "slab", "roof", "arq_view", "furniture"),
)
def test_esquema_declara_campos_obligatorios_y_opcionales(plugin, tipo):
    esquemas = modulo(plugin, "esquemas_modelo")
    esquema = esquemas.ESQUEMAS[tipo]
    assert {"id", "kind"} <= esquema.obligatorios
    assert not esquema.obligatorios & esquema.opcionales
    assert esquemas.faltantes({"kind": tipo}) == sorted(esquema.obligatorios - {"kind"})
    with pytest.raises(ValueError, match="desconocido"):
        esquemas.faltantes({"kind": "inventado"})


@pytest.mark.parametrize(
    "modo,retiradas",
    (
        (
            "fixed",
            (
                "top_level_id",
                "top_offset",
                "base_offset",
                "roof_id",
                "top_reference",
                "top_slab_id",
            ),
        ),
        ("level", ("roof_id", "top_slab_id")),
        ("roof", ("top_level_id", "top_offset", "top_reference", "top_slab_id")),
    ),
)
@pytest.mark.parametrize("tipo", ("wall", "column"))
def test_limpieza_de_restriccion_no_mutable_y_sin_perder_nivel(
    plugin, modo, retiradas, tipo
):
    esquemas = modulo(plugin, "esquemas_modelo")
    datos = {
        "kind": tipo,
        "id": "estable",
        "height_constraint": modo,
        "level_id": "planta",
        "top_level_id": "alta",
        "top_offset": 0.1,
        "base_offset": 0.2,
        "roof_id": "cubierta",
        "top_reference": "level",
        "top_slab_id": "forjado",
        "extension": {"datos": [1]},
    }
    antes = deepcopy(datos)
    limpio = esquemas.limpiar(datos)
    assert datos == antes
    assert not set(retiradas) & limpio.keys()
    assert limpio["level_id"] == "planta" and limpio["id"] == "estable"
    limpio["extension"]["datos"].append(2)
    assert datos == antes


def test_limpieza_de_variantes_y_clonado_desde_el_mismo_esquema(plugin):
    esquemas = modulo(plugin, "esquemas_modelo")
    datos = {
        "kind": "wall",
        "id": "original",
        "a": [0, 0],
        "b": [4, 0],
        "wall_category": "particion",
        "layers": [[0.2, "material"]],
        "defense_type": "barandilla",
        "void_ratio": 0.5,
        "name": "Partición",
        "height_constraint": "fixed",
        "top_level_id": "obsoleto",
    }
    limpio = esquemas.limpiar(datos)
    assert not {"defense_type", "void_ratio", "top_level_id"} & limpio.keys()
    props = esquemas.propiedades_clonado_muro(datos)
    assert (
        not {"id", "a", "b", "top_level_id", "defense_type", "void_ratio"}
        & props.keys()
    )
    props["layers"][0][0] = 9
    assert datos["layers"][0][0] == 0.2
    armario = {
        "kind": "opening",
        "cabinet": False,
        "cabinet_mode": "tabique",
        "maletero": True,
        "altura_division": 2.1,
        "altura_puertas": 2.1,
        "width": 0.8,
        "handles": 2,
    }
    assert (
        not {"cabinet_mode", "maletero", "altura_division", "altura_puertas"}
        & esquemas.limpiar(armario).keys()
    )
    assert esquemas.limpiar({**armario, "cabinet": True})["maletero"]


def test_magnitudes_y_escalado_proceden_del_esquema(plugin):
    esquemas = modulo(plugin, "esquemas_modelo")
    unidades = modulo(plugin, "unidades_exportacion")
    magnitudes = modulo(plugin, "magnitudes_modelo")
    assert unidades.LONGITUDES is esquemas.LONGITUDES
    assert magnitudes.LONGITUDES is esquemas.LONGITUDES
    datos = {
        "kind": "opening",
        "width": 800,
        "height": 2100,
        "facet_sagitta": 0.001,
        "handles": 2,
    }
    assert unidades.escalar_datos(datos) == {**datos, "width": 0.8, "height": 2.1}
