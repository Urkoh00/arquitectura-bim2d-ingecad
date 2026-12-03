# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el termo conserva su dibujo cilíndrico canónico y carece de ramas duplicadas inalcanzables.
import ast
import inspect
import math

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo

plugin = integracion.plugin


def test_termo_tiene_una_sola_rama_y_conserva_los_cuatro_trazos_canonicos(plugin):
    trazos = modulo(plugin, 'muebles_trazos')
    arbol = ast.parse(inspect.getsource(trazos.aparatos))
    condiciones = [
        nodo for nodo in ast.walk(arbol)
        if isinstance(nodo, ast.Compare) and isinstance(nodo.left, ast.Name)
        and nodo.left.id == 'tipo' and any(
            isinstance(valor, ast.Constant) and valor.value == 'termo'
            for valor in nodo.comparators
        )
    ]
    assert len(condiciones) == 1, 'Una segunda rama termo queda detrás del retorno de la primera'
    trazador = trazos.Trazador()
    trazos.aparatos(trazador, 'termo')
    resultado = trazador.trazos
    assert [len(t['points']) for t in resultado] == [16, 8, 2, 2]
    assert [t['closed'] for t in resultado] == [True, True, False, False]
    assert resultado[2]['points'] == [(0.4, 0), (0.4, 0.12)]
    assert resultado[3]['points'] == [(0.6, 0), (0.6, 0.12)]
    assert all(0 <= c <= 1 and math.isfinite(c) for t in resultado for p in t['points'] for c in p)
