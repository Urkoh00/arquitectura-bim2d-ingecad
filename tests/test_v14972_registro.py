# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la separación del registro conserva órdenes, menús, alias, perfiles y valores iniciales.
import json
from pathlib import Path

from scripts.inventario_ordenes import generar


def test_inventario_completo_identico_a_la_base():
    referencia = Path(__file__).resolve().parents[1] / 'docs/evidencias_v14972/base/inventario.json'
    assert generar() == json.loads(referencia.read_text())
