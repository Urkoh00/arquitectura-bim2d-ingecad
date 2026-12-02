# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 003: todos los patrones ofrecidos por TRAMA deben resolver a una
definición real (nombre ACAD válido o `user_def`), no a nombres inexistentes."""
from core import actions

import arquitectura


def test_cada_opcion_de_trama_resuelve_a_una_definicion():
    spec = arquitectura.TramaTool._SPEC
    assert set(spec) == set(arquitectura.TramaTool.PATTERNS)
    for opcion, (nombre, user) in spec.items():
        if user is not None:
            angulo, doble = user
            assert actions.user_pattern_definition(angulo, 1.0, doble), f"{opcion} user_def vacío"
        else:
            assert nombre == "SOLID" or actions.pattern_definition(nombre), f"{opcion}->{nombre} inexistente"
