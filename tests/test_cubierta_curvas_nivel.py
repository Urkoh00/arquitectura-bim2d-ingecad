# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: curvas de nivel de la cubierta con equidistancia elegible, sobre el
#   caso de referencia del manual (80 m², 32 %): cada faldón va de cota 0 (alero)
#   a 1,28 (cumbrera); a 0,20 m salen 6 curvas por faldón.
import math
import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


def _modelo(plugin, pendiente=0.32):
    sesion = Session(plugin)
    cubiertas = modulo(plugin, "cubiertas")
    exterior = [(0.0, 0.0), (10.0, 0.0), (10.0, 8.0), (0.0, 8.0)]
    modelo = cubiertas.crear_fuente(exterior, nivel_id="n", origen=(0.0, 0.0),
                                    desfase=0.0, pendiente=pendiente)
    return cubiertas.resolver(modelo)


def test_curvas_nivel_equidistancia_020(plugin):
    rep = modulo(plugin, "cubiertas_representacion")
    cubiertas = modulo(plugin, "cubiertas")
    modelo = _modelo(plugin)
    paneles = rep.curvas_nivel(modelo, 0.20)
    assert len(paneles) == 4
    for panel in paneles:
        cotas = [round(c["cota"], 6) for c in panel["curvas"]]
        # Cota de 0 a 1,28: curvas internas en 0,20 … 1,20 → 6 niveles.
        assert cotas == pytest.approx([0.2, 0.4, 0.6, 0.8, 1.0, 1.2], abs=1e-6)
        plano = next(f["plane"] for f in modelo["solution"]["facets"]
                     if f["id"] == panel["faldon_id"])
        for curva in panel["curvas"]:
            assert curva["segmentos"], "cada cota debe cortar el faldón"
            for segmento in curva["segmentos"]:
                for (x, y, z) in segmento:
                    assert z == pytest.approx(curva["cota"], abs=1e-9)
                    assert cubiertas.cota(plano, (x, y)) == pytest.approx(curva["cota"], abs=1e-6)


def test_equidistancia_mayor_menos_curvas(plugin):
    rep = modulo(plugin, "cubiertas_representacion")
    modelo = _modelo(plugin)
    paneles = rep.curvas_nivel(modelo, 0.40)
    for panel in paneles:
        cotas = [round(c["cota"], 6) for c in panel["curvas"]]
        assert cotas == pytest.approx([0.4, 0.8, 1.2], abs=1e-6)


def test_equidistancia_invalida_se_rechaza(plugin):
    rep = modulo(plugin, "cubiertas_representacion")
    modelo = _modelo(plugin)
    with pytest.raises(ValueError):
        rep.curvas_nivel(modelo, 0.0)
