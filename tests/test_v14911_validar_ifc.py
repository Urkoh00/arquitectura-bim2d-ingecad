# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: validación independiente del IFC de un modelo con todos los elementos (scripts/validar_ifc.py, 1.49.11).
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_v14910_escaleras import _insertar
from tests.test_wall_tools import Session, draw

RAIZ = Path(__file__).resolve().parents[1]
pytest.importorskip("ifcopenshell")
pytestmark = pytest.mark.skipif(not os.environ.get("INGETRAZO_SRC"),
                                reason="requiere INGETRAZO_SRC con las fuentes de IngeTrazo")


def modelo(plugin):
    """Casa de una planta: muros, puerta, ventana, pilar, recinto, forjado, escalera y mueble."""
    s = Session(plugin)
    draw(s.tool("MURO"), (0, 0), (8, 0), (8, 6), (0, 6), (0, 0))
    V10 = modulo(plugin, "architectural_v10")
    muros = list(s.walls().values())
    s.history.execute(V10.create_opening(muros[0], 1.0, width=0.9, height=2.1, kind="puerta"))
    s.history.execute(V10.create_opening(muros[1], 2.0, width=1.2, height=1.2, sill=1.0, kind="ventana"))
    s.history.execute(modulo(plugin, "columns").column_command(
        (6.0, 4.0), {"shape": "rect", "width": 0.3, "depth": 0.3, "base": 0.0, "height": 2.7}))
    s.tool("RECINTO").on_point((2.0, 4.0))
    forjado = s.tool("FORJADO")
    draw(forjado, (-0.5, -0.5), (8.5, -0.5), (8.5, 6.5), (-0.5, 6.5))
    forjado.on_enter()                      # contorno e Intro de confirmación
    _insertar(s, arranque=(1.0, 1.2), subida=(5.0, 1.2))
    mueble = modulo(plugin, "muebles_catalogo").definicion("cama_individual")
    modulo(plugin, "muebles").insertar(s.tool("RECINTO").ctx, (5.0, 4.0), mueble)
    return s


def _validar(ruta, *extra):
    return subprocess.run([sys.executable, "-X", "utf8", str(RAIZ / "scripts/validar_ifc.py"), str(ruta), *extra],
                          env=os.environ.copy(), text=True, encoding="utf-8", capture_output=True, timeout=240, check=False)


def test_modelo_completo_pasa_la_validacion_independiente(plugin, tmp_path):
    s = modelo(plugin)
    ruta = tmp_path / "casa.arqbim"
    modulo(plugin, "exchange").write(s.document.doc, str(ruta))
    contrato = json.loads(ruta.read_text(encoding="utf-8"))
    clases = {e["ifc_class"] for e in contrato["elements"]}
    assert {"IfcWall", "IfcDoor", "IfcWindow", "IfcColumn", "IfcSpace", "IfcSlab", "IfcStair",
            "IfcFurniture"} <= clases, clases
    proceso = _validar(ruta)
    assert proceso.returncode == 0, proceso.stdout[-3000:] + proceso.stderr[-3000:]
    informe = json.loads(proceso.stdout)
    assert informe["errores"] == []
    assert informe["contrato"] == len(contrato["elements"]) and informe["recintos"] == 1
    assert informe["por_clase"]["IfcStair"] == 1
    # El mismo IFC, validado aparte con su contrato, da el mismo resultado.
    segundo = _validar(tmp_path / "casa.ifc", "--contrato", str(ruta))
    assert segundo.returncode == 0 and json.loads(segundo.stdout)["errores"] == []


def test_detecta_un_ifc_que_no_corresponde_al_contrato(plugin, tmp_path):
    s = modelo(plugin)
    ruta = tmp_path / "casa.arqbim"
    modulo(plugin, "exchange").write(s.document.doc, str(ruta))
    assert _validar(ruta).returncode == 0
    contrato = json.loads(ruta.read_text(encoding="utf-8"))
    escalera = next(e for e in contrato["elements"] if e["ifc_class"] == "IfcStair")
    escalera["volume"] *= 1.5
    contrato["elements"].append({**escalera, "guid": "0" * 22, "ifc_class": "IfcRailing"})
    falso = tmp_path / "otro.arqbim"
    falso.write_text(json.dumps(contrato), encoding="utf-8")
    proceso = _validar(tmp_path / "casa.ifc", "--contrato", str(falso))
    assert proceso.returncode == 1
    errores = json.loads(proceso.stdout)["errores"]
    assert any("IfcStair" in e and "volumen" in e for e in errores), errores
    assert any("falta en el IFC" in e for e in errores), errores


@pytest.mark.parametrize("caso", ["estructura", "pluviales"])
def test_cubiertas_estructura_y_pluviales_pasan_la_validacion(plugin, tmp_path, caso):
    if caso == "estructura":
        from tests import test_r34_estructura_cad as casos

        sesion, _techo = casos.crear_estructura(plugin)
    else:
        from tests import test_r35_cad as casos

        sesion, _techo = casos.crear(plugin)
    ruta = tmp_path / f"{caso}.arqbim"
    modulo(plugin, "exchange").write(sesion.document.doc, str(ruta))
    proceso = _validar(ruta)
    assert proceso.returncode == 0, proceso.stdout[-3000:] + proceso.stderr[-3000:]
