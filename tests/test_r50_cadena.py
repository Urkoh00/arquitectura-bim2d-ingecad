# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el metrado de Arquitectura usa el escritor vigente, sus GlobalIds, instancias y selección.
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo
from tests.test_r29_e_pilar_geometria import insertar


@pytest.mark.parametrize(
    "modo",
    (
        "cantidades",
        "copias",
        "ausente",
        "pendiente",
        "escala",
        "ajeno",
        "ficha",
        "usd",
        "usd_fallo",
        "usd_oculto",
    ),
)
def test_comparacion_con_ingetrazo_publicado(plugin, tmp_path, modo):  # noqa: F811
    sesion = Session(plugin)
    crear = modulo(plugin, "architectural_v10")
    pared = crear.create_wall(
        (0, 0), (4, 0), 0.3, 3, layers=[[0.15, "Hoja"], [0.15, "Aislante"]]
    )
    sesion.history.execute(pared)
    insertar(
        sesion, plugin, centro=(6, 0), insulation_mode="con", insulation_thickness=0.05
    )
    ruta = tmp_path / "modelo.arqbim"
    modulo(plugin, "exchange").write(sesion.document.doc, ruta)
    script = Path(__file__).with_name("escenarios_r50.py")
    proceso = subprocess.run(
        [sys.executable, "-X", "utf8", "-I", str(script), str(ruta), modo],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    assert json.loads(proceso.stdout.strip().splitlines()[-1])
