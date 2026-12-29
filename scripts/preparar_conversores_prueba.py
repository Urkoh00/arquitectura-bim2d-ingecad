# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: instala para las pruebas los conversores del paquete oficial de IngeCAD 0.8.3.
import argparse
import hashlib
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

VERSION = '0.8.3'
PAQUETES = {
    'linux': (
        'IngeCAD-0.8.3-linux-x86_64.tar.gz',
        '4ffba0a3aadcae40ad7fe1b18d8828fc550ac083ee2d392f5c652b41c6f87737',
    ),
    'win32': (
        'IngeCAD-0.8.3-windows-x64.zip',
        'e7f609fd77c1aaf2b96fece7b8a5e65256dcd9512fb40d723ea422d61cdc9045',
    ),
}


def huella(ruta):
    valor = hashlib.sha256()
    with ruta.open('rb') as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b''):
            valor.update(bloque)
    return valor.hexdigest()


def descargar(carpeta):
    sistema = 'win32' if sys.platform == 'win32' else 'linux'
    nombre, esperada = PAQUETES[sistema]
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / nombre
    if not destino.is_file() or huella(destino) != esperada:
        url = f'https://github.com/ingelibre/ingecad/releases/download/v{VERSION}/{nombre}'
        parcial = destino.with_suffix(destino.suffix + '.part')
        with urllib.request.urlopen(url, timeout=120) as entrada, parcial.open('wb') as salida:
            shutil.copyfileobj(entrada, salida, length=1024 * 1024)
        if huella(parcial) != esperada:
            parcial.unlink()
            raise ValueError('El paquete oficial no coincide con su SHA-256 fijado')
        parcial.replace(destino)
    return destino


def _nombre_binario(nombre):
    ruta = PurePosixPath(nombre.replace('\\', '/'))
    if '/vendor/libredwg/bin/' not in '/' + str(ruta):
        return None
    if ruta.is_absolute() or '..' in ruta.parts:
        raise ValueError('Ruta no válida dentro del paquete de conversores')
    return ruta.name


def instalar(paquete, anfitrion):
    destino = anfitrion / 'vendor/libredwg/bin'
    destino.mkdir(parents=True, exist_ok=True)
    copiados = []
    if paquete.suffix == '.zip':
        with zipfile.ZipFile(paquete) as archivo:
            for entrada in archivo.infolist():
                nombre = _nombre_binario(entrada.filename)
                if nombre is not None and not entrada.is_dir():
                    with archivo.open(entrada) as origen, (destino / nombre).open('wb') as salida:
                        shutil.copyfileobj(origen, salida)
                    copiados.append(nombre)
    else:
        with tarfile.open(paquete) as archivo:
            for entrada in archivo:
                nombre = _nombre_binario(entrada.name)
                if nombre is not None and entrada.isfile():
                    origen = archivo.extractfile(entrada)
                    if origen is None:
                        raise ValueError('No se puede leer un conversor del paquete')
                    with origen, (destino / nombre).open('wb') as salida:
                        shutil.copyfileobj(origen, salida)
                    (destino / nombre).chmod(0o755)
                    copiados.append(nombre)
    sufijo = '.exe' if sys.platform == 'win32' else ''
    for programa in ('dwg2dxf', 'dxf2dwg'):
        if programa + sufijo not in copiados:
            raise ValueError(f'Falta el conversor {programa} en el paquete oficial')
    return copiados


def main():
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument('--ingecad', type=Path, required=True)
    argumentos.add_argument('--cache', type=Path, required=True)
    opciones = argumentos.parse_args()
    paquete = descargar(opciones.cache)
    copiados = instalar(paquete, opciones.ingecad)
    print(f'Conversores oficiales {VERSION}, SHA-256 verificado: {", ".join(copiados)}')


if __name__ == '__main__':
    main()
