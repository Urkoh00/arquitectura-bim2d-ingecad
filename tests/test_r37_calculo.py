# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta unidades ELU/ELS, rechazos y selección mínima con valores SI.
import math

import pytest

from arquitectura_ingecad import estructura_calculo as calculo
from arquitectura_ingecad import estructura_catalogo as catalogo


def test_par_c24_con_resultados_conocidos_en_si_y_limite_l300():
    resultado = calculo.verificar(catalogo.obtener("C24 80x180"), 3, 0.6, 0.6, 0.8, 0)
    assert resultado["G"] == pytest.approx(0.430632)
    assert resultado["Q"] == pytest.approx(0.48)
    assert resultado["M_Ed"] == pytest.approx(1.46402235)
    assert resultado["sigma"] == pytest.approx(3.388940625)
    assert resultado["flecha"] == pytest.approx(2.2456794507575752)
    assert resultado["flecha_limite"] == 10
    assert resultado["fd"] == 14.77
    assert resultado["estado"] == "OK"
    assert "no es verificación DB-SE completa" in resultado["alcance"]


def test_flecha_puede_no_cumplir_aunque_la_flexion_cumpla():
    perfil = catalogo.obtener("C24 60x120")
    resultado = calculo.verificar(perfil, 3.5, 0.6, 0.6, 0.8, 0)
    assert resultado["cumple_elu"] is True
    assert resultado["cumple_els"] is False
    assert resultado["estado"] == "NO CUMPLE"
    mayor = calculo.verificar(catalogo.obtener("GL24h 100x240"), 3.5, 0.6, 0.6, 0.8, 0)
    assert mayor["estado"] == "OK"


def test_viento_descendente_gobierna_y_se_recalcula_cada_accion():
    perfil = catalogo.obtener("C24 80x180")
    referencia = calculo.verificar(perfil, 3, 0.6, 0.6, 0.8, 1.2)
    assert referencia["Q"] == pytest.approx(0.72)
    mas_nieve = calculo.verificar(perfil, 3, 0.6, 0.6, 2, 1.2)
    assert mas_nieve["sigma"] > referencia["sigma"]
    assert mas_nieve["flecha"] > referencia["flecha"]
    mas_luz = calculo.verificar(perfil, 6, 0.6, 0.6, 0.8, 1.2)
    assert mas_luz["sigma"] == pytest.approx(4 * referencia["sigma"])
    assert mas_luz["flecha"] == pytest.approx(16 * referencia["flecha"])


def test_limite_l400_no_cambia_la_respuesta_elastica():
    argumentos = (catalogo.obtener("C24 80x180"), 3, 0.6, 0.6, 0.8, 0)
    habitual = calculo.verificar(*argumentos, relacion=300)
    estricto = calculo.verificar(*argumentos, relacion=400)
    assert estricto["flecha"] == habitual["flecha"]
    assert estricto["flecha_limite"] == 7.5


@pytest.mark.parametrize("material", ["madera", "acero"])
def test_propuesta_minima_revisa_todos_los_perfiles_menores_y_su_peso(material):
    propuesta = calculo.proponer(material, 4, 0.6, 0.6, 0.8, 0)
    elegido = propuesta["perfil"]
    assert elegido["material"] == material
    assert propuesta["resultado"]["estado"] == "OK"
    assert propuesta["resultado"]["G"] == pytest.approx(
        0.36 + elegido["peso"] * 0.00981
    )
    candidatos = [
        perfil for perfil in catalogo.catalogo() if perfil["material"] == material
    ]

    def orden(perfil):
        return (perfil["area"], perfil["peso"], perfil["code"])

    for perfil in candidatos:
        if orden(perfil) < orden(elegido):
            assert (
                calculo.verificar(perfil, 4, 0.6, 0.6, 0.8, 0)["estado"] == "NO CUMPLE"
            )


def test_propuesta_no_fuerza_un_perfil_que_no_cumple():
    assert calculo.proponer("madera", 50, 3, 8, 5, 0) is None


@pytest.mark.parametrize("indice", range(6))
@pytest.mark.parametrize("valor", [True, math.nan, math.inf, -1])
def test_rechaza_entradas_invalidas_antes_de_dar_un_estado(indice, valor):
    argumentos = [3, 0.6, 0.6, 0.8, 0.0, 300]
    argumentos[indice] = valor
    with pytest.raises(ValueError):
        calculo.verificar(catalogo.obtener("C24 80x180"), *argumentos)


def test_carga_variable_cero_admitida_y_luz_cero_rechazada():
    perfil = catalogo.obtener("C24 80x180")
    assert calculo.verificar(perfil, 3, 0.6, 0, 0, 0)["G"] > 0
    with pytest.raises(ValueError, match="Luz"):
        calculo.verificar(perfil, 0, 0.6, 0.6, 0.8, 0)


def test_paquete_usa_todas_las_densidades_sin_inferirlas_del_nombre():
    capas = [
        {"material": "hoja", "thickness": 0.02},
        {"material": "aislante", "thickness": 0.1},
    ]
    biblioteca = {
        "materiales": {"hoja": {"densidad": 500}, "aislante": {"densidad": 30}}
    }
    assert calculo.peso_paquete(capas, biblioteca) == pytest.approx(0.12753)
    assert calculo.peso_paquete(capas, biblioteca, 1.25) == pytest.approx(0.1594125)
    biblioteca["materiales"]["hoja"]["densidad"] = None
    with pytest.raises(ValueError, match="Densidad"):
        calculo.peso_paquete(capas, biblioteca)


@pytest.mark.parametrize("biblioteca", [None, {}, {"materiales": {}}])
def test_materiales_ausentes_no_se_convierten_en_peso_cero(biblioteca):
    with pytest.raises(ValueError, match="SIN DATOS"):
        calculo.peso_paquete([{"material": "hoja", "thickness": 0.02}], biblioteca)
    with pytest.raises(ValueError, match="SIN DATOS"):
        calculo.peso_paquete([], {"materiales": {}})


def test_limites_numericos_no_devuelven_cumplimiento_ni_excepciones_aritmeticas():
    perfil = catalogo.obtener("C24 80x180")
    with pytest.raises(ValueError, match="intervalo numérico"):
        calculo.verificar(perfil, 1e200, 0.6, 0.6, 0.8, 0)
    perfil["E"] = 1e-300
    perfil["Iy"] = 1e-300
    with pytest.raises(ValueError, match="intervalo numérico"):
        calculo.verificar(perfil, 3, 0.6, 0.6, 0.8, 0)
