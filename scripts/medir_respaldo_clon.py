# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mide tiempo y memoria adicional del respaldo y del clon sobre un DXF sintético.
import argparse
import gc
import io
import json
import os
import statistics
import sys
import time
import tracemalloc
from pathlib import Path


def medir(operacion, repeticiones):
    """Mantiene el resultado vivo hasta leer el pico de memoria; no mide su destrucción."""
    tiempos, picos = [], []
    for _ in range(repeticiones):
        gc.collect()
        tracemalloc.start()
        inicio = time.perf_counter()
        resultado = operacion()
        tiempos.append(time.perf_counter() - inicio)
        picos.append(tracemalloc.get_traced_memory()[1])
        tracemalloc.stop()
        del resultado
    return {'segundos': tiempos, 'mediana_s': statistics.median(tiempos),
            'pico_bytes': picos, 'mediana_pico_bytes': statistics.median(picos)}


def principal():
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument('dxf', type=Path)
    analizador.add_argument('--repeticiones', type=int, default=3)
    opciones = analizador.parse_args()
    sys.path.insert(0, os.environ['INGECAD_SRC'])
    from core.document import Document
    import ezdxf
    from arquitectura_ingecad.respaldo_creacion import RespaldoCreacion

    documento = Document.load(opciones.dxf)

    def clonar():
        texto = io.StringIO()
        documento.doc.write(texto)
        texto.seek(0)
        return Document(ezdxf.read(texto))

    salida = {'entidades': len(documento.doc.modelspace()),
              'respaldo': medir(lambda: RespaldoCreacion(documento), opciones.repeticiones),
              'clon': medir(clonar, opciones.repeticiones),
              'metodo': 'Tiempo con tracemalloc activo; pico de asignaciones Python adicionales'}
    print(json.dumps(salida, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    principal()
