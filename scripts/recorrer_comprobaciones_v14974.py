# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: registra CUMPLIMIENTOCTE y EXPEDIENTEARQ por sus órdenes sobre una fuente y dibujo explícitos.
import argparse
import json
import os
import sys
import time
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace


def recorrer(fuentes, dibujo, salida):
    sys.path[:0] = [os.environ['INGECAD_SRC'], str(fuentes)]
    from core.document import Document
    from core.plugins import load_plugin
    from core.version import __version__ as version_anfitrion
    from tools.base import ToolContext

    cargado = load_plugin(fuentes / 'arquitectura_ingecad', bundled=False)
    if not cargado.available:
        raise ValueError(cargado.reason)
    paquete = cargado.spec.tools['MURO'].__module__.rsplit('.', 1)[0]
    expediente = import_module(paquete + '.expediente')
    documento = Document.load(dibujo)
    antes = expediente.huella(documento.doc)
    mensajes = []
    servicios = SimpleNamespace(window=SimpleNamespace(document=documento))
    contexto = ToolContext(execute=lambda _c: None, prompt=mensajes.append,
                           echo=mensajes.append, finish=lambda: None, services=servicios)
    herramienta = cargado.spec.tools['-CUMPLIMIENTOCTE'](contexto)
    inicio = time.perf_counter()
    herramienta.start()
    segundos_cte = time.perf_counter() - inicio
    filas = herramienta.filas
    herramienta.on_enter()
    salida.mkdir(parents=True, exist_ok=True)
    contexto_archivo = SimpleNamespace(document=documento, echo=mensajes.append,
                                       host=None, services=None, sin_dialogos=True)
    inicio = time.perf_counter()
    ruta = cargado.spec.commands['-EXPEDIENTEARQ'](contexto_archivo, str(salida / 'modelo.arqexp'))
    segundos_expediente = time.perf_counter() - inicio
    if ruta is None:
        raise ValueError('EXPEDIENTEARQ no produjo un fichero: ' + '\n'.join(mensajes[-5:]))
    datos = json.loads(ruta.read_text(encoding='utf-8'))
    if expediente.validar(datos) or expediente.huella(documento.doc) != antes:
        raise ValueError('El expediente no es válido o se ha modificado el dibujo')
    informe = {'version_plugin': cargado.spec.version, 'version_anfitrion': version_anfitrion,
               'huella_modelo': antes, 'segundos_cumplimiento': segundos_cte,
               'segundos_expediente': segundos_expediente, 'filas': filas,
               'dibujo_intacto': True, 'expediente_valido': True}
    (salida / 'recorrido.json').write_text(
        json.dumps(informe, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8',
    )


if __name__ == '__main__':
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument('--fuentes', type=Path, required=True)
    argumentos.add_argument('--dibujo', type=Path, required=True)
    argumentos.add_argument('--salida', type=Path, required=True)
    opciones = argumentos.parse_args()
    recorrer(opciones.fuentes.resolve(), opciones.dibujo.resolve(), opciones.salida.resolve())
