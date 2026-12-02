# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las cotas dibujadas suman el nivel y el desfase, igual que el sólido.
import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


@pytest.mark.parametrize("elevacion", [7, -2])
def test_cota_de_cumbrera_en_coordenadas_del_edificio(plugin, elevacion):
    sesion = Session(plugin)
    cubiertas = modulo(plugin, "cubiertas")
    modelo = cubiertas.resolver(
        cubiertas.crear_fuente(
            [(0, 0), (10, 0), (10, 8), (0, 8)], nivel_id="nivel", pendiente=0.32, desfase=2.85
        )
    )
    dibujo = sesion.document.doc.modelspace()
    fuente = dibujo.add_lwpolyline([(0, 0), (10, 0), (10, 8), (0, 8)], close=True)
    modelo["representation"] = {
        "enabled": True,
        "curvas": False,
        "flechas": False,
        "nombres": False,
        "cotas": True,
    }
    creadas = modulo(plugin, "cubiertas_representacion_cad").dibujar(
        dibujo, fuente, modelo, elevacion
    )
    esperada = elevacion + 2.85 + 1.28
    assert len(creadas) == 1
    assert creadas[0].dxf.text == f"{esperada:+.2f}"
    assert sesion.meta(creadas[0])["cota"] == pytest.approx(esperada)
