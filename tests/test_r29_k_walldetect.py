# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las mejoras del detector se prueban de forma autónoma, sin cargar los anfitriones.
import os
from pathlib import Path
import shutil
import subprocess
import sys


def test_detector_con_los_casos_autonomos_del_autor(tmp_path):
    raiz = Path(__file__).resolve().parents[1]
    fuente = raiz / 'arquitectura_ingecad/vendor/walldetect.py'
    guion = tmp_path / 'test_walldetect_drafting.py'
    shutil.copy2(Path(__file__).with_name('walldetect_drafting_cases.py'), guion)
    entorno = dict(os.environ)
    for variable in ('INGECAD_SRC', 'INGETRAZO_SRC', 'PYTHONPATH', 'ARQ_PERFIL'):
        entorno.pop(variable, None)
    entorno.update(WALLDETECT_SOURCE=str(fuente), PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    proceso = subprocess.run([sys.executable, "-X", "utf8", '-I', '-m', 'pytest', '-q', str(guion),
                              '--confcutdir=' + str(tmp_path)],
                             cwd=tmp_path, env=entorno, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    assert '12 passed' in proceso.stdout
