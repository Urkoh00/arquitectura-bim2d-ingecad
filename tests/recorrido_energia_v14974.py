# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ejecuta el recorrido energético de seis plantas con fecha límite externa.
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(RAIZ)]

from core import native
from core.document import Document
from core.plugins import load_plugin
from core.version import __version__ as version_anfitrion

from tests.test_v14974_ifc_energia import comprobar_modelo

if __name__ == '__main__':
    assert version_anfitrion == '0.8.3'
    assert (native.library() is not None) == (os.environ['INGECAD_NATIVE'] == '1')
    cargado = load_plugin(RAIZ / 'arquitectura_ingecad', bundled=False)
    assert cargado.available, cargado.reason
    comprobar_modelo(cargado.spec, Document.load(Path(sys.argv[1])), Path(sys.argv[2]))
    (Path(sys.argv[2]) / 'resultado.json').write_text(
        json.dumps({'terminado': True, 'anfitrion': version_anfitrion,
                    'nativo': native.library() is not None}) + '\n', encoding='utf-8',
    )
