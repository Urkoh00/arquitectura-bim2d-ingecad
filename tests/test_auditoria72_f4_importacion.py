# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba propuestas y acciones de Arquitectura con IngeTrazo real.
import pytest

from tests.modelos_auditoria72_f4 import contrato, ejecutar


@pytest.mark.parametrize(
    "modo",
    ["importar_roto", "importar_ausente", "importar_cancelar", "importar_valido"],
)
def test_importacion_controlada_informa_y_registra_sin_alteraciones(tmp_path, modo):
    ejecutar(tmp_path, modo, [contrato()])
