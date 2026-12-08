# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mide cargas frías y repetidas de auxiliares; no mide el arranque de Qt.
import importlib.machinery
import importlib.util
import json
import os
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from unittest.mock import patch

raiz = Path(sys.argv[1]).resolve()
salida = Path(sys.argv[2]).resolve()
sys.path.insert(0, os.environ['INGETRAZO_SRC'])
ruta = raiz / 'arquitectura_ingetrazo' / 'arquitectura_bim.py'
especificacion = importlib.util.spec_from_file_location('medicion_arquitectura', ruta)
extension = importlib.util.module_from_spec(especificacion)
especificacion.loader.exec_module(extension)
nombres = ('_arq_edit', '_arqbim_sync', '_arq_virtuales', '_arq_virtuales_escena',
           '_arq_metrado', '_arq_revision', '_arq_presentacion')
ejecuciones = Counter()
ejecutar = importlib.machinery.SourceFileLoader.exec_module


def contar(cargador, modulo):
    archivo = Path(cargador.path)
    if archivo.parent == ruta.parent and archivo.stem in nombres:
        ejecuciones[archivo.stem] += 1
    return ejecutar(cargador, modulo)


with patch.object(importlib.machinery.SourceFileLoader, 'exec_module', contar):
    inicio = time.perf_counter()
    for nombre in nombres:
        extension.__import_edit() if nombre == '_arq_edit' else extension._auxiliar_revision(nombre)
    frio = time.perf_counter() - inicio
    cargas_frias = dict(ejecuciones)
    muestras = []
    for _ in range(5):
        inicio = time.perf_counter()
        for _ in range(100):
            for nombre in nombres:
                if nombre == '_arq_edit':
                    extension.__import_edit()
                else:
                    extension._auxiliar_revision(nombre)
        muestras.append(time.perf_counter() - inicio)
resultado = {'version_python': sys.version, 'auxiliares': list(nombres),
             'llamadas_por_muestra': 700, 'muestras': muestras,
             'mediana_segundos': statistics.median(muestras), 'frio_segundos': frio,
             'ejecuciones_frias': cargas_frias, 'ejecuciones_totales': dict(ejecuciones),
             'alcance': 'Solo carga de código; no mide pintura, modelos ni arranque Qt'}
salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(resultado, ensure_ascii=False))
