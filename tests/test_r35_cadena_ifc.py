# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prueba el paso real de las pluviales por IGZ y el escritor IFC oficial.
import json
import os
import subprocess
import sys
from pathlib import Path

from tests import test_r35_cad as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin


def test_cadena_oficial_de_red_con_sólidos_y_materiales(plugin, tmp_path):
    sesion, _techo = casos.crear(plugin)
    ruta = tmp_path / "pluviales_sinteticos.arqbim"
    modulo(plugin, "exchange").write(sesion.document.doc, str(ruta))
    script = Path(__file__).parents[1] / "scripts/verificar_pluviales_r35.py"
    resultado = subprocess.run(
        [sys.executable, "-X", "utf8", str(script), str(ruta)],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=180,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
    )
    assert resultado.returncode == 0, (
        resultado.stdout[-1000:] + resultado.stderr[-3000:]
    )
    resumen = json.loads(resultado.stdout.strip().splitlines()[-1])
    assert resumen["elementos_pluviales"] == 12 and resumen["errores_express"] == 0
