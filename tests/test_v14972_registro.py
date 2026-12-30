# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la separación del registro conserva órdenes, menús, alias, perfiles y valores iniciales.
import json
from pathlib import Path

from scripts.inventario_ordenes import generar


def test_inventario_previo_identico_salvo_las_dos_ordenes_autorizadas():
    referencia = Path(__file__).resolve().parents[1] / 'docs/evidencias_v14972/base/inventario.json'
    actual = generar()
    nombres = {'FICHAENERGIA', '-FICHAENERGIA'}
    nuevas = [orden for orden in actual['ordenes'] if orden['orden'] in nombres]
    assert {orden['orden'] for orden in nuevas} == nombres
    assert all(orden['perfil_minimo'] == 'termico' for orden in nuevas)
    # La referencia histórica queda intacta; únicamente se separa la ampliación del encargo.
    actual['ordenes'] = [orden for orden in actual['ordenes'] if orden['orden'] not in nombres]
    base = json.loads(referencia.read_text())
    # v1.49.76: el propietario pasó estas órdenes de datos del CTE al perfil de normativa.
    normativa = {f'{guion}{orden}' for orden in ('FUEGOARQ', 'CLASESSUA', 'ILUMINACIONARQ', 'UNIDADUSO')
                 for guion in ('', '-')}
    movidas = [orden for orden in actual['ordenes'] if orden['orden'] in normativa]
    assert movidas and all(orden['perfil_minimo'] == 'termico' for orden in movidas)
    for datos in (actual, base):
        datos['ordenes'] = [orden for orden in datos['ordenes'] if orden['orden'] not in normativa]
    assert actual == base
