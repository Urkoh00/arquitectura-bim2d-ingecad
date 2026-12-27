# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las medidas de los muros se validan sin cargar Qt ni los anfitriones.
import builtins
import runpy
from pathlib import Path

import pytest


def test_espesores_y_paralelos_sin_interfaz_ni_anfitrion(monkeypatch):
    importar = builtins.__import__

    def solo_calculo(nombre, *argumentos, **opciones):
        if nombre.split('.')[0] in {'PySide6', 'core', 'tools', 'views'}:
            raise AssertionError('La validación pura no puede cargar ' + nombre)
        return importar(nombre, *argumentos, **opciones)

    monkeypatch.setattr(builtins, '__import__', solo_calculo)
    ruta = Path(__file__).resolve().parents[1] / 'arquitectura_ingecad/validacion_muros.py'
    modulo = runpy.run_path(str(ruta))
    assert modulo['read_thickness']('0,25') == (0.25, '')
    assert modulo['read_thickness']('3,4') is None
    valores = {'distancia': 0.1, 'numero': 2, 'thickness': 0.25, 'height': 3, 'base': 0}
    assert modulo['validar_muros_paralelos'](valores) == valores
    with pytest.raises(ValueError, match='finito'):
        modulo['validar_muros_paralelos']({**valores, 'base': float('nan')})
    with pytest.raises(ValueError, match='positivos'):
        modulo['validar_muros_paralelos']({**valores, 'height': 0})
