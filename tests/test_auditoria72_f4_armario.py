# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba propuestas y acciones de Arquitectura con IngeTrazo real.
import pytest

from tests.modelos_auditoria72_f4 import contrato, ejecutar


@pytest.mark.parametrize("modo", ["adosado", "tabique", "nicho"])
def test_familia_pendiente_conserva_geometria_datos_y_deshacer(tmp_path, modo):
    ejecutar(tmp_path, "pendiente", [contrato(modo)])
