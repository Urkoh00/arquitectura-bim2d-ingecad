# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 006 (sic 007): `_wrap` seguro ante no finitos y tangencias que
devuelven un único punto (no dos idénticos)."""
import math
import pytest

from arquitectura_ingecad.geom import curves


def test_wrap_rechaza_angulo_no_finito():
    for malo in (float('inf'), float('-inf')):
        with pytest.raises(ValueError):
            curves._wrap(malo)


def test_wrap_reduce_angulo_finito():
    assert math.isclose(abs(curves._wrap(3 * math.pi)), math.pi, abs_tol=1e-9)
    assert curves._wrap(0.0) == pytest.approx(0.0)
    assert curves._wrap(math.pi / 2) == pytest.approx(math.pi / 2)


def test_linea_tangente_a_circulo_un_solo_punto():
    pts = curves.intersect(("line", (-5.0, 1.0), (1.0, 0.0)), ("circle", (0.0, 0.0), 1.0))
    assert len(pts) == 1
    assert pts[0] == pytest.approx((0.0, 1.0))


def test_circulos_tangentes_un_solo_punto():
    pts = curves.intersect(("circle", (0.0, 0.0), 1.0), ("circle", (2.0, 0.0), 1.0))
    assert len(pts) == 1
    assert pts[0] == pytest.approx((1.0, 0.0))
