# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ejecuta la cadena oficial en el modelador objetivo con plantas, muros, losa y barras inclinadas.
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

from arquitectura_ingecad.version_ingetrazo import VERSION_ENSAYADA
from tests import test_r34_estructura_cad as estructuras
from tests.escenarios_r27 import modulo

plugin = estructuras.plugin


def test_cadena_real_modelador_objetivo_y_rechazo_de_capas(plugin, tmp_path):
    sesion, _cubierta = estructuras.crear_estructura(plugin)
    niveles = modulo(plugin, "levels")
    catalogo = niveles.load(sesion.document)
    superior = {"id": uuid.uuid4().hex, "name": "Planta superior de ensayo", "elevation": 6.0}
    catalogo["levels"].append(superior)
    niveles.apply(sesion.tool("MURO").ctx, catalogo)
    api = modulo(plugin, "architectural_v10")
    for base, identificador, nombre, y in [
        (0, catalogo["active"], catalogo["levels"][0]["name"], 0),
        (6, superior["id"], superior["name"], 2),
    ]:
        orden = api.create_wall(
            (20, y),
            (24, y),
            thickness=0.3,
            height=2.7,
            base=base,
            reference="eje",
            material="Muro sintético",
            layers=[[0.1, "Hoja"], [0.2, "Aislante"]],
            level_id=identificador,
            level=nombre,
        )
        sesion.history.execute(orden)
    forjados = modulo(plugin, "slabs")
    sesion.history.execute(
        forjados.create(
            [(20, 0), (24, 0), (24, 2), (20, 2)],
            thickness=0.2,
            top=0,
            level_id=catalogo["active"],
            level=catalogo["levels"][0]["name"],
        )
    )
    ruta = tmp_path / "cadena_r48.arqbim"
    modulo(plugin, "exchange").write(sesion.document.doc, ruta)
    script = Path(__file__).parents[1] / "scripts" / "verificar_cadena_r48.py"
    comando = [
        sys.executable, "-X", "utf8", "-I", str(script), str(ruta),
        "--version-ingetrazo", VERSION_ENSAYADA,
    ]
    proceso = subprocess.run(
        comando,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=180,
        check=False,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
    )
    assert proceso.returncode == 0, proceso.stdout[-3000:] + proceso.stderr[-5000:]
    resumen = json.loads(proceso.stdout.strip().splitlines()[-1])
    assert len(resumen["plantas"]) == 2
    assert resumen["cantidades_ifc_takeoff"] > 100
    assert resumen["cantidades_plugin"] > 50
    assert resumen["errores_express"] == 0 and resumen["capas_forma_valida"]
    # Una versión objetivo distinta sigue rechazándose antes de procesar el modelo.
    incompatible = subprocess.run(
        [*comando[:-1], "0.0.0"], capture_output=True, text=True, encoding="utf-8", timeout=30,
        check=False, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
    )
    assert incompatible.returncode != 0
    assert "Este ensayo requiere IngeTrazo 0.0.0" in incompatible.stderr
