# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 006: en muros curvos de barrido amplio, el espejo de una carpintería
se decide contra la TANGENTE LOCAL del muro, no contra la cuerda (`host.u`), que
puede ir en sentido contrario cerca de los extremos sin que haya espejo real."""
from arquitectura_ingecad.geom.junctions import Wall
from arquitectura_ingecad import wall_network


def _muro_curvo():
    # bulge 2.0 -> barrido ~254 grados (>180): la tangente gira respecto a la cuerda
    return Wall(id="w", a=(0.0, 0.0), b=(10.0, 0.0), thickness=0.3, bulge=2.0)


def _estacion_contra_cuerda(w):
    for k in range(1, 40):
        s = w.length * k / 40.0
        tx, ty = w.tangent(s)
        if tx * w.u[0] + ty * w.u[1] < 0:
            return s
    raise AssertionError("no hay estación con tangente contraria a la cuerda")


def test_portadora_segun_tangente_no_se_considera_espejada():
    w = _muro_curvo()
    s = _estacion_contra_cuerda(w)
    p0 = w.point(s, 0.0)
    p1 = w.point(min(s + 0.5, w.length), 0.0)      # avanza con s: sentido de la tangente
    # no espejada (sigue la tangente local), aunque vaya contra la cuerda
    assert wall_network._hueco_espejado(w, s, [p0, p1]) is False
    # en sentido inverso sí es espejo
    assert wall_network._hueco_espejado(w, s, [p1, p0]) is True
