# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: M2 — al dibujar/cerrar un muro, el punto engancha al EXTREMO DEL EJE
#   del muro más próximo (no a la esquina de cara), dentro de una tolerancia.
import math

import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


def _muro(plugin, a=(0.0, 0.0), b=(5.0, 0.0), t=0.3):
    sesion = Session(plugin)
    v10 = modulo(plugin, "architectural_v10")
    tx = modulo(plugin, "transactions")
    ctx = sesion.tool("MURO").ctx
    tx.apply_architectural_change(ctx, v10.create_wall(a, b, t, 2.7, reference="eje"))
    return sesion


def test_engancha_al_extremo_de_eje_proximo(plugin):
    sesion = _muro(plugin)
    t = sesion.tool("MURO")
    # Un clic a 1,4 cm del extremo (5,0) debe engancharse exactamente al eje.
    p = t._snap_axis_endpoint((5.01, 0.01))
    assert p == pytest.approx((5.0, 0.0))


def test_no_engancha_si_esta_lejos(plugin):
    sesion = _muro(plugin)
    t = sesion.tool("MURO")
    lejos = (2.5, 2.0)
    assert t._snap_axis_endpoint(lejos) == pytest.approx(lejos)


def test_engancha_al_inicio_de_la_cadena(plugin):
    # Sin muros previos: cerrar sobre el punto de inicio de la cadena en curso.
    sesion = Session(plugin)
    t = sesion.tool("MURO")
    t.startpoint = (3.0, 1.0)
    assert t._snap_axis_endpoint((3.004, 0.998)) == pytest.approx((3.0, 1.0))


def test_el_primer_punto_del_muro_se_engancha(plugin):
    sesion = _muro(plugin)
    t = sesion.tool("MURO")
    t.on_point((4.99, 0.012))   # primer punto cerca del extremo del muro existente
    assert t.startpoint == pytest.approx((5.0, 0.0))


def test_punto_none_no_rompe(plugin):
    sesion = _muro(plugin)
    t = sesion.tool("MURO")
    assert t._snap_axis_endpoint(None) is None
