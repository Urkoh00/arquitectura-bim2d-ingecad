# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ida y vuelta sintética y puerta pendiente para el contrato limpio del productor.
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from core.plugins import PluginContext

from tests import test_ingecad_integration as integracion
from tests.aceptacion_planos2d import Sesion
from tests.escenarios_r27 import modulo
from tests.test_r45_lectura import minimo

plugin = integracion.plugin


def exportar(plugin, datos, ruta):
    sesion = Sesion(plugin)
    host = SimpleNamespace(document=sesion.document, history=sesion.history,
                           tools=SimpleNamespace(_execute=sesion.history.execute))
    ctx = PluginContext(host=host, echo=sesion.salida.append)
    importador = modulo(plugin, 'importar_plantagen')
    informe = importador.importar_datos(ctx, datos)
    assert informe.aplicado, informe.avisos
    plugin.commands['UNIONESARQ'](ctx)
    arquitectonico = modulo(plugin, 'architectural')
    ids = {d['id'] for e in sesion.document.doc.modelspace()
           if (d := arquitectonico.metadata(e) or {}).get('kind') == 'wall'}
    lineas = [d for e in sesion.document.doc.modelspace()
              if (d := arquitectonico.metadata(e) or {}).get('kind') == 'junction_edge']
    assert lineas
    assert all(d['wall_ids'] and set(d['wall_ids']) <= ids for d in lineas)
    profundidad = sesion.history.depth
    resultado = plugin.commands['EXPORTARBIM'](ctx, str(ruta))
    assert resultado is not None, sesion.salida
    assert ruta.is_file()
    assert sesion.history.depth == profundidad
    return informe


def humo_oficial(ruta):
    script = Path(__file__).parents[1] / 'scripts' / 'verificar_importacion_r45.py'
    proceso = subprocess.run([sys.executable, "-X", "utf8", '-I', str(script), str(ruta)],
                             env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'},
                             capture_output=True, text=True, encoding="utf-8", timeout=180, check=False)
    assert proceso.returncode == 0, proceso.stdout[-2000:] + proceso.stderr[-4000:]
    return json.loads(proceso.stdout.strip().splitlines()[-1])


def test_sintetico_importa_regenera_y_llega_al_ifc_oficial(plugin, tmp_path):
    ruta = tmp_path / 'minimo_sintetico.arqbim'
    exportar(plugin, minimo(), ruta)
    resultado = humo_oficial(ruta)
    assert resultado['errores_express'] == 0
    assert resultado['clases'] == {'IfcWall': 5,
                                    'IfcDoor': 3, 'IfcWindow': 2, 'IfcSpace': 3}
    assert resultado['vanos_contrato'] == 5
    assert resultado['error_maximo_volumen_muros'] < 1e-4
    assert ruta.with_suffix('.ifc').is_file()
    assert ruta.with_suffix('.igz').is_file()


@pytest.mark.skipif(not os.environ.get('ARQ_PLANTAGEN_V18'),
                    reason='Pendiente JSON limpio del productor: ARQ_PLANTAGEN_V18')
def test_contrato_externo_limpio_por_la_cadena_oficial(plugin, tmp_path):
    datos = json.loads(Path(os.environ['ARQ_PLANTAGEN_V18']).read_text(encoding='utf-8-sig'))
    resultado = exportar(plugin, datos, tmp_path / 'contrato_externo.arqbim')
    assert not any(resultado.omitidos.values()), resultado.avisos
    assert humo_oficial(tmp_path / 'contrato_externo.arqbim')['errores_express'] == 0
