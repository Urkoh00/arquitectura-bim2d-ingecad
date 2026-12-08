# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: despiece analítico, referencias persistentes y secciones reales de barras.
import ast
import math
from collections import Counter
from copy import deepcopy
from pathlib import Path

import pytest

from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_estructura as E
from arquitectura_ingecad.geom import barras
from arquitectura_ingecad.geom.soldadura import TOLERANCIA, Soldador
from tests.test_r28b_b0_cubiertas import cargar, comprobador
from tests.test_soldadura_lejos_del_origen import _cerrado


def caso(numero=1):
    modelo = cargar(numero)["model"]
    modelo["mode"] = "automatic"
    modelo["structure"] = E.configuracion()
    modelo["structure"].update(spacing_s=1.0, spacing_d=1.5)
    return C.resolver(modelo)


def test_cuatro_aguas_cumple_cantidades_y_separaciones_analiticas():
    modelo = caso()
    piezas = E.generar(modelo)
    assert Counter(p["role"] for p in piezas) == {
        "cumbrera": 1,
        "lima": 4,
        "par": 28,
        "correa": 8,
    }
    filas = {f["papel"]: f for f in C.medir(modelo)["estructura"]["despiece"]}
    assert filas["cumbrera"]["longitud"] == pytest.approx(2.0)
    assert filas["lima"]["longitud"] == pytest.approx(18.0)
    assert filas["correa"]["longitud"] == pytest.approx(32.0)
    assert filas["par"]["longitud"] == pytest.approx(48 * math.sqrt(1.25))
    for p in piezas:
        assert p["ifc_class"] == (
            "IfcBeam" if p["role"] in ("cumbrera", "lima") else "IfcMember"
        )
    reducido = deepcopy(modelo)
    reducido["structure"]["spacing_s"] = 0.5
    reducido["structure"]["spacing_d"] = 0.75
    nuevos = E.generar(C.resolver(reducido))
    assert sum(p["role"] == "par" for p in nuevos) == 56
    assert sum(p["role"] == "correa" for p in nuevos) == 16


@pytest.mark.parametrize("numero", [1, 2, 3, 5, 7])
def test_pares_y_correas_siguen_sd_y_no_atraviesan_fuera_del_pano(numero):
    modelo = caso(numero)
    facetas = {f["id"]: f for f in modelo["solution"]["facets"]}
    for pieza in E.generar(modelo):
        if pieza["role"] not in ("par", "correa"):
            continue
        faceta = facetas[pieza["facet_ids"][0]]
        referencia = C.base_local(faceta)
        eje = referencia["eje_d" if pieza["role"] == "par" else "eje_s"]
        vector = [pieza["b"][i] - pieza["a"][i] for i in range(2)]
        assert abs(vector[0] * eje[1] - vector[1] * eje[0]) <= TOLERANCIA
        medio = [(pieza["a"][i] + pieza["b"][i]) / 2 for i in range(2)]
        assert C.D.contiene(medio, faceta["outer"])
        assert not any(C.D.contiene(medio, patio) for patio in faceta["holes"])
    assert comprobador.validar(modelo)["area_planta"] == pytest.approx(
        C.medir(modelo)["area_planta"]
    )


def test_seccion_perpendicular_solidocerrado_y_volumen_inclinado_real():
    inicio, final = [0.0, 0.0, 0.0], [3.0, 4.0, 12.0]
    marco = barras.base(inicio, final, TOLERANCIA)
    assert marco["longitud"] == pytest.approx(13.0)
    assert barras.producto(marco["eje"], marco["ancho"]) == pytest.approx(
        0.0, abs=1e-12
    )
    assert barras.producto(marco["eje"], marco["canto"]) == pytest.approx(
        0.0, abs=1e-12
    )
    caras, volumen = barras.solido(inicio, final, 0.2, 0.3, TOLERANCIA)
    assert volumen == pytest.approx(0.78)
    assert _cerrado([{"outer": a, "holes": h} for a, h in caras], Soldador)
    assert math.dist(caras[1][0][0], caras[1][0][1]) == pytest.approx(0.2)
    assert math.dist(caras[1][0][1], caras[1][0][2]) == pytest.approx(0.3)


def test_toda_seccion_queda_bajo_el_intrados_no_solo_su_eje():
    modelo = caso(2)
    facetas = {f["id"]: f for f in modelo["solution"]["facets"]}
    for pieza in E.generar(modelo):
        perfil = pieza["profile"]
        caras, _volumen = barras.solido(
            pieza["a"], pieza["b"], perfil["width"], perfil["height"], TOLERANCIA
        )
        for ident in pieza["facet_ids"]:
            plano = C.plano_inferior(modelo, facetas[ident])
            assert all(
                p[2] <= C.cota(plano, p) + TOLERANCIA
                for cara, _huecos in caras
                for p in cara
            )


def test_uuid_se_conserva_al_regenerar_y_cambiar_la_pendiente():
    modelo = caso()
    antes = {E.clave_referencia(p["reference"]): p["id"] for p in E.generar(modelo)}
    assert {
        E.clave_referencia(p["reference"]): p["id"]
        for p in E.generar(C.resolver(modelo))
    } == antes
    for lado in modelo["edges"]:
        lado["slope"] = 0.75
    modificado = C.resolver(modelo)
    assert {
        E.clave_referencia(p["reference"]): p["id"] for p in E.generar(modificado)
    } == antes
    assert (
        C.medir(modificado)["estructura"]["volumen_madera"]
        > C.medir(caso())["estructura"]["volumen_madera"]
    )


def test_referencias_son_conjuntos_al_remapear_uuid_de_copias():
    primera = {
        "role": "par",
        "station": 3,
        "borders": [
            [{"facet_ids": ["z", "a"], "source_edge_ids": ["q", "b"]}],
            [{"facet_ids": ["t"], "source_edge_ids": ["d"]}],
        ],
    }
    segunda = deepcopy(primera)
    segunda["borders"].reverse()
    segunda["borders"][1][0]["facet_ids"].reverse()
    segunda["borders"][1][0]["source_edge_ids"].reverse()
    assert E.clave_referencia(primera) == E.clave_referencia(segunda)
    segunda["station"] = 4
    assert E.clave_referencia(primera) != E.clave_referencia(segunda)


@pytest.mark.parametrize(
    "insercion", [2.0, "no es un punto", [1.0], [0.0, float("nan")]]
)
def test_insercion_de_cuadro_invalida_se_rechaza_antes_de_resolver(insercion):
    fuente = caso()
    fuente["structure"]["table_insert"] = insercion
    with pytest.raises(ValueError, match="Inserción"):
        E.validar(fuente["structure"])
    with pytest.raises(ValueError):
        C.resolver(fuente)


def test_contorno_nuevo_no_hereda_identidades_por_ocupar_las_mismas_coordenadas():
    modelo = caso()
    nuevo = C.crear_fuente(
        [(0, 0), (8, 0), (8, 6), (0, 6)], nivel_id=modelo["level_id"]
    )
    nuevo.update(
        id=modelo["id"],
        structure=deepcopy(modelo["structure"]),
        solution=modelo["solution"],
    )
    renovado = C.resolver(nuevo)
    assert {p["id"] for p in E.generar(modelo)}.isdisjoint(
        p["id"] for p in E.generar(renovado)
    )


def test_brochales_de_hueco_con_identidad_fuente_sin_inventar_reticula_horizontal():
    modelo = C.crear_fuente(
        [(0, 0), (10, 0), (10, 10), (0, 10)],
        patios=[[(3, 3), (3, 7), (7, 7), (7, 3)]],
        nivel_id="nivel-sintetico",
        pendiente=0.0,
        modo="flat",
    )
    modelo["structure"] = E.configuracion()
    modelo["structure"].update(pares=False, correas=False)
    modelo = C.resolver(modelo)
    piezas = E.generar(modelo)
    assert len(piezas) == 4 and all(p["role"] == "brochal" for p in piezas)
    assert sum(math.dist(p["a"], p["b"]) for p in piezas) == pytest.approx(16.0)
    assert E.generar(C.resolver(modelo)) == piezas


def test_madera_y_acero_se_miden_separados_y_la_seccion_no_es_una_caja_global():
    modelo = caso()
    perfil = modelo["structure"]["profiles"]["cumbrera"]
    perfil.update(material="acero", width=0.1, height=0.2, density=7850.0)
    modelo = C.resolver(modelo)
    medicion = C.medir(modelo)["estructura"]
    assert medicion["masa_acero"] == pytest.approx(2 * 0.1 * 0.2 * 7850)
    assert medicion["volumen_madera"] == pytest.approx(
        (18 + 32 + 48 * math.sqrt(1.25)) * 0.08 * 0.18
    )
    assert medicion["piezas"] == 41


@pytest.mark.parametrize(
    "clave,valor", [("spacing_s", 0.0), ("spacing_d", float("nan")), ("offset", -1.0)]
)
def test_no_se_cambia_la_fuente_cuando_falla_la_configuracion(clave, valor):
    modelo = caso()
    modelo["structure"][clave] = valor
    antes = deepcopy(modelo)
    with pytest.raises(ValueError):
        C.resolver(modelo)
    # NaN no se compara consigo mismo; la identidad del objeto de entrada y
    # el JSON de su solución prueban que no se ha intentado reparar la fuente.
    assert modelo["solution"] == antes["solution"]


def test_nucleo_de_barra_solo_math_y_sin_redondeo_de_identidades():
    raiz = Path(__file__).parents[1]
    fuente = raiz / "arquitectura_ingecad/geom/barras.py"
    arbol = ast.parse(fuente.read_text())
    assert [n.names[0].name for n in ast.walk(arbol) if isinstance(n, ast.Import)] == [
        "math"
    ]
    for ruta in (fuente, raiz / "arquitectura_ingecad/cubiertas_estructura.py"):
        assert not any(
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id == "round"
            for n in ast.walk(ast.parse(ruta.read_text()))
        )
