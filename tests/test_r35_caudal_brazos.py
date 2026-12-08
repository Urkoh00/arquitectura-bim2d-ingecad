# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cada brazo declara su tributaria real sin duplicar la del colector.
import pytest

from arquitectura_ingecad import cubiertas_pluviales as P
from arquitectura_ingecad import cubiertas_pluviales_cad as CAD
from tests.test_r35_tributarias import modelo


@pytest.mark.parametrize("numero,area", [(1, 48.0), (4, 84.0)])
def test_superficies_por_brazo_y_pset_cubren_una_sola_vez_la_cubierta(numero, area):
    fuente = modelo(numero)
    brazos = [p for p in P.generar(fuente) if p["role"] == "canalon"]
    assert sum(p["area"] for p in brazos) == pytest.approx(area)
    elementos = CAD.elementos(fuente, {"name": "Planta de ensayo", "elevation": 0.0})
    juegos = [
        e["psets"]["ARQ_Pluviales"]
        for e in elementos
        if e["params"]["role"] == "canalon"
    ]
    assert sum(p["SuperficieTributaria"] for p in juegos) == pytest.approx(area)
    assert sum(p["SuperficieCorregida"] for p in juegos) == pytest.approx(area)
