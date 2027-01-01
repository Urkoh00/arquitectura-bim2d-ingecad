# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el arranque en segundo plano conserva el modelo y activa órdenes y reactores BIM.
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from core.document import Document

from arquitectura_ingecad import expediente
from tests import test_ingecad_integration, test_v14973_ejemplos
from tests.entorno_ventana import entorno_ventana

plugin = test_ingecad_integration.plugin
ejemplos = test_v14973_ejemplos.ejemplos


@pytest.mark.parametrize('formato', ['dxf', 'dwg'])
def test_doble_clic_abre_el_modelo_y_la_edicion_nativa_es_deshacible(
        plugin, ejemplos, tmp_path, formato):
    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    esperado = expediente.huella(documento.doc)
    archivo = tmp_path / ('vivienda de prueba.' + formato)
    documento.save_as(archivo)
    destino = Path(os.environ.get('ARQ_RESULTADOS_V14974', tmp_path)) / formato
    destino.mkdir(parents=True, exist_ok=True)
    salida = destino / 'apertura.json'
    entorno = entorno_ventana()
    for clave in ('XDG_CONFIG_HOME', 'XDG_CACHE_HOME', 'APPDATA'):
        carpeta = tmp_path / clave.lower()
        carpeta.mkdir()
        entorno[clave] = str(carpeta)
    proceso = subprocess.run(
        [sys.executable, '-X', 'utf8', '-X', 'faulthandler', '-I',
         str(Path(__file__).with_name('ventana_v14974_apertura.py')),
         '--archivo', str(archivo), '--salida', str(salida)],
        env=entorno, capture_output=True, text=True, encoding='utf-8',
        timeout=180, check=False,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    datos = json.loads(salida.read_text(encoding='utf-8'))
    assert datos['anfitrion'] == '0.8.3'
    assert datos['nativo'] == (os.environ['INGECAD_NATIVE'] == '1')
    assert datos['huella_inicial'] == esperado
    assert datos['plugin_activo'] == 'arquitectura_ingecad'
    assert datos['reactor_actualiza'] and datos['deshacer_rehacer']
    assert not datos['dialogos']
    if pantalla := os.environ.get('ARQ_QPA_VENTANA'):
        assert datos['pantalla']['plataforma'] == pantalla
        assert datos['pantalla']['contexto_gl_valido']
