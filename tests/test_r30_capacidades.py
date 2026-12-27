# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrato de registro, licencia y aislamiento del núcleo reutilizado de cubierta.
import ast
import subprocess
import sys
from pathlib import Path

import pytest

from tests import test_ingecad_integration as anfitrion

plugin = anfitrion.plugin
RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("orden", ["CUBIERTAARQ", "-CUBIERTAARQ"])
def test_el_plugin_registra_la_orden_de_cubierta_y_su_variante(plugin, orden):
    assert orden in plugin.tools


def test_esqueleto_conserva_creditos_y_no_anade_dependencias_externas():
    fuente = (RAIZ / "arquitectura_ingecad/geom/esqueleto_cubierta.py").read_text()
    assert "# Copyright (C) 2026 Pesi (pesi3d.de)" in fuente
    assert "# SPDX-License-Identifier: GPL-3.0-or-later" in fuente
    arbol = ast.parse(fuente)
    importaciones = [n for n in ast.walk(arbol) if isinstance(n, (ast.Import, ast.ImportFrom))]
    externas = [n for n in importaciones if isinstance(n, ast.Import)]
    locales = [n for n in importaciones if isinstance(n, ast.ImportFrom)]
    assert len(externas) == 1
    assert [a.name for a in externas[0].names] == ["math"]
    assert len(locales) == 1
    assert locales[0].level == 1 and locales[0].module == "tolerancias"
    assert [a.name for a in locales[0].names] == ["PRECISION_ESQUELETO"]


def test_los_modulos_nuevos_no_redondean_identidades_ni_reparan_con_buffer():
    rutas = list((RAIZ / "arquitectura_ingecad").glob("cubiertas*.py"))
    rutas += list((RAIZ / "arquitectura_ingecad/geom").glob("*cubierta.py"))
    rutas.append(RAIZ / "arquitectura_ingecad/geom/solido_afin.py")
    for ruta in rutas:
        arbol = ast.parse(ruta.read_text())
        for nodo in ast.walk(arbol):
            if not isinstance(nodo, ast.Call):
                continue
            assert not (isinstance(nodo.func, ast.Name) and nodo.func.id == "round"), ruta.name
            assert not (isinstance(nodo.func, ast.Attribute) and nodo.func.attr == "buffer"), (
                ruta.name
            )


def test_codigo_compartido_carga_sin_anfitriones():
    codigo = f"""
import sys
sys.path.insert(0, {str(RAIZ / "arquitectura_ingetrazo")!r})
from arq_shared import cubiertas
m = cubiertas.crear_fuente([(0,0),(8,0),(8,6),(0,6)], nivel_id='nivel-sintetico')
m = cubiertas.resolver(m)
assert abs(cubiertas.medir(m)['volumen_bajo_cota_cero_local'] - 27) < 1e-7
assert 'core' not in sys.modules and 'tools' not in sys.modules
"""
    resultado = subprocess.run(
        [sys.executable, "-X", "utf8", "-I", "-c", codigo], capture_output=True, text=True, encoding="utf-8", check=False
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
