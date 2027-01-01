# SPDX-License-Identifier: GPL-3.0-or-later
"""Copia literal del código del plugin que necesita la extensión de IngeTrazo.

La extensión (arquitectura_ingetrazo/_arq_edit.py) regenera en IngeTrazo los elementos
cambiados con EL MISMO código que los generó en IngeCAD: nunca una segunda
implementación. Ese código se copia a ``arquitectura_ingetrazo/arq_shared/``:

- al construir el ZIP de cada versión (scripts/empaquetar.py);
- al ejecutar las pruebas (tests/conftest.py).

La carpeta NO se guarda en el repositorio (.gitignore): así no puede quedar
desfasada respecto de su fuente. MANIFEST.json lleva el SHA-256 de cada copia.

Uso:  python scripts/bundle_roundtrip.py   (escribe arquitectura_ingetrazo/arq_shared)
"""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "arquitectura_ingecad"
# módulos sin dependencias del anfitrión que usa la extensión (directa o
# indirectamente, desde exchange.py y roundtrip_model.py)
FILES = ["indice_orden.py", "clases_mobiliario.py", "huecos_planta.py", "recintos_modelo.py", "recintos_virtuales.py", "space_envelope.py", "superficies_calculo.py", "presentacion.py", "incidencias_ejecucion.py", "cte_usos.py", "iluminacion_datos.py", "esquemas_modelo.py", "escritura.py", "lectura_acotada.py", "perfiles.py", "version_ingetrazo.py", "he_huecos.py", "protecciones.py", "fijos.py", "sombras.py", "sombras_fijas.py", "doble.py", "sombras_geom.py", "higrotermia.py", "biblioteca_termica.py", "carpetas_usuario.py", "estructura_enlaces.py", "estructura_calculo.py", "estructura_catalogo.py", "estructura_secciones.py", "estructura_modelo.py", "cubiertas.py", "cubiertas_huecos.py", "cubiertas_estructura.py", "cubiertas_pluviales.py", "cubiertas_reparto.py", "pluviales_hs5.py", "roundtrip_model.py", "architectural.py", "exchange.py", "openings.py", "manillas.py", "cabinets.py",
         "curved_carpentry.py", "wall_categories.py", "capas_envolvente.py", "defensas.py", "particiones_virtuales.py",
         "recubrimientos_pilar.py", "sections.py", "profiles.py", "materiales_constructivos.py"]


def nombre_en_paquete(ruta, base=SOURCE):
    """Nombre de ``ruta`` dentro del ZIP y del manifiesto: siempre con «/», también en Windows."""
    return ruta.relative_to(base).as_posix()


def bundle(target=ROOT / "arquitectura_ingetrazo" / "arq_shared"):
    """Escribe la copia en ``target`` y devuelve su manifiesto {fichero: sha256}."""
    target = Path(target)
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    (target / "__init__.py").write_text("# SPDX-License-Identifier: GPL-3.0-or-later\n")
    files = FILES + [nombre_en_paquete(p)
                     for carpeta in ('dominio', 'geom')
                     for p in sorted((SOURCE / carpeta).glob('*.py'))]
    manifest = {}
    for name in files:
        p = target / name
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE / name, p)
        manifest[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (target / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    print(f"{len(bundle())} ficheros copiados en arquitectura_ingetrazo/arq_shared")
