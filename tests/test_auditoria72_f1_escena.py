# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el observador conserva grupos propios y aplica techos completos con historial real.
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_auditoria3_cierre_recintos import caso
from tests.test_auditoria72_f1_techos import escenario

plugin = integracion.plugin


@pytest.mark.parametrize(
    "modo",
    ["alta", "baja", "sin_ext", "namespace_vacio", "fallo", "reabrir", "reimportar"],
)
def test_escena_completa_y_reversible(plugin, tmp_path, modo):
    antes, esperado, espacio_id = escenario(plugin, tmp_path, modo != "baja")
    if modo in ("fallo", "sin_ext", "namespace_vacio"):
        _sesion, antes = caso(plugin, tmp_path, techo=True, planta=True)
        virtuales = json.loads(json.dumps(antes["virtual_partitions"]))
        virtuales[0]["points"] = [[4, 0], [4, 5]]
        esperado = modulo(plugin, "recintos_virtuales").recalcular(
            antes, antes["roundtrip"], virtuales
        )
        espacio_id = next(
            e["id"] for e in antes["elements"] if e["ifc_class"] == "IfcSpace"
        )
    fuente = tmp_path / "caso.json"
    fuente.write_text(
        json.dumps({"antes": antes, "esperado": esperado, "espacio_id": espacio_id})
    )
    entorno = dict(
        os.environ,
        XDG_CONFIG_HOME=str(tmp_path / "config"),
        XDG_CACHE_HOME=str(tmp_path / "cache"),
        XDG_DATA_HOME=str(tmp_path / "datos"),
        INGETRAZO_AI_REGISTRY=str(tmp_path / "registro.json"),
    )
    proceso = subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "-I",
            str(Path(__file__).with_name("escenario_auditoria72_f1.py")),
            str(fuente),
            modo,
            str(tmp_path),
        ],
        env=entorno,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=180,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
