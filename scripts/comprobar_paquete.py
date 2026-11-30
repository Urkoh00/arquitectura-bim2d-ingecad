# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: valida copias generadas y carga el ZIP aislado con cada anfitrión.
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def comprobar_contenido(archivo):
    nombres = archivo.namelist()
    if len(nombres) != len(set(nombres)):
        raise ValueError("El paquete tiene rutas duplicadas")
    obligatorios = ("arquitectura/__init__.py", "ingetrazo_ext/arquitectura_bim.py",
                    "ingetrazo_ext/arq_shared/MANIFEST.json", ".coveragerc",
                    # carpeta única lista para instalar en IngeTrazo
                    "arquitectura_ingetrazo/__init__.py",
                    "arquitectura_ingetrazo/arquitectura_bim.py",
                    "arquitectura_ingetrazo/arq_shared/MANIFEST.json")
    if not all(nombre in nombres for nombre in obligatorios):
        raise ValueError("Falta el plugin, la extensión, la carpeta instalable, sus copias o la cobertura")
    for nombre in nombres:
        ruta = Path(nombre)
        if ruta.is_absolute() or ".." in ruta.parts:
            raise ValueError("El paquete contiene una ruta fuera de su raíz")
    manifiesto = json.loads(archivo.read(obligatorios[2]))
    if not manifiesto:
        raise ValueError("El manifiesto compartido está vacío")
    for nombre, esperado in manifiesto.items():
        fuente = archivo.read("arquitectura/" + nombre)
        copia = archivo.read("ingetrazo_ext/arq_shared/" + nombre)
        if fuente != copia or hashlib.sha256(copia).hexdigest() != esperado:
            raise ValueError("Copia compartida desactualizada: " + nombre)
    # la carpeta instalable no puede divergir de la fuente de la extensión
    for nombre in nombres:
        if nombre.startswith("arquitectura_ingetrazo/") and not nombre.endswith("/"):
            equivalente = "ingetrazo_ext/" + nombre[len("arquitectura_ingetrazo/"):]
            if equivalente not in nombres or archivo.read(nombre) != archivo.read(equivalente):
                raise ValueError("La carpeta instalable difiere de la extensión: " + nombre)
    if "arquitectura_ingetrazo/arq_shared/MANIFEST.json" not in nombres:
        raise ValueError("La carpeta instalable no anida arq_shared")
    if archivo.testzip() is not None:
        raise ValueError("El paquete tiene un error de integridad")
    return len(manifiesto)


CARGAR_EDITOR = """
import sys
from pathlib import Path
raiz, anfitrion = map(Path, sys.argv[1:])
sys.path[:0] = [str(anfitrion)]
from core.plugins import load_plugin
plugin = load_plugin(raiz / 'arquitectura', bundled=False)
assert plugin.available, plugin.reason
assert plugin.spec.tools and plugin.spec.commands
assert plugin.spec.id == 'arquitectura'
"""

CARGAR_EXTENSION = """
import sys
from pathlib import Path
raiz, anfitrion = map(Path, sys.argv[1:])
sys.path[:0] = [str(raiz / 'ingetrazo_ext'), str(anfitrion)]
import arquitectura_bim
import arq_shared.estructura_modelo
import arq_shared.roundtrip_model
assert callable(arquitectura_bim.validate_contract)
assert Path(arquitectura_bim.__file__).is_relative_to(raiz)
assert not any(nombre == 'tools.base' for nombre in sys.modules)
"""

# La carpeta instalable se copia SOLA a la carpeta de plugins de IngeTrazo y
# debe cargar como un único paquete con `setup`, con `arq_shared` anidado (no
# como una extensión más al nivel superior de la carpeta de plugins).
CARGAR_PAQUETE_UNICO = """
import shutil, sys
from pathlib import Path
raiz, anfitrion = map(Path, sys.argv[1:])
plugins = raiz / '_plugins_sim'
plugins.mkdir(exist_ok=True)
shutil.copytree(raiz / 'arquitectura_ingetrazo', plugins / 'arquitectura_ingetrazo')
# el usuario copia UNA sola carpeta: arq_shared queda anidado, no como hermano
assert not (plugins / 'arq_shared').exists()
assert (plugins / 'arquitectura_ingetrazo' / 'arq_shared' / '__init__.py').is_file()
sys.path[:0] = [str(plugins), str(anfitrion)]
import arquitectura_ingetrazo
assert callable(arquitectura_ingetrazo.setup)
# importar el paquete no debe arrastrar el núcleo del editor (setup es perezoso)
assert not any(nombre == 'tools.base' for nombre in sys.modules)
"""


def comprobar(ruta, ingecad, ingetrazo):
    with tempfile.TemporaryDirectory(prefix="arq_paquete_") as temporal:
        raiz = Path(temporal)
        with zipfile.ZipFile(ruta) as archivo:
            copias = comprobar_contenido(archivo)
            archivo.extractall(raiz)
        for programa, anfitrion in ((CARGAR_EDITOR, ingecad),
                                    (CARGAR_EXTENSION, ingetrazo),
                                    (CARGAR_PAQUETE_UNICO, ingetrazo)):
            proceso = subprocess.run(
                [sys.executable, "-I", "-c", programa, str(raiz), str(anfitrion)],
                cwd=raiz, capture_output=True, text=True, timeout=90, check=False,
            )
            if proceso.returncode:
                raise ValueError("No carga el paquete aislado: " + proceso.stderr)
    return {"copias_verificadas": copias, "carga_2d": True, "carga_extension": True,
            "carga_carpeta_unica": True}


def main():
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("paquete", type=Path)
    argumentos.add_argument("--ingecad", required=True, type=Path)
    argumentos.add_argument("--ingetrazo", required=True, type=Path)
    opciones = argumentos.parse_args()
    resultado = comprobar(opciones.paquete.resolve(), opciones.ingecad.resolve(),
                          opciones.ingetrazo.resolve())
    print(json.dumps(resultado, ensure_ascii=False))


if __name__ == "__main__":
    main()
