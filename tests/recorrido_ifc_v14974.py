# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ejecuta el recorrido IFC completo en un hijo con fecha límite controlada por Pytest.
import argparse
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(RAIZ)]

import core.document
from core import native
from core.plugins import load_plugin
from core.version import __version__ as version_anfitrion

from tests.test_v14974_ifc_por_orden import comprobar_modelo


def main():
    opciones = argparse.ArgumentParser()
    opciones.add_argument('--archivo', type=Path, required=True)
    opciones.add_argument('--salida', type=Path, required=True)
    datos = opciones.parse_args()
    assert Path(core.document.__file__).resolve().is_relative_to(
        Path(os.environ['INGECAD_SRC']).resolve(),
    )
    assert version_anfitrion == '0.8.3'
    assert (native.library() is not None) == (os.environ['INGECAD_NATIVE'] == '1')
    cargado = load_plugin(RAIZ / 'arquitectura_ingecad', bundled=False)
    assert cargado.available, cargado.reason
    documento = core.document.Document.load(datos.archivo)
    # Mismas validaciones que en los dos ejemplos, sin temporizador de volcado en el hijo.
    comprobar_modelo(cargado.spec, documento, datos.salida)
    informe = {'terminado': True, 'anfitrion': version_anfitrion,
               'nativo': native.library() is not None}
    (datos.salida / 'resultado.json').write_text(json.dumps(informe) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
