# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la propuesta aislada produce capas IFC reales a partir del contrato actual.
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import uuid

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = anfitrion.plugin


def test_contrato_actual_hasta_ifc_multicapa_con_propuesta_aislada(plugin, tmp_path):
    propuesta = os.environ.get('ARQ_R48B_INGETRAZO_PROPUESTA')
    if not propuesta:
        pytest.skip('Requiere copia aislada de IngeTrazo con la propuesta R48B aplicada')
    sesion = Session(plugin)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    superior = {'id': uuid.uuid4().hex, 'name': 'Ensayo superior', 'elevation': 7}
    catalogo['levels'].append(superior)
    niveles.apply(sesion.tool('MURO').ctx, catalogo)
    api = modulo(plugin, 'architectural_v10')
    for indice, referencia in enumerate(('eje', 'izquierda', 'derecha')):
        for caso, (angulo, base) in enumerate(((0, 0), (30, 0), (30, 7))):
            inicio = (indice * 50 + caso * 10, caso * 12)
            a = math.radians(angulo)
            final = (inicio[0] + 4 * math.cos(a), inicio[1] + 4 * math.sin(a))
            nivel = superior if base else catalogo['levels'][0]
            sesion.history.execute(api.create_wall(inicio, final, .3, 2.7, base,
                reference=referencia, material='Muro sintético', wall_category='fachada',
                layers=[[.1, 'Hoja exterior'], [.2, 'Aislante']], orden_capas='exterior-interior',
                cara_exterior='izquierda' if caso == 2 else 'derecha',
                level_id=nivel['id'], level=nivel['name']))
    ruta = tmp_path / 'capas_r48b.arqbim'
    modulo(plugin, 'exchange').write(sesion.document.doc, ruta)
    script = Path(__file__).parents[1] / 'scripts' / 'verificar_capas_r48b.py'
    proceso = subprocess.run([sys.executable, "-X", "utf8", '-I', str(script), str(ruta)],
                              env={**os.environ, 'INGETRAZO_SRC': propuesta,
                                   'QT_QPA_PLATFORM': 'offscreen'},
                              capture_output=True, text=True, encoding="utf-8", check=False, timeout=180)
    assert proceso.returncode == 0, proceso.stdout[-3000:] + proceso.stderr[-5000:]
    resultado = json.loads(proceso.stdout.strip().splitlines()[-1])
    assert resultado['muros'] == 9
    assert all(fila['errores_express'] == 0 for fila in resultado['resultados'])
