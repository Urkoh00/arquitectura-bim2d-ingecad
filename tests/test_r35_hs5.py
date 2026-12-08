# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba todas las filas y saltos de diámetro con datos oficiales independientes.
import math

import pytest

from arquitectura_ingecad import pluviales_hs5 as HS


@pytest.mark.parametrize(
    "pendiente,capacidades",
    [
        (0.5, [35, 60, 90, 185, 335]),
        (1, [45, 80, 125, 260, 475]),
        (2, [65, 115, 175, 370, 670]),
        (4, [95, 165, 255, 520, 930]),
    ],
)
def test_tabla_47_fronteras_y_siguiente_diametro(pendiente, capacidades):
    diametros = [100, 125, 150, 200, 250]
    for indice, capacidad in enumerate(capacidades):
        assert HS.canalon(capacidad, 100, pendiente)["diametro_mm"] == diametros[indice]
        siguiente = math.nextafter(float(capacidad), math.inf)
        if indice < 4:
            assert (
                HS.canalon(siguiente, 100, pendiente)["diametro_mm"]
                == diametros[indice + 1]
            )
        else:
            with pytest.raises(ValueError, match="superada"):
                HS.canalon(siguiente, 100, pendiente)


@pytest.mark.parametrize(
    "area,dn,siguiente",
    [
        (65, 50, 63),
        (113, 63, 75),
        (177, 75, 90),
        (318, 90, 110),
        (580, 110, 125),
        (805, 125, 160),
        (1544, 160, 200),
        (2700, 200, None),
    ],
)
def test_tabla_48_sin_saturar_ni_adivinar(area, dn, siguiente):
    assert HS.bajante(area, 100) == dn
    valor = math.nextafter(float(area), math.inf)
    if siguiente is None:
        with pytest.raises(ValueError, match="superada"):
            HS.bajante(valor, 100)
    else:
        assert HS.bajante(valor, 100) == siguiente


def test_rectangular_equivale_a_area_semicircular_mas_diez_por_ciento():
    semi = HS.canalon(80, 100, 0.5)
    rect = HS.canalon(80, 100, 0.5, "rectangular")
    assert rect["ancho_m"] * rect["calado_m"] == pytest.approx(
        1.1 * semi["area_paso_m2"]
    )
    assert rect["diametro_mm"] == semi["diametro_mm"] == 150


def test_intensidad_y_pendientes_intermedias_sin_formula_empirica():
    assert HS.superficie_corregida(100, 130) == 130
    assert HS.canalon(100, 100, 0.75)["columna_pct"] == 0.5
    with pytest.raises(ValueError):
        HS.canalon(10, 100, 0.49)


@pytest.mark.parametrize(
    "area,numero", [(99, 2), (100, 3), (199, 3), (200, 4), (499, 4), (500, 4), (601, 5)]
)
def test_numero_minimo_de_sumideros_tabla46(area, numero):
    assert HS.minimo_sumideros(area) == numero
