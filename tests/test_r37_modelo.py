# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta cargas del modelo, reacciones y propuesta sin alterar identidades.
import math
from copy import deepcopy

import pytest

from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_estructura as E
from arquitectura_ingecad import estructura_calculo as calculo
from arquitectura_ingecad import estructura_catalogo as catalogo
from arquitectura_ingecad import estructura_modelo as modelo_estructural
from arquitectura_ingecad import estructura_secciones as secciones
from arquitectura_ingecad.geom.soldadura import Soldador
from tests.test_r34_estructura_geometria import caso
from tests.test_soldadura_lejos_del_origen import _cerrado


def modelo(numero=1):
    fuente = caso(numero)
    fuente["layers"] = [
        {
            "id": "capa-ensayo",
            "material": "paquete",
            "thickness": fuente["thickness"]["value"],
        }
    ]
    fuente["structure"]["verification"] = modelo_estructural.configuracion(fuente)
    fuente["structure"]["verification"].update(snow=0.8, densities={"paquete": 300.0})
    for perfil in fuente["structure"]["profiles"].values():
        perfil["resistance_class"] = "C24"
    return C.resolver(fuente)


def test_reaccion_central_no_se_sustituye_por_carga_uniforme():
    perfil = catalogo.obtener("C24 80x180")
    resultado = calculo.verificar_acciones(perfil, 4, 0, 0, [(2, 10, 0)])
    assert resultado["M_Ed"] == pytest.approx(13.5)
    flecha_si = 10000 * 4**3 / (48 * 11e9 * 3888e-8) * 1000
    assert resultado["flecha"] == pytest.approx(flecha_si)
    respuesta = calculo.respuesta_biapoyada(4, 0, [(1, 10)])
    assert respuesta["reaccion_a"] == 7.5
    assert respuesta["reaccion_b"] == 2.5
    assert respuesta["momento"] == 7.5
    assert respuesta["flecha_ei"] == pytest.approx(10 * 15**1.5 / (36 * math.sqrt(3)))


def test_carga_triangular_conserva_resultante_y_no_usa_la_media_para_el_momento():
    respuesta = calculo.respuesta_biapoyada(4, 0, [], gradiente=3)
    assert (respuesta["reaccion_a"], respuesta["reaccion_b"]) == (8, 16)
    assert respuesta["momento"] == pytest.approx(12 * 4**2 / (9 * math.sqrt(3)))
    invertida = calculo.respuesta_biapoyada(4, 12, [], gradiente=-3)
    assert invertida["momento"] == pytest.approx(respuesta["momento"])
    assert invertida["flecha_ei"] == pytest.approx(respuesta["flecha_ei"])
    assert invertida["reaccion_a"] == respuesta["reaccion_b"]


def test_par_salva_todo_su_eje_y_las_correas_no_son_apoyos():
    fuente = modelo()
    antes = deepcopy(fuente)
    resultado = modelo_estructural.verificar(fuente)
    grupos = {f["papel"]: f for f in resultado["grupos"]}
    assert grupos["par"]["luz_maxima"] == pytest.approx(3 * math.sqrt(1.25))
    assert grupos["par"]["luz_maxima"] > fuente["structure"]["spacing_d"]
    assert grupos["par"]["estado"] == "OK"
    assert grupos["correa"]["estado"] == "SIN DATOS"
    assert grupos["cumbrera"]["estado"] == "SIN DATOS"
    assert grupos["lima"]["estado"] == "NO CUMPLE"
    assert fuente == antes
    fuente["structure"]["correas"] = False
    sin_correas = modelo_estructural.verificar(C.resolver(fuente))
    pares_antes = {
        f["id"]: f["sigma"] for f in resultado["por_barra"] if f["papel"] == "par"
    }
    assert {
        f["id"]: f["sigma"] for f in sin_correas["por_barra"] if f["papel"] == "par"
    } == pares_antes


def test_limas_reciben_medio_triangulo_y_cumbrera_las_reacciones_de_ambos_faldones():
    fuente = modelo()
    casos, _config = modelo_estructural.preparar(fuente)
    assert all(
        c["area_tributaria"] == pytest.approx(4.5)
        for c in casos.values()
        if c["papel"] == "lima"
    )
    cumbrera = next(c for c in casos.values() if c["papel"] == "cumbrera")
    assert len(cumbrera["puntuales"]) >= 4
    assert all(g > 0 and q > 0 for _, g, q in cumbrera["puntuales"])


@pytest.mark.parametrize(
    "cambio", ["pendiente", "reticula", "nieve", "capa", "densidad"]
)
def test_cambios_de_fuente_se_reflejan_sin_un_segundo_estado(cambio):
    fuente = modelo()
    inicial = modelo_estructural.verificar(fuente)
    if cambio == "pendiente":
        for lado in fuente["edges"]:
            lado["slope"] = 0.75
    elif cambio == "reticula":
        fuente["structure"]["spacing_s"] = 1.3
    elif cambio == "nieve":
        fuente["structure"]["verification"]["snow"] = 2
    elif cambio == "capa":
        fuente["layers"][0]["thickness"] *= 2
        fuente["thickness"]["value"] *= 2
    else:
        fuente["structure"]["verification"]["densities"]["paquete"] = 900
    nuevo = modelo_estructural.verificar(C.resolver(fuente))
    assert next(g["sigma"] for g in inicial["grupos"] if g["papel"] == "par") != next(
        g["sigma"] for g in nuevo["grupos"] if g["papel"] == "par"
    )


def test_sin_densidad_no_hay_falso_ok_y_no_se_aceptan_enlaces_sueltos():
    fuente = modelo()
    fuente["structure"]["verification"]["densities"].clear()
    assert all(
        g["estado"] == "SIN DATOS"
        for g in modelo_estructural.verificar(C.resolver(fuente))["grupos"]
    )
    fuente["structure"]["verification"]["declared_supports"] = [{"xy": [0, 0]}]
    with pytest.raises(ValueError, match="enlaces"):
        C.resolver(fuente)


def test_propuesta_conjunta_pasa_y_cada_perfil_es_minimo_en_su_turno():
    fuente = modelo()
    antes = deepcopy(fuente)
    propuesta = modelo_estructural.proponer(fuente)
    assert {p["papel"] for p in propuesta} == {"par", "lima"}
    trabajo = deepcopy(fuente)
    for fila in propuesta:
        elegido = catalogo.obtener(fila["codigo"])
        for candidato in catalogo.catalogo():
            if (
                candidato["material"] != elegido["material"]
                or candidato["area"] >= elegido["area"]
            ):
                continue
            copia = deepcopy(trabajo)
            copia["structure"]["profiles"][fila["papel"]] = secciones.asignar(
                candidato["code"]
            )
            grupos = modelo_estructural.verificar(C.resolver(copia))["grupos"]
            assert any(
                g["estado"] != "OK" for g in grupos if g["papel"] == fila["papel"]
            )
        trabajo["structure"]["profiles"][fila["papel"]] = fila["perfil"]
        trabajo = C.resolver(trabajo)
    assert all(
        g["estado"] == "OK"
        for g in modelo_estructural.verificar(trabajo)["grupos"]
        if g["papel"] in ("par", "lima")
    )
    assert {p["id"] for p in E.generar(trabajo)} == {p["id"] for p in E.generar(fuente)}
    assert fuente == antes


@pytest.mark.parametrize("codigo", ["C24 80x160", "IPE-200", "HEB-160", "UPN-160"])
def test_seccion_asignada_tiene_geometria_cerrada_y_masa_nominal(codigo):
    perfil = secciones.asignar(codigo)
    caras, volumen = secciones.solido([0, 0, 0], [3, 0, 4], perfil)
    assert _cerrado([{"outer": a, "holes": h} for a, h in caras], Soldador)
    assert volumen == pytest.approx(5 * secciones.area(perfil))
    assert volumen * perfil["density"] == pytest.approx(
        5 * catalogo.obtener(codigo)["peso"]
    )
    if codigo.startswith(("IPE", "HEB", "UPN")):
        assert secciones.area(perfil) < perfil["width"] * perfil["height"]


def test_tubos_siguen_dominados_pero_ya_tienen_pared_hueca_asignable():
    dominantes = {
        "SHS-100x5": "IPE-140",
        "SHS-120x5": "IPE-160",
        "RHS-150x100x5": "IPE-160",
        "RHS-200x100x6": "IPE-220",
    }
    for tubo, codigo in dominantes.items():
        perfil = secciones.asignar(tubo)
        assert secciones.anillos(perfil)[1]
        assert secciones.area(perfil) < perfil["width"] * perfil["height"]
        menor, mayor = catalogo.obtener(codigo), catalogo.obtener(tubo)
        assert menor["area"] < mayor["area"] and menor["peso"] < mayor["peso"]
        assert menor["Iy"] > mayor["Iy"] and menor["Wy"] > mayor["Wy"]


def test_escala_conserva_forma_abierta_y_propiedades_sin_fingir_talla_nominal():
    from arquitectura_ingecad.cubiertas_cad import _transformar
    from arquitectura_ingecad.frame import Affine

    fuente = modelo()
    fuente["structure"]["profiles"]["par"] = secciones.asignar("IPE-200")
    fuente = C.resolver(fuente)
    afin = Affine(((0, 0, 0), (2, 0, 0), (0, 2, 0), (0, 0, 2)))
    escalada = _transformar(
        fuente, afin, {"levels": [{"id": fuente["level_id"], "elevation": 0}]}
    )
    perfil = escalada["structure"]["profiles"]["par"]
    assert perfil["section_scale"] == 2
    assert secciones.area(perfil) == pytest.approx(
        4 * secciones.area(fuente["structure"]["profiles"]["par"])
    )
    datos = secciones.propiedades(perfil)
    assert datos["Iy"] == 16 * catalogo.obtener("IPE-200")["Iy"]
    assert datos["Wy"] == 8 * catalogo.obtener("IPE-200")["Wy"]
    assert "a medida" in datos["code"]
    assert {p["id"] for p in E.generar(escalada)} == {
        p["id"] for p in E.generar(fuente)
    }


def test_patio_recortado_genera_brochales_y_acredita_los_pares_cortados():
    from tests.test_r28b_b0_cubiertas import cargar

    fuente = cargar(4)["model"]
    manuales = fuente["solution"]["facets"]
    fuente["solution"] = None
    fuente["structure"] = E.configuracion()
    fuente["layers"] = [
        {
            "id": "capa-patio",
            "material": "paquete",
            "thickness": fuente["thickness"]["value"],
        }
    ]
    fuente["structure"]["verification"] = modelo_estructural.configuracion(fuente)
    fuente["structure"]["verification"].update(snow=0.8, densities={"paquete": 300})
    for perfil in fuente["structure"]["profiles"].values():
        perfil["resistance_class"] = "C24"
    fuente = C.resolver(fuente, panos_manuales=manuales)
    assert sum(p["role"] == "brochal" for p in E.generar(fuente)) == 4
    filas = modelo_estructural.verificar(fuente)["por_barra"]
    assert all(f["estado"] != "SIN DATOS" for f in filas if f["papel"] == "par")
