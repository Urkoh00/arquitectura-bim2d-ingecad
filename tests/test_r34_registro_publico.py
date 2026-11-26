# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: controles funcionales que también pueden ejecutarse sobre la base sin R34.
from tests import test_r30_cubiertas_cad as techos
from tests.escenarios_r27 import modulo

plugin = techos.plugin


def test_ordenes_de_estructura_disponibles_en_el_registro_publico(plugin):
    nombres = set(plugin.tools)
    assert {"ESTRUCTURACUBIERTA", "-ESTRUCTURACUBIERTA"} <= nombres


def test_fuente_de_cubierta_deriva_identidades_y_despiece(plugin):
    sesion, techo = techos.crear_caso(plugin, numero=1)
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(techo)
    modelo["structure"] = {
        "schema": "arq.estructura-cubierta/v1",
        "enabled": True,
        "spacing_s": 1.0,
        "spacing_d": 1.5,
        "offset": 0.0,
        "pares": True,
        "correas": True,
        "limas": True,
        "brochales": True,
        "table_insert": None,
        "table_include_bim": False,
        "identities": [],
        "frames": [],
        "profiles": {
            papel: {
                "width": 0.08,
                "height": 0.18,
                "material": "madera",
                "density": 500.0,
            }
            for papel in ("cumbrera", "par", "correa", "lima", "brochal")
        },
    }
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
    )
    fuente = cad.leer(techo)
    assert len(fuente["structure"]["identities"]) == 41
    assert modulo(plugin, "cubiertas").medir(fuente)["estructura"]["piezas"] == 41
