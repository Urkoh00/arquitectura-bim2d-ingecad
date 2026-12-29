# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba la cadena arqbim, IGZ y arqcambios con ambos anfitriones reales.
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from core.commands import History
from core.document import Document

from arquitectura_ingecad import architectural, expediente, roundtrip
from tests import (
    test_ingecad_integration,
    test_v14973_ejemplos,
    test_v14974_persistencia,
)

plugin = test_ingecad_integration.plugin
ejemplos = test_v14973_ejemplos.ejemplos
edificio_seis_plantas = test_v14974_persistencia.edificio_seis_plantas


@pytest.mark.parametrize('nombre', [
    'vivienda_sencilla', 'edificio_dbhr',
    pytest.param('edificio_seis_plantas', marks=pytest.mark.lenta),
])
def test_identidad_y_propiedades_tras_igz_y_propuesta(plugin, ejemplos, request, tmp_path, nombre):
    fuente = (request.getfixturevalue('edificio_seis_plantas')
              if nombre == 'edificio_seis_plantas' else ejemplos[0] / (nombre + '.dxf'))
    documento = Document.load(fuente)
    historial = History(documento)
    mensajes = []
    ctx = SimpleNamespace(document=documento, echo=mensajes.append, host=None, services=None,
                          execute=historial.execute, sin_dialogos=True)
    antes = expediente.huella(documento.doc)
    ruta = tmp_path / 'modelo.arqbim'
    contrato = plugin.commands['EXPORTARBIM'](ctx, str(ruta))
    assert contrato is not None, mensajes
    assert expediente.huella(documento.doc) == antes
    script = Path(__file__).with_name('recorrido_ingetrazo_v14974.py')
    proceso = subprocess.run(
        [sys.executable, '-X', 'utf8', '-I', str(script), str(ruta)],
        capture_output=True, text=True, encoding='utf-8', timeout=180, env=dict(os.environ),
        check=False,
    )
    assert proceso.returncode == 0, proceso.stdout[-1000:] + proceso.stderr[-5000:]
    resumen = json.loads(ruta.with_suffix('.recorrido.json').read_text(encoding='utf-8'))
    assert resumen['elementos'] == len(contrato['elements']) and resumen['deshacer_rehacer']
    cambios, conflictos = roundtrip.leer_cambios(ruta.with_suffix('.arqcambios'), documento.doc)
    assert not conflictos
    roundtrip.accept(ctx, cambios)
    ident = cambios['changes'][0]['id']
    muro = next(e for e in documento.doc.modelspace()
                if (architectural.metadata(e) or {}).get('id') == ident)
    assert architectural.metadata(muro)['material'] == 'Material de prueba de intercambio'
    despues = expediente.huella(documento.doc)
    assert despues != antes
    historial.undo()
    assert expediente.huella(documento.doc) == antes
    historial.redo()
    assert expediente.huella(documento.doc) == despues
