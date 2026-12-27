# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la ficha real y -ARQDIAG comparten el informe sin escribir el dibujo ni el historial.
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from tests.conftest import INGECAD


@pytest.mark.parametrize('perfil', ['planos', 'termico'])
def test_diagnostico_en_la_interfaz_real(perfil, tmp_path):
    pytest.importorskip('PySide6.QtTest')
    entorno = dict(os.environ)
    entorno.update({'INGECAD_SRC': str(INGECAD), 'ARQ_PERFIL': perfil,
                    'XDG_CONFIG_HOME': str(tmp_path / 'config'),
                    'XDG_DATA_HOME': str(tmp_path / 'datos'),
                    'QT_QPA_PLATFORM': os.environ.get('QT_QPA_PLATFORM', 'offscreen')})
    guion = Path(__file__).with_name('ventana_diagnostico_r29.py')
    proceso = subprocess.run([sys.executable, "-X", "utf8", '-I', str(guion), str(tmp_path)],
                             env=entorno, capture_output=True, text=True, encoding="utf-8", timeout=120)
    linea = next((linea for linea in proceso.stdout.splitlines() if linea.startswith('RESULTADO ')), None)
    assert proceso.returncode == 0 and linea, proceso.stdout[-2500:] + proceso.stderr[-3500:]
    datos = json.loads(linea.removeprefix('RESULTADO '))
    assert datos['cuadros_ficha'] == 1 and datos['cuadros_variantes'] == 0
    assert datos['copias_iguales'] and datos['modelo_igual'] and datos['historial_igual']
    assert datos['marca_modificado_igual'] and not datos['excepciones']
