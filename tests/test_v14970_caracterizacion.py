# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: conserva las salidas capturadas en la v1.49.69 antes de dividir las cinco funciones más complejas.
import json
from pathlib import Path

import pytest

from scripts.medir_rendimiento import huella
from tests.escenario_caracterizacion_v14970 import CARACTERIZADORES

REFERENCIAS = Path(__file__).parent / 'referencias_v14970' / 'funciones.json'


@pytest.mark.parametrize('nombre', tuple(CARACTERIZADORES))
def test_salida_igual_a_la_base_antes_de_refactorizar(nombre):
    referencia = json.loads(REFERENCIAS.read_text())
    assert huella(CARACTERIZADORES[nombre]()) == referencia['huellas'][nombre]
