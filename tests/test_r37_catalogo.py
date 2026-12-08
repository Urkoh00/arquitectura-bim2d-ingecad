# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta el catálogo de R37 y las propiedades analíticas de un rectángulo.
import math

import pytest

from arquitectura_ingecad import estructura_catalogo as catalogo


def test_catalogo_tiene_29_designaciones_sin_compartir_registros_mutables():
    perfiles = catalogo.catalogo()
    assert len(perfiles) == 29
    assert len({perfil["code"] for perfil in perfiles}) == 29
    assert sum(perfil["material"] == "madera" for perfil in perfiles) == 9
    assert sum(perfil["material"] == "acero" for perfil in perfiles) == 20
    perfiles[0]["fd"] = -1
    assert catalogo.obtener("C24 60x120")["fd"] == 14.77
    for perfil in catalogo.catalogo():
        catalogo.validar(perfil)


@pytest.mark.parametrize(
    "codigo,propiedades",
    [
        ("C24 60x120", (72, 3.6, 864, 144)),
        ("C24 80x140", (112, 5.6, 1829, 261.3)),
        ("C24 80x160", (128, 6.4, 2731, 341.3)),
        ("C24 80x180", (144, 7.2, 3888, 432)),
        ("C24 100x200", (200, 10, 6667, 666.7)),
        ("GL24h 100x240", (240, 11.5, 11520, 960)),
        ("GL24h 120x240", (288, 13.8, 13824, 1152)),
        ("GL24h 140x280", (392, 18.8, 25611, 1829.3)),
        ("GL24h 160x320", (512, 24.6, 43691, 2730.7)),
        ("IPE-120", (13.2, 10.4, 318, 53)),
        ("IPE-140", (16.4, 12.9, 541, 77.3)),
        ("IPE-160", (20.1, 15.8, 869, 108.7)),
        ("IPE-180", (23.9, 18.8, 1317, 146.3)),
        ("IPE-200", (28.5, 22.4, 1943, 194.3)),
        ("IPE-220", (33.4, 26.2, 2772, 252)),
        ("IPE-240", (39.1, 30.7, 3892, 324.3)),
        ("IPE-270", (45.9, 36.1, 5790, 428.9)),
        ("IPE-300", (53.8, 42.2, 8356, 557.1)),
        ("HEB-140", (43, 33.7, 1509, 215.6)),
        ("HEB-160", (54.3, 42.6, 2492, 311.5)),
        ("HEB-180", (65.3, 51.2, 3831, 425.7)),
        ("HEB-200", (78.1, 61.3, 5696, 569.6)),
        ("UPN-120", (17, 13.4, 364, 60.7)),
        ("UPN-160", (24, 18.8, 925, 115.6)),
        ("UPN-200", (32.2, 25.3, 1910, 191)),
        ("SHS-100x5", (18.7, 14.7, 279, 55.8)),
        ("SHS-120x5", (22.7, 17.8, 496, 82.7)),
        ("RHS-150x100x5", (23.7, 18.6, 740, 98.7)),
        ("RHS-200x100x6", (33.9, 26.6, 1780, 178)),
    ],
)
def test_cifras_de_cada_fila_del_encargo(codigo, propiedades):
    perfil = catalogo.obtener(codigo)
    assert tuple(perfil[clave] for clave in ("area", "peso", "Iy", "Wy")) == propiedades
    if codigo.startswith("C24"):
        assert (perfil["E"], perfil["fd"]) == (11000, 14.77)
    elif codigo.startswith("GL24h"):
        assert (perfil["E"], perfil["fd"]) == (11500, 15.36)
    else:
        assert (perfil["E"], perfil["fd"]) == (210000, 261.90)


def test_dimensiones_reales_y_eje_fuerte_del_tubo_rectangular():
    assert (catalogo.obtener("IPE-120")["b"], catalogo.obtener("IPE-120")["h"]) == (
        0.064,
        0.120,
    )
    perfil = catalogo.obtener("RHS-150x100x5")
    assert (perfil["b"], perfil["h"], perfil["espesor"]) == (0.100, 0.150, 0.005)
    # El área de un tubo no es el área de su rectángulo envolvente.
    assert perfil["area"] != perfil["b"] * perfil["h"] * 1e4


def test_rectangulo_a_medida_conversion_independiente_desde_milimetros():
    perfil = catalogo.rectangular(0.08, 0.18, "C24", 500)
    assert perfil["area"] == pytest.approx(144)
    assert perfil["peso"] == pytest.approx(7.2)
    assert perfil["Iy"] == pytest.approx(80 * 180**3 / 12 / 1e4)
    assert perfil["Wy"] == pytest.approx(80 * 180**2 / 6 / 1e3)
    assert (perfil["E"], perfil["fd"]) == (11000, 14.77)
    # Una pequeña variación geométrica sigue siendo una sección distinta.
    distinta = catalogo.rectangular(0.08000000001, 0.18, "C24", 500)
    assert distinta["area"] != perfil["area"]


@pytest.mark.parametrize("valor", [True, None, "0.1", 0, -1, math.inf, math.nan])
def test_medidas_y_densidad_invalidas_no_crean_secciones(valor):
    with pytest.raises(ValueError):
        catalogo.rectangular(valor, 0.18, "C24", 500)
    with pytest.raises(ValueError):
        catalogo.rectangular(0.08, valor, "C24", 500)
    with pytest.raises(ValueError):
        catalogo.rectangular(0.08, 0.18, "C24", valor)


def test_no_se_asigna_resistencia_a_un_material_o_codigo_desconocido():
    with pytest.raises(ValueError, match="Clase resistente"):
        catalogo.rectangular(0.08, 0.18, "madera", 500)
    with pytest.raises(ValueError, match="no incluido"):
        catalogo.obtener("IPE-121")


def test_seccion_desmesurada_se_rechaza_sin_conservar_propiedades_infinitas():
    with pytest.raises(ValueError, match="finito"):
        catalogo.rectangular(1e200, 1e200, "C24", 500)
