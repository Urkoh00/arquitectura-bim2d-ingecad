# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prueba la función ausente sobre la base sin importar módulos nuevos.
from tests import test_r30_cubiertas_cad as techos
from tests.escenarios_r27 import modulo

plugin = techos.plugin


def test_ordenes_publicas_de_pluviales(plugin):
    assert {"PLUVIALCUBIERTA", "-PLUVIALCUBIERTA"} <= set(plugin.tools)


def test_cubierta_resuelta_deriva_identidades_de_pluviales(plugin):
    sesion, techo = techos.crear_caso(plugin, numero=1)
    cad = modulo(plugin, "cubiertas_cad")
    fuente = cad.leer(techo)
    fuente["drainage"] = {
        "schema": "arq.pluviales-cubierta/v1",
        "enabled": True,
        "preset": "C",
        "intensity": 100.0,
        "slope_pct": 0.5,
        "max_run": 16.0,
        "ground_offset": 0.0,
        "section": "semicircular",
        "material": "Metal",
        "wall": 0.002,
        "directions": [],
        "identities": [],
        "table_insert": None,
        "table_include_bim": False,
    }
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, fuente), kind="roof"
    )
    assert len(cad.leer(techo)["drainage"]["identities"]) == 12
    assert (
        modulo(plugin, "cubiertas").medir(cad.leer(techo))["pluviales"][
            "superficie_proyectada"
        ]
        == 48
    )
