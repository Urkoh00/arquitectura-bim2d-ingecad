# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: envía contratos actuales a los escenarios de IngeTrazo, sin mezclar núcleos de anfitriones.
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo

SPEC = cargar_perfil()
RAIZ = Path(__file__).resolve().parents[1]


def contrato(modo="adosado"):
    sesion = Sesion(SPEC)
    pared = sesion.muro((0, 0), (6, 0), height=3)
    cambio = modulo("architectural_v10").create_opening(
        pared,
        1,
        1.2,
        0,
        2.1,
        kind="door",
        cabinet=True,
        cabinet_mode=modo,
        niche_depth=0.2,
        leaves=2,
        operation="SLIDING",
    )
    modulo("transactions").apply_architectural_change(
        sesion.ctx, cambio, kind="opening"
    )
    return modulo("exchange").build(sesion.document.doc)


def ejecutar(tmp_path, modo, modelos):
    ruta = tmp_path / "modelos.json"
    ruta.write_text(
        json.dumps({"modelos": modelos, "nuevo": contrato()}), encoding="utf-8"
    )
    resultado = subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "-I",
            str(RAIZ / "tests/escenario_auditoria72_f4_modelador.py"),
            str(ruta),
            modo,
            str(tmp_path),
        ],
        env={
            **os.environ,
            "QT_QPA_PLATFORM": "offscreen",
            "XDG_DATA_HOME": str(tmp_path / "datos"),
            "XDG_CONFIG_HOME": str(tmp_path / "config"),
            "XDG_CACHE_HOME": str(tmp_path / "cache"),
            "INGETRAZO_CATEGORIES_DB": str(tmp_path / "categorias.sqlite"),
            "INGETRAZO_AI_REGISTRY": str(tmp_path / "registro_ai.json"),
        },
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    for directorio in ("datos", "config", "cache"):
        if (tmp_path / directorio).exists():
            shutil.rmtree(tmp_path / directorio)
    assert resultado.returncode == 0, (
        resultado.stdout[-3000:] + resultado.stderr[-5000:]
    )
