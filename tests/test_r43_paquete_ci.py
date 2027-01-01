# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la entrega instalable conserva sus copias generadas y la configuración de pruebas.
import io
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def paquete():
    proceso = subprocess.run(
        [sys.executable, "-X", "utf8", str(RAIZ / "scripts/empaquetar.py")], cwd=RAIZ,
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    return Path(proceso.stdout.strip().splitlines()[-1])


def test_paquete_incluye_configuracion_de_cobertura(paquete):
    with zipfile.ZipFile(paquete) as archivo:
        assert ".coveragerc" in archivo.namelist()


def test_paquete_carga_aislado_con_ambos_anfitriones(paquete):
    proceso = subprocess.run(
        [sys.executable, "-X", "utf8", str(RAIZ / "scripts/comprobar_paquete.py"), str(paquete),
         "--ingecad", os.environ["INGECAD_SRC"],
         "--ingetrazo", os.environ["INGETRAZO_SRC"]],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", timeout=120, check=False,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr


def test_ci_fija_objetivos_y_exige_cadena_y_paquete():
    ruta = RAIZ / ".github/workflows/pruebas.yml"
    texto = ruta.read_text(encoding="utf-8")
    from arquitectura_ingecad.version_ingetrazo import VERSION_ENSAYADA

    assert "ref: 383536be9f1b76920c63a2e69fb69c52da5f1dd9" in texto and f"ref: v{VERSION_ENSAYADA}" in texto
    assert "PYTHONUTF8: '1'" in texto
    assert "v0.7" not in texto and "matrix.ingecad" not in texto
    for literal in ("INGECAD_SRC:", "INGETRAZO_SRC:", "import ifcopenshell",
                    "test_r34_estructura_ifc.py", "test_r35_cadena_ifc.py", "test_v14911_validar_ifc.py",
                    "test_ifc_lleva_el_status_de_cada_fase",
                    "scripts/empaquetar.py", "scripts/comprobar_paquete.py"):
        assert literal in texto


@pytest.mark.parametrize("defecto", ["falta_manifiesto", "copia_alterada"])
def test_rechaza_un_instalable_incompleto_o_desactualizado(paquete, defecto):
    from scripts.comprobar_paquete import comprobar_contenido

    contenido = io.BytesIO()
    with zipfile.ZipFile(paquete) as fuente, zipfile.ZipFile(contenido, "w") as destino:
        for nombre in fuente.namelist():
            if defecto == "falta_manifiesto" and nombre.endswith("MANIFEST.json"):
                continue
            datos = fuente.read(nombre)
            if defecto == "copia_alterada" and nombre == "arquitectura_ingetrazo/arq_shared/openings.py":
                datos += b"\n# copia obsoleta\n"
            destino.writestr(nombre, datos)
    contenido.seek(0)
    with zipfile.ZipFile(contenido) as archivo, pytest.raises(ValueError):
        comprobar_contenido(archivo)


def test_version_ensayada_es_la_del_ingetrazo_de_las_pruebas():
    # La versión que el plugin declara ensayada es la del IngeTrazo con que pasa la batería.
    import ast
    import os
    from arquitectura_ingecad.version_ingetrazo import VERSION_ENSAYADA

    fuente = Path(os.environ["INGETRAZO_SRC"]) / "core" / "version.py"
    arbol = ast.parse(fuente.read_text(encoding="utf-8"))
    version = next(n.value.value for n in arbol.body if isinstance(n, ast.Assign)
                   and getattr(n.targets[0], "id", "") == "__version__")
    assert VERSION_ENSAYADA == version


def test_escenarios_toman_la_version_ensayada_sin_literales():
    for nombre in ("escenarios_r50.py", "test_r48_cadena_real.py"):
        texto = (RAIZ / "tests" / nombre).read_text(encoding="utf-8")
        assert "VERSION_ENSAYADA" in texto and '"0.6.' not in texto, nombre
