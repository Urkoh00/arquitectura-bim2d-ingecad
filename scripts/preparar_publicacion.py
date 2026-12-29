# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prepara las sumas y notas de una entrega existente sin publicar ni crear etiquetas.
import argparse
import hashlib
import re
from pathlib import Path


def preparar(carpeta):
    carpeta = Path(carpeta)
    paquetes = sorted(carpeta.glob('ARQBIM-CTEX_IngeCAD_v*.zip'))
    if len(paquetes) != 1:
        raise ValueError('Debe existir exactamente un instalable de esta versión')
    nombre = paquetes[0].name
    coincidencia = re.fullmatch(r'ARQBIM-CTEX_IngeCAD_v([0-9.]+(?:-dev)?)\.zip', nombre)
    if coincidencia is None:
        raise ValueError('Nombre de versión no reconocido: ' + nombre)
    version = coincidencia[1]
    archivos = [paquetes[0], carpeta / f'ARQBIM-CTEX_IngeCAD_fuentes_v{version}.zip',
                carpeta / f'AUDITORIA_FUENTES_v{version}.md']
    for archivo in archivos:
        if not archivo.is_file():
            raise ValueError('Falta el fichero de entrega: ' + archivo.name)
    sumas = ''.join(hashlib.sha256(archivo.read_bytes()).hexdigest() + '  ' + archivo.name + '\n'
                    for archivo in archivos)
    (carpeta / 'SHA256SUMS').write_text(sumas, encoding='utf-8', newline='\n')
    notas = (f'ARQBIM-CTEX {version}.\n\n'
             'Instalable, fuentes y dosier del código del mismo commit etiquetado. '
             'Consulte el historial y los límites documentados antes de utilizarlo.\n\n'
             'SHA-256 de los ficheros adjuntos:\n\n```text\n' + sumas + '```\n')
    (carpeta / 'NOTAS_PUBLICACION.md').write_text(notas, encoding='utf-8', newline='\n')
    return archivos


if __name__ == '__main__':
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument('--carpeta', type=Path, required=True)
    preparar(argumentos.parse_args().carpeta)
