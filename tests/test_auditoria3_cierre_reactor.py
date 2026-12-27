# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la edición nativa actualiza recintos sin tocar el anfitrión ni añadir Deshacer.
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests import test_ingecad_integration as integracion
from tests.test_auditoria3_cierre_recintos import caso

plugin = integracion.plugin


@pytest.mark.parametrize(
    "modo", ["mover", "offset", "persistencia", "reimportacion", "invalida", "planta"]
)
def test_edicion_nativa_y_estado_coherente(plugin, tmp_path, modo):
    _, contrato = caso(plugin, tmp_path, planta=modo == "planta")
    ruta = tmp_path / "fuente.arqbim"
    ruta.write_text(json.dumps(contrato))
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
            str(Path(__file__).with_name("escenario_cierre_reactor.py")),
            str(ruta),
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
