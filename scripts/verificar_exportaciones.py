# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ensaya los escritores reales de expediente y BC3 con fecha y generador fijos.
import argparse
import datetime
import hashlib
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch


def principal():
    opciones = argparse.ArgumentParser(description=__doc__)
    opciones.add_argument('--fuentes', type=Path, required=True)
    opciones.add_argument('--entrada', type=Path, required=True)
    opciones.add_argument('--salida', type=Path, required=True)
    argumentos = opciones.parse_args()
    sys.path[:0] = [str(argumentos.fuentes), os.environ['INGECAD_SRC']]
    import arquitectura_ingecad
    from arquitectura_ingecad import expediente, indice_orden, mediciones
    from core.document import Document

    arquitectura_ingecad._VERSION = 'caracterizacion_v14970'
    fecha = datetime.datetime(2026, 12, 23, tzinfo=datetime.timezone.utc)
    documento = Document.load(argumentos.entrada)
    salida = argumentos.salida
    salida.mkdir(parents=True, exist_ok=True)
    crear = expediente.construir

    def crear_con_fecha(documento):
        return crear(documento, ahora=fecha)

    with patch.object(expediente, 'construir', crear_con_fecha):
        with indice_orden.lectura(documento.doc):
            expediente.escribir(documento, salida / 'edificio.arqexp')
    with indice_orden.lectura(documento.doc):
        mediciones.exportar(documento, salida / 'edificio.bc3', fecha=fecha.date())
    resumen = {nombre: {'bytes': (salida / nombre).stat().st_size,
                        'sha256': hashlib.sha256((salida / nombre).read_bytes()).hexdigest()}
               for nombre in ('edificio.arqexp', 'edificio.bc3')}
    (salida / 'SHA256.json').write_text(json.dumps(resumen, indent=2) + '\n')
    print(json.dumps(resumen, indent=2))


if __name__ == '__main__':
    principal()
