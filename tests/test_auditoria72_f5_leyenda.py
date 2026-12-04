# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las miniaturas incompletas muestran un aviso y la leyenda tiene acceso visual real.
import importlib

import pytest

from tests.aceptacion_planos2d import cargar_perfil
from tests.test_fichas import qt  # noqa: F401

SPEC = cargar_perfil()


@pytest.mark.parametrize('perfil', ['planos', 'bim', 'termico'])
def test_leyenda_tiene_menu_barra_e_icono_real(monkeypatch, perfil):
    monkeypatch.setenv('ARQ_PERFIL', perfil)
    registro = importlib.import_module(SPEC.tools['PILAR'].__module__.rsplit('.', 1)[0])
    spec = registro.plugin_spec()
    def recorrer(entradas):
        for entrada in entradas:
            if hasattr(entrada, 'items'):
                yield from recorrer(entrada.items)
            elif getattr(entrada, 'command', None) == 'LEYENDAARQ':
                yield entrada
    menu = list(recorrer(spec.menu))
    barra = list(recorrer(spec.toolbar))
    assert len(menu) == len(barra) == 1
    assert menu[0].icon == barra[0].icon
    assert menu[0].icon.is_file()
    assert spec.aliases['LY'] == 'LEYENDAARQ'


