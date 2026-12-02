# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las pendientes tienen una unidad explícita y nunca se infiere por su magnitud.
import math

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo


@pytest.mark.parametrize(
    "texto,esperado",
    [
        ("32%", 0.32),
        ("32", 0.32),
        ("0,32", 0.0032),
        ("0,32 m/m", 0.32),
        ("18°", math.tan(math.radians(18))),
        ("0%", 0),
        ("125%", 1.25),
    ],
)
def test_sufijo_y_numero_sin_sufijo(texto, esperado):
    cargar_perfil()
    assert modulo("pendientes").leer(texto) == pytest.approx(esperado)


@pytest.mark.parametrize("texto", ["90°", "-3%", "nan", "inf", "3mm", "", "32/100"])
def test_entrada_invalida_no_se_adivina(texto):
    cargar_perfil()
    with pytest.raises(ValueError):
        modulo("pendientes").leer(texto)


def test_pregunta_de_texto_comparte_la_conversion_y_muestra_el_sufijo():
    cargar_perfil()
    campo = modulo("linea_campos").Campo("pendiente", "Pendiente", "pendiente")
    assert campo.leer("32") == pytest.approx(0.32)
    assert campo.mostrar(0.32) == "32%"


def test_grados_y_porcentaje_resuelven_el_mismo_caso_analitico():
    cargar_perfil()
    cubiertas = modulo("cubiertas")
    ficha = modulo("cubiertas_ficha")
    modelo = cubiertas.crear_fuente([(0, 0), (10, 0), (10, 8), (0, 8)], nivel_id="nivel")
    lista, datos = ficha.campos(modelo, {"levels": [{"id": "nivel", "name": "Planta"}]})
    assert next(c for c in lista if c.clave == "pendiente_unica").tipo == "pendiente"
    porcentaje = cubiertas.resolver(
        ficha.aplicar_campos(modelo, {**datos, "pendiente_unica": "32"})
    )
    grados = repr(math.degrees(math.atan(0.32))) + "°"
    angular = cubiertas.resolver(ficha.aplicar_campos(modelo, {**datos, "pendiente_unica": grados}))
    assert cubiertas.medir(porcentaje)["area_faldones"] == pytest.approx(80 * math.hypot(1, 0.32))
    assert cubiertas.medir(angular)["area_faldones"] == pytest.approx(
        cubiertas.medir(porcentaje)["area_faldones"]
    )
