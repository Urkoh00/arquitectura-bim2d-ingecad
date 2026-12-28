# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: todos los botones de opciones deben producir el mismo efecto que su respuesta escrita.
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from arquitectura_ingecad import anfitrion
from core.i18n.keywords import shown_options


@pytest.mark.parametrize('aviso, respuestas', [
    ('Vista [cOtas=No/Obsoletas=Sí/Actualizar/Alcance]:',
     ('cOtas', 'Obsoletas', 'Actualizar', 'Alcance')),
    ('Datos [Radón/Rayo/Ruido/Agua caliente/Aparcamiento/Fotovoltaica/Fachadas]:',
     ('Radón', 'Rayo', 'Ruido', 'Agua', 'Aparcamiento', 'Fotovoltaica', 'Fachadas')),
    ('Tipo [#1 PYL 78/48/#2 Alicante/Alacant/#3 Sí]:', ('#1', '#2', '#3')),
    ('Muro [F5/Espesor/Altura]:', ('F5', 'Espesor', 'Altura')),
])
def test_opciones_unicas_sin_partir_etiquetas(aviso, respuestas):
    mostrado, equivalencias = anfitrion.preparar_opciones(aviso)
    botones = shown_options(mostrado)[1]
    claves = [clave for _etiqueta, clave in botones]
    assert len(claves) == len(set(claves)) == len(respuestas)
    assert tuple(equivalencias[clave] for clave in claves) == respuestas
    if 'PYL' in aviso:
        assert '78∕48' in botones[0][0]
        assert 'Alicante∕Alacant' in botones[1][0]


def test_botones_y_palabras_en_ventana_real(tmp_path):
    salida = tmp_path / 'opciones.json'
    proceso = subprocess.run(
        [sys.executable, '-I', '-X', 'utf8', str(Path(__file__).with_name('ventana_opciones_v14973.py')),
         '--salida', str(salida)],
        env=dict(os.environ, QT_QPA_PLATFORM='offscreen'),
        capture_output=True, text=True, encoding='utf-8', timeout=1200, check=False,
    )
    assert salida.is_file(), proceso.stdout[-2000:] + proceso.stderr[-2000:]
    informe = json.loads(salida.read_text(encoding='utf-8'))
    assert len(informe['casos']) > 271
    assert any(c['ruta'] for c in informe['casos']), 'Falta recorrer los avisos siguientes al inicial'
    assert not informe['fallos'], informe['fallos'][:20]
    assert proceso.returncode == 0, proceso.stderr[-2000:]
