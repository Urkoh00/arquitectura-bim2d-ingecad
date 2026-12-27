# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la caché se comprueba en el núcleo vigente del modelador, con ambos perfiles de oferta.
import os
import subprocess
import sys
from pathlib import Path

import pytest
from tests.modelos_auditoria72_f4 import contrato


@pytest.mark.parametrize('perfil', ['planos', 'termico'])
def test_dos_ventanas_no_comparten_escenas_y_no_recargan_auxiliares(tmp_path, perfil):
    import json

    entrada = tmp_path / 'modelo.arqbim'
    entrada.write_text(json.dumps(contrato()))
    script = Path(__file__).with_name('escenario_auditoria78_f4_modelador.py')
    proceso = subprocess.run([sys.executable, "-X", "utf8", '-I', str(script), str(entrada), str(tmp_path)],
                             env={**os.environ, 'ARQ_PERFIL': perfil,
                                  'QT_QPA_PLATFORM': 'offscreen',
                                  'XDG_CONFIG_HOME': str(tmp_path / 'config'),
                                  'XDG_CACHE_HOME': str(tmp_path / 'cache'),
                                  'XDG_DATA_HOME': str(tmp_path / 'datos'),
                                  'INGETRAZO_AI_REGISTRY': str(tmp_path / 'registro_ai.json')},
                             capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
