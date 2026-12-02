# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 2 (mejora #6): CUBIERTAARQ anuncia su límite automático al empezar,
no cuando el algoritmo ya ha fallado."""
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session


def test_cubiertaarq_anuncia_el_limite_automatico_al_empezar(plugin):
    s = Session(plugin)
    s.tool('CUBIERTAARQ')
    texto = " ".join(s.out).lower()
    assert "patio" in texto
    assert "convexo" in texto
    assert "manual" in texto
