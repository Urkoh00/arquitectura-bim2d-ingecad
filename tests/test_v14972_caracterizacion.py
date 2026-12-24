# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: compara las auditorías y transformaciones con salidas guardadas antes de modificar el núcleo.
import json
from pathlib import Path

import pytest

from scripts.medir_rendimiento import huella
from tests.escenario_caracterizacion_v14972 import CARACTERIZADORES

REFERENCIA = Path(__file__).parent / 'referencias_v14972' / 'caracterizacion.json'


@pytest.mark.parametrize('nombre', tuple(CARACTERIZADORES))
def test_salidas_iguales_a_la_base_v14971(nombre):
    datos = json.loads(REFERENCIA.read_text())
    assert huella(CARACTERIZADORES[nombre]()) == datos['huellas'][nombre]
