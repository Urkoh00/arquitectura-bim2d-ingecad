# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el reparto mínimo usa capacidades tabuladas sin extrapolar pendientes.
import math

import pytest

from arquitectura_ingecad import pluviales_hs5 as hs


@pytest.mark.parametrize('pendiente', hs.PENDIENTES)
@pytest.mark.parametrize('seccion', ['semicircular', 'rectangular'])
def test_reparto_minimo_cubre_area_sin_diametros_inventados(pendiente, seccion):
    area = 10001.0
    intensidad = 130.0
    numero, diametro, parte = hs.proponer_reparto(area, intensidad, pendiente, seccion)
    columna = hs.columna_pendiente(pendiente)
    limite = min(hs.CANALONES[-1][1][columna], hs.BAJANTES[-1][1])
    assert numero == math.ceil(hs.superficie_corregida(area, intensidad) / limite)
    assert parte * numero == pytest.approx(area)
    assert diametro == hs.bajante(parte, intensidad)
    assert diametro in dict(hs.BAJANTES)
    assert hs.canalon(parte, intensidad, pendiente, seccion)['diametro_mm'] in dict(hs.CANALONES)
    capacidad = dict(hs.BAJANTES)[diametro]
    assert numero * capacidad >= hs.superficie_corregida(area, intensidad)
    assert (numero - 1) * limite < hs.superficie_corregida(area, intensidad)


def test_area_que_cabe_no_cambia_y_limite_exacto_no_agrega_bajante():
    assert hs.proponer_reparto(335, 100, 0.5) == (1, hs.bajante(335, 100), 335)
    assert hs.proponer_reparto(670, 100, 0.5)[0] == 2
    assert hs.proponer_reparto(670.000001, 100, 0.5)[0] == 3


@pytest.mark.parametrize('pendiente', [0.49, 0.1])
def test_pendiente_sin_tabla_se_rechaza_con_motivo(pendiente):
    with pytest.raises(ValueError, match='mínima tabulada 0,5'):
        hs.proponer_reparto(10000, 100, pendiente)
