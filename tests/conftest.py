# SPDX-License-Identifier: GPL-3.0-or-later
"""Rutas de las pruebas.

- La raíz de este repositorio (paquetes ``arquitectura_ingecad``, ``arquitectura_ingetrazo``, ``tests``).
- Las fuentes de IngeCAD: variable de entorno ``INGECAD_SRC`` o, si no existe,
  una carpeta ``ingecad`` junto a este repositorio (``../ingecad``).
"""
import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# La batería prueba todas las funciones: perfil Modelo Térmico, que lo incluye
# todo. Las pruebas de los perfiles fijan el suyo (tests/test_perfiles.py).
os.environ.setdefault("ARQ_PERFIL", "termico")
# La elección de .arqbim o IFC se recuerda en la carpeta del usuario: aquí, en una que no existe.
os.environ.setdefault("ARQ_CONFIG_EXPORTACION", str(Path(tempfile.mkdtemp(prefix="arq_exportacion_")) / "exportacion.json"))
# En Windows, IngeCAD, el plugin e IngeTrazo guardan sus preferencias en APPDATA (en Linux las
# pruebas las apartan con XDG_*). Una carpeta por proceso: ni se tocan las preferencias de quien
# prueba ni se las pisan los trabajadores que corren a la vez. Los procesos hijos la heredan.
if sys.platform == "win32":
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="arq_appdata_")
INGECAD = Path(os.environ.get("INGECAD_SRC", ROOT.parent / "ingecad")).resolve()

for p in (str(ROOT), str(INGECAD)):
    if p not in sys.path:
        sys.path.insert(0, p)

if not (INGECAD / "core").is_dir():
    raise SystemExit(
        f"No encuentro las fuentes de IngeCAD en {INGECAD}. Clone "
        "https://github.com/ingelibre/ingecad junto a este repositorio o defina INGECAD_SRC.")

# El código compartido con la extensión de IngeTrazo (arquitectura_ingetrazo/arq_shared)
# no se guarda en el repositorio: se copia de su fuente antes de las pruebas,
# como al construir el ZIP (scripts/bundle_roundtrip.py).
# Con pytest-xdist lo prepara solo el proceso principal, antes de lanzar los trabajadores:
# si cada trabajador lo rehiciera a la vez, uno borraría la carpeta mientras otro la copia.
if (ROOT / "scripts" / "bundle_roundtrip.py").is_file() and not os.environ.get("PYTEST_XDIST_WORKER"):
    sys.path.insert(0, str(ROOT / "scripts"))
    from bundle_roundtrip import bundle  # noqa: E402
    bundle()

# Estos ficheros construyen el ZIP en la misma carpeta dist/: con varios procesos van en el mismo.
CONSTRUYEN_PAQUETE = {"test_paquete.py", "test_r43_paquete_ci.py", "test_usabilidad6_paquete.py"}


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    """Con ``-n 4 --dist loadgroup``, cada fichero de pruebas va entero a un solo proceso."""
    # xdist pone dist="no" en el trabajador y conserva la decisión en loadgroup.
    # Hay que marcar antes de que su hook componga los identificadores de grupo.
    if config.getoption("dist", "no") != "loadgroup" and not getattr(config.option, "loadgroup", False):
        return
    for prueba in items:
        fichero = prueba.path.name
        prueba.add_marker(pytest.mark.xdist_group("paquete" if fichero in CONSTRUYEN_PAQUETE else fichero))
