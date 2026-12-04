# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba propuestas y acciones de Arquitectura con IngeTrazo real.
import pytest

from tests.modelos_auditoria72_f4 import contrato, ejecutar


@pytest.mark.parametrize("cantidad", [0, 1, 2])
def test_panel_exporta_sin_seleccion_solo_un_modelo_editable(tmp_path, cantidad):
    ejecutar(tmp_path, "panel_vacio", [contrato() for _ in range(cantidad)])


def test_panel_exporta_el_modelo_del_elemento_seleccionado(tmp_path):
    ejecutar(tmp_path, "panel_seleccion", [contrato(), contrato()])
