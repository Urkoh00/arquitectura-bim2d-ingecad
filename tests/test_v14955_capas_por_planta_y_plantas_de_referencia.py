# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: pruebas de las capas por familia y planta en IngeTrazo y de las plantas 2D de referencia (v1.49.55).
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from arquitectura_ingecad import levels as L
from arquitectura_ingecad import plantas_referencia as PR
from arquitectura_ingecad.exchange import build
from tests.escenario_auditoria4 import Sesion



def _dos_plantas(s):
    datos = L.load(s.d.doc)
    primera = {"id": uuid.uuid4().hex, "name": "Planta primera", "elevation": 3.0}
    datos["levels"].append(primera)
    L.apply(s.ctx, datos)
    for a, b in (((0, 0), (6, 0)), ((6, 0), (6, 4))):
        s.muro(a, b)
    datos = L.load(s.d.doc)
    datos["active"] = next(n["id"] for n in datos["levels"] if n["name"] == "Planta primera")
    L.apply(s.ctx, datos)
    s.muro((0, 0), (6, 0))
    return L.load(s.d.doc)


def test_plantas_por_nivel_con_las_caras_de_los_muros_y_sin_sus_ejes():
    with Sesion() as s:
        catalogo = _dos_plantas(s)
        s.d.doc.modelspace().add_circle((3, 2), 0.5, dxfattribs={"layer": "0"})   # sin nivel: no va
        plantas, avisos = PR.por_nivel(s.d.doc, catalogo)
        assert not avisos
        por_nombre = {p["level"]: p for p in plantas}
        assert set(por_nombre) == {"Planta baja", "Planta primera"}
        assert por_nombre["Planta primera"]["elevation"] == pytest.approx(3.0)
        # Las caras de cada muro, no su eje: ningún segmento va por el eje y = 0.
        for planta in plantas:
            assert planta["segments"]
            assert not any(s[1] == 0 and s[3] == 0 and s[0] == 0 and s[2] == 6 for s in planta["segments"])
        assert len(por_nombre["Planta baja"]["segments"]) > len(por_nombre["Planta primera"]["segments"])
        contrato = build(s.d.doc)
        assert [p["level"] for p in contrato["plan_references"]] == ["Planta baja", "Planta primera"]


def _en_ingetrazo(tmp_path, contrato, programa):
    """Ejecuta ``programa`` con el IngeTrazo real (su ``core`` no convive con el de IngeCAD)."""
    ruta = tmp_path / "modelo.arqbim"
    ruta.write_text(json.dumps(contrato))
    cabecera = (
        "import sys, json\nfrom pathlib import Path\n"
        "sys.path[:0] = [sys.argv[1], str(Path(sys.argv[2]) / 'arquitectura_ingetrazo')]\n"
        "import arquitectura_bim as X\nimport _arqbim_sync as sync\n"
        "from core.scene import Scene\nfrom core.history import History\n"
        "datos = json.loads(Path(sys.argv[3]).read_text())\n")
    proceso = subprocess.run([sys.executable, "-X", "utf8", "-I", "-c", cabecera + programa, os.environ["INGETRAZO_SRC"],
                              str(Path(__file__).parents[1]), str(ruta)],
                             check=False, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    return proceso.stdout


def test_escena_capas_por_familia_y_planta_y_plantas_de_referencia(tmp_path):
    with Sesion() as s:
        _dos_plantas(s)
        contrato = json.loads(json.dumps(s.contrato()))
    _en_ingetrazo(tmp_path, contrato, """
escena = X.build_scene(datos)
capas = {c.name: c for c in escena.layers}
assert {"ARQ-MUROS · Planta baja", "ARQ-MUROS · Planta primera"} <= set(capas), list(capas)
assert capas["ARQ-MUROS · Planta primera"].folder == "ARQ-MUROS"
assert "ARQ-MUROS" not in capas
assert escena.layer_folders[0] == "ARQ-MUROS" and "ARQ-PLANTAS" in escena.layer_folders
muros = [g for g in escena.groups if g.ifc]
assert {g.layer for g in muros} == {"ARQ-MUROS · Planta baja", "ARQ-MUROS · Planta primera"}
plantas = [g for g in escena.groups if g.ext["arquitectura_ingecad"].get("kind") == "plan_reference"]
assert sorted(g.layer for g in plantas) == ["ARQ-PLANTAS · Planta baja", "ARQ-PLANTAS · Planta primera"]
assert all(g.ifc is None and not g.mesh.faces and g.mesh.edges for g in plantas)
alta = next(g for g in plantas if g.layer.endswith("primera"))
assert all(abs(v.position.z() - 3.001) < 1e-6 for v in alta.mesh.vertices)
assert len(X.check_scene(escena, datos)) == 3
# Reimportar: una sola vez cada planta, con Deshacer, y sin cambios no hace nada.
escena = Scene(); h = History(escena)
assert h.execute(sync.prepare(escena, X.build_scene(datos), datos, "modelo", X.definition(datos)))
raiz, = escena.groups
assert sum(g.ext["arquitectura_ingecad"].get("kind") == "plan_reference" for g in raiz.children) == 2
X.check_scene(escena, datos)
assert sync.prepare(escena, X.build_scene(datos), datos, "modelo", X.definition(datos)) is None
print("ok")
""")


def test_contrato_con_planta_de_referencia_mal_formada(tmp_path):
    with Sesion() as s:
        _dos_plantas(s)
        contrato = json.loads(json.dumps(s.contrato()))
    contrato["plan_references"][0]["segments"].append([0, 0, 1])
    _en_ingetrazo(tmp_path, contrato, """
try:
    X.validate_contract(datos)
except ValueError as error:
    assert "Planta de referencia" in str(error), error
else:
    raise AssertionError("debía rechazarse")
""")
