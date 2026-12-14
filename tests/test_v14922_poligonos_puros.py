# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la máscara interior conserva huecos, contacto y unión sin necesitar bibliotecas geométricas externas.
import math

import pytest

from arquitectura_ingecad.geom import polygon as P
from arquitectura_ingecad.geom.vistas_recintos import poligonos, recortar_segmento, contacto


def test_union_de_caras_solapadas_no_duplica_area():
    caras = [([(0, 0), (4, 0), (4, 2), (0, 2)], []),
             ([(2, 0), (6, 0), (6, 2), (2, 2)], [])]
    piezas = poligonos(caras, lambda anillo: anillo)
    assert sum(P.area(p) for p in piezas) == pytest.approx(12)
    assert sum(math.dist(a, b) for a, b, _etiqueta in P.boundary_edges(piezas)) == pytest.approx(16)


def test_recorte_con_hueco_conserva_dos_intervalos_y_borde_sin_costuras():
    caras = [([(0, 0), (6, 0), (6, 4), (0, 4)], [[(2, 1), (4, 1), (4, 3), (2, 3)]])]
    piezas = poligonos(caras, lambda anillo: anillo)
    assert sum(P.area(p) for p in piezas) == pytest.approx(20)
    assert list(recortar_segmento((0, 2), (6, 2), piezas)) == [((0, 2), (2, 2)), ((4, 2), (6, 2))]
    assert list(recortar_segmento((0, 0), (6, 0), piezas)) == [((0, 0), (6, 0))]


def test_contacto_incluye_pilar_en_borde_pero_no_un_objeto_alejado():
    recinto = [[(0, 0), (6, 0), (6, 4), (0, 4)]]
    pilar = [[(6, 1), (6.3, 1), (6.3, 1.3), (6, 1.3)]]
    fuera = [[(7, 1), (7.3, 1), (7.3, 1.3), (7, 1.3)]]
    assert P.overlap_area(recinto, pilar) == 0
    assert contacto(recinto, pilar)
    assert not contacto(recinto, fuera)
