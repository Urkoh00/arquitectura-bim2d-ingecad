# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las altas y bajas de falsos techos coinciden con la exportación del editor.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_auditoria3_cierre_recintos import caso

plugin = integracion.plugin


def escenario(plugin, tmp_path, aparece=True):
    sesion, _ = caso(plugin, tmp_path, planta=True)
    espacio = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "space"
    )
    sesion.history.execute(
        modulo(plugin, "architectural_v10").EditArchitecturalCommand(
            espacio,
            {
                **sesion.meta(espacio),
                "ceiling": True,
                "height": 2.6,
                "height_mode": "auto",
                "ceiling_material": "Placa sintética",
            },
        )
    )
    x = 3 if aparece else 3.5
    sesion.history.execute(
        modulo(plugin, "slabs").create(
            [(0, 0), (x, 0), (x, 5), (0, 5)], top=2.5, thickness=0.2
        )
    )
    virtual = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "virtual_partition"
    )
    if not aparece:
        virtual.translate(1, 0, 0)
    antes = sesion.export(tmp_path)
    virtual.translate(1 if aparece else -1, 0, 0)
    esperado = sesion.export(tmp_path)
    return antes, esperado, sesion.meta(espacio)["id"]


@pytest.mark.parametrize("aparece", [True, False])
def test_altas_bajas_y_restitucion_exacta_del_techo(plugin, tmp_path, aparece):
    antes, esperado, espacio_id = escenario(plugin, tmp_path, aparece)
    fuente = deepcopy(antes)
    calcular = modulo(plugin, "recintos_virtuales").recalcular
    despues = calcular(antes, antes["roundtrip"], esperado["virtual_partitions"])
    assert antes == fuente
    assert despues["elements"] == esperado["elements"]
    assert (espacio_id + "-techo" in {e["id"] for e in despues["elements"]}) == aparece
    assert calcular(despues, antes["roundtrip"], antes["virtual_partitions"]) == antes
    superiores = [
        e for e in antes["elements"] if e.get("params", {}).get("base", 0) >= 3
    ]
    actual = {e["id"]: e for e in despues["elements"]}
    assert all(actual[e["id"]] == e for e in superiores)
    if aparece:
        recinto = actual[espacio_id]
        # Se integra cada zona hasta su techo real, desde las caras interiores.
        volumen = (3 - 0.15) * 4.7 * 2.3 + (4 - 3) * 4.7 * 2.6
        assert recinto["volume"] == pytest.approx(volumen, abs=1e-8)
        assert recinto["quantities"]["NetVolume"] == recinto["volume"]


def test_preserva_otro_recubrimiento_y_datos_ajenos(plugin, tmp_path):
    antes, esperado, espacio_id = escenario(plugin, tmp_path, False)
    techo = next(e for e in antes["elements"] if e["id"] == espacio_id + "-techo")
    ajeno = deepcopy(techo)
    ajeno["id"] += "-manual"
    ajeno["guid"] = modulo(plugin, "exchange").ifc_guid(ajeno["id"])
    antes["elements"].append(ajeno)
    despues = modulo(plugin, "recintos_virtuales").recalcular(
        antes, antes["roundtrip"], esperado["virtual_partitions"]
    )
    assert next(e for e in despues["elements"] if e["id"] == ajeno["id"]) == ajeno
    assert techo["id"] not in {e["id"] for e in despues["elements"]}
