# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: aísla los cierres del volcado temporizado usando solo JSON de la biblioteca estándar.
import argparse
import faulthandler
import json
import re
import subprocess
import sys
import time
from pathlib import Path


def recorrer(duracion, volcado):
    datos = {
        'tipo': 'ejemplo sintetico', 'puntos': [[12.0, 6.0], [17.0, 6.0]],
        'capas': [[0.02, 'Yeso'], [0.25, 'Ladrillo'], [0.02, 'Yeso']],
        'detalle': {'nombre': 'planta sintética', 'altura': 3.0, 'base': 12.0,
                    'huecos': [{'ancho': 1.2, 'alto': 1.3, 'antepecho': 1.0}]},
    }
    texto = json.dumps(datos, ensure_ascii=False)
    sospecha = re.compile(r'NaN|Infinity|[0-9][eE][+]?[0-9]{3}')

    def leer(valor):
        return (json.loads(valor) if not sospecha.search(valor)
                else json.loads(valor, parse_float=float))

    print(sys.version, flush=True)
    if volcado:
        faulthandler.dump_traceback_later(0.01, repeat=True)
    inicio = time.monotonic()
    lecturas = 0
    while time.monotonic() - inicio < duracion:
        for _numero in range(500):
            copia = json.loads(json.dumps(leer(texto)))
            assert copia == datos
            lecturas += 1
    faulthandler.cancel_dump_traceback_later()
    print(json.dumps({'lecturas': lecturas, 'terminado': True}), flush=True)


def comparar(salida, duracion, intentos):
    salida.mkdir(parents=True, exist_ok=True)
    resultados = []
    for numero in range(intentos + 1):
        volcado = numero != 0
        argumentos = [sys.executable, '-X', 'utf8', '-I', '-S', '-X', 'faulthandler', __file__,
                      '--hijo', '--duracion', str(duracion)]
        if volcado:
            argumentos.append('--volcado')
        # La fecha límite es externa: no depende de la función que estamos diagnosticando.
        try:
            proceso = subprocess.run(argumentos, capture_output=True, text=True,
                                     encoding='utf-8', timeout=duracion + 10, check=False)
            codigo = proceso.returncode
            registro = proceso.stdout + proceso.stderr
        except subprocess.TimeoutExpired as error:
            codigo = 'tiempo_agotado'
            registro = str(error)
        nombre = f'volcado_{numero}.log' if volcado else 'control_sin_volcado.log'
        (salida / nombre).write_text(registro, encoding='utf-8')
        resultados.append({'volcado_temporizado': volcado, 'retorno': codigo, 'registro': nombre})
    informe = {'python': sys.version, 'ejecutable': sys.executable, 'intentos': resultados}
    (salida / 'resultado.json').write_text(json.dumps(informe, ensure_ascii=False, indent=2) + '\n',
                                          encoding='utf-8')
    print(json.dumps(informe, ensure_ascii=False))


def main():
    opciones = argparse.ArgumentParser(description=__doc__)
    opciones.add_argument('--salida', type=Path, default=Path('diagnostico_volcado_json'))
    opciones.add_argument('--duracion', type=float, default=2.0)
    opciones.add_argument('--intentos', type=int, default=3)
    opciones.add_argument('--hijo', action='store_true', help=argparse.SUPPRESS)
    opciones.add_argument('--volcado', action='store_true', help=argparse.SUPPRESS)
    datos = opciones.parse_args()
    if not 0 < datos.duracion <= 30 or not 1 <= datos.intentos <= 10:
        opciones.error('Duración entre 0 y 30 segundos e intentos entre 1 y 10')
    if datos.hijo:
        recorrer(datos.duracion, datos.volcado)
    else:
        comparar(datos.salida, datos.duracion, datos.intentos)


if __name__ == '__main__':
    main()
