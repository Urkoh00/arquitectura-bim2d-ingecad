# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las órdenes heredadas sin terminar se retiraron: ni orden, ni ayuda, ni menú.
"""La v1.49.27 elimina las consultas heredadas que no hacían nada en el dibujo."""
import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)

RETIRADAS = ("ARMARIO", "ELEMENTOS", "HIPERVINCULO", "URL", "LISTATEXTOS", "SELATRIB")


@pytest.mark.parametrize("orden", RETIRADAS)
def test_orden_retirada(plugin, orden):  # noqa: F811
    from tests.aceptacion_planos2d import modulo
    for nombre in (orden, "-" + orden):
        assert nombre not in plugin.commands and nombre not in plugin.tools
    assert orden not in [o for _t, filas in modulo("ayuda").SECCIONES for f in filas for o in f[0]]


def test_el_armario_bim_sigue_disponible(plugin):  # noqa: F811
    assert "ARMARIOBIM" in plugin.tools
