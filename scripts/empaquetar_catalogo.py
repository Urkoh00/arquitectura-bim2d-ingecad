#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: construye el .zip del catálogo ingecad-extensions: SOLO la carpeta
#   arquitectura_ingecad/ (con su __init__.py que define PLUGIN = PluginSpec), sin .pyc
#   ni archivos compilados, de forma DETERMINISTA (orden y fecha fijos) para que
#   su SHA-256 sea estable y coincida con el declarado en arquitectura.toml.
#   No incluye arquitectura_ingetrazo (eso no va en el catálogo de IngeCAD).
import hashlib
import os
import sys
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = "arquitectura_ingecad"
EXCLUIR_SUFIJOS = (".pyc", ".pyo", ".so", ".dll", ".dylib")
EXCLUIR_DIRS = {"__pycache__"}
FECHA = (2026, 1, 1, 0, 0, 0)   # fija: el zip no depende de la hora de empaquetado


def archivos():
    base = os.path.join(RAIZ, CARPETA)
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUIR_DIRS)
        for nombre in sorted(filenames):
            if nombre.endswith(EXCLUIR_SUFIJOS):
                continue
            absoluto = os.path.join(dirpath, nombre)
            relativo = os.path.relpath(absoluto, RAIZ)   # arquitectura_ingecad/...
            yield absoluto, relativo


def construir(destino):
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for absoluto, relativo in archivos():
            info = zipfile.ZipInfo(relativo.replace(os.sep, "/"), date_time=FECHA)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(absoluto, "rb") as f:
                z.writestr(info, f.read())
    with open(destino, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "dist", "arquitectura.zip")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    sha = construir(destino)
    tam = os.path.getsize(destino)
    print(f"escrito: {destino}")
    print(f"tamaño : {tam} bytes ({tam/1e6:.2f} MB)")
    print(f"sha256 : {sha}")
    if tam > 5 * 1024 * 1024:
        print("AVISO: supera los 5 MB que pide el catálogo.")
        sys.exit(1)
