# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las tributarias cubren la cubierta y conservan referencias al cambiarla.
from copy import deepcopy

import pytest

from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_pluviales as P
from tests.test_r28b_b0_cubiertas import cargar


def modelo(numero=1):
    fuente = cargar(numero)["model"]
    fuente["base_offset"] = 3.0
    if numero == 4:
        fuente["mode"] = "manual"
        fuente["manual_facets"] = deepcopy(fuente["solution"]["facets"])
    else:
        fuente["mode"] = "automatic"
    fuente["drainage"] = P.configuracion()
    return C.resolver(fuente)


@pytest.mark.parametrize(
    "numero,area", [(1, 48), (2, 48), (3, 20), (4, 84), (5, 63), (7, 48)]
)
def test_reparto_exacto_sin_doble_contabilizar_valles(numero, area):
    fuente = modelo(numero)
    filas = P.tributarias(fuente)
    assert sum(f["area"] for f in filas) == pytest.approx(area, abs=1e-7)
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    poligonos = [Polygon(c["polygon"]) for f in filas for c in f["catchments"]]
    assert sum(p.area for p in poligonos) == pytest.approx(
        unary_union(poligonos).area, abs=1e-7
    )
    assert (
        sorted(f["area"] for f in filas) == pytest.approx([9, 9, 15, 15])
        if numero == 1
        else True
    )


def test_intensidad_cambia_dimensionado_sin_cambiar_tributarias():
    fuente = C.crear_fuente(
        [(0, 0), (24, 0), (24, 18), (0, 18)], nivel_id="N", pendiente=0.5
    )
    fuente["mode"] = "automatic"
    fuente["base_offset"] = 3
    fuente["drainage"] = P.configuracion()
    fuente["drainage"].update(intensity=60, preset="A", max_run=100)
    primera = C.resolver(fuente)
    fuente["drainage"].update(intensity=160, preset="E")
    segunda = C.resolver(fuente)
    assert P.medir(segunda)["superficie_corregida"] / P.medir(primera)[
        "superficie_corregida"
    ] == pytest.approx(160 / 60)
    assert [
        p["sizing"]["diametro_mm"] for p in P.generar(primera) if p["role"] == "canalon"
    ] != [
        p["sizing"]["diametro_mm"] for p in P.generar(segunda) if p["role"] == "canalon"
    ]


def test_maximo_tramo_anade_bajantes_y_areas_reales_por_tramo():
    fuente = modelo()
    fuente["drainage"]["max_run"] = 3
    nueva = C.resolver(fuente)
    assert P.medir(nueva)["bajantes"] > P.medir(modelo())["bajantes"]
    for fila in P.medir(nueva)["tributarias"]:
        assert sum(s["area"] for s in fila["segments"]) == pytest.approx(fila["area"])


def test_patio_tiene_cazoletas_y_medianera_canalon_interior():
    fuente = modelo(4)
    assert P.medir(fuente)["cazoletas"] >= 2
    borde = fuente["edges"][0]
    borde["medianera"] = True
    nueva = C.resolver(fuente)
    ocultos = [p for p in P.generar(nueva) if p["role"] == "canalon" and p["hidden"]]
    assert ocultos and all(p["sizing"]["seccion"] == "rectangular" for p in ocultos)


def test_uuid_por_referencias_no_por_coordenadas():
    fuente = modelo()
    ids = {p["id"] for p in P.generar(fuente)}
    assert {p["id"] for p in P.generar(C.resolver(fuente))} == ids
    for lado in fuente["edges"]:
        lado["slope"] = 0.75
    assert {p["id"] for p in P.generar(C.resolver(fuente))} == ids


def test_suelo_invalido_y_paño_plano_se_rechazan_sin_inventar_desague():
    fuente = modelo()
    fuente["drainage"]["ground_offset"] = 100
    with pytest.raises(ValueError, match="suelo"):
        C.resolver(fuente)
    fuente = C.crear_fuente(
        [(0, 0), (4, 0), (4, 4), (0, 4)], nivel_id="N", modo="flat", pendiente=0
    )
    fuente["drainage"] = P.configuracion()
    with pytest.raises(ValueError, match="plano"):
        C.resolver(fuente)


def manual(puntos, facetas):
    fuente = C.crear_fuente(puntos, nivel_id="N", modo="manual")
    for lado in fuente["edges"]:
        lado.update(role="manual", slope=None)
    for indice, faceta in enumerate(facetas):
        faceta.update(
            id="pano-" + str(indice),
            holes=[],
            source_edge_ids=[fuente["edges"][indice]["id"]],
        )
    fuente["manual_facets"] = facetas
    fuente["base_offset"] = 3.0
    fuente["drainage"] = P.configuracion()
    return C.resolver(fuente)


def test_un_pano_en_u_no_salva_el_hueco_para_llegar_a_otro_alero():
    puntos = [(0, 0), (6, 0), (6, 6), (4, 6), (4, 2), (2, 2), (2, 6), (0, 6)]
    fuente = manual(
        puntos,
        [{"outer": puntos, "plane": {"point": [0, 0, 3], "gradient": [-0.5, 0]}}],
    )
    filas = P.tributarias(fuente)
    assert sorted(f["area"] for f in filas) == pytest.approx([8, 20])
    assert sum(f["area"] for f in filas) == 28


def test_quiebro_transmite_area_al_paño_inferior_sin_repetirla():
    fuente = manual(
        [(0, 0), (8, 0), (8, 6), (0, 6)],
        [
            {
                "outer": [(0, 0), (8, 0), (8, 3), (0, 3)],
                "plane": {"point": [0, 0, 0], "gradient": [0, 0.5]},
            },
            {
                "outer": [(0, 3), (8, 3), (8, 6), (0, 6)],
                "plane": {"point": [0, 3, 1.5], "gradient": [0, 1.0]},
            },
        ],
    )
    filas = P.tributarias(fuente)
    assert len(filas) == 1 and filas[0]["area"] == 48
    assert filas[0]["rol"] == "alero"
    assert P.medir(fuente)["bajantes"] == 2


def test_limahoya_horizontal_cerrada_recoge_sin_asignar_dos_veces_al_alero():
    fuente = manual(
        [(0, 0), (8, 0), (8, 6), (0, 6)],
        [
            {
                "outer": [(0, 0), (4, 0), (4, 6), (0, 6)],
                "plane": {"point": [4, 0, 0], "gradient": [-0.5, 0]},
            },
            {
                "outer": [(4, 0), (8, 0), (8, 6), (4, 6)],
                "plane": {"point": [4, 0, 0], "gradient": [0.5, 0]},
            },
        ],
    )
    resumen = P.medir(fuente)
    assert resumen["superficie_proyectada"] == 48
    assert resumen["cazoletas"] == 2 and resumen["bajantes"] == 2
    assert [f["role"] for f in resumen["tributarias"]] == ["limahoya"]


def test_receta_y_solucion_cumplen_el_esquema_publicado():
    import json
    from pathlib import Path

    import jsonschema

    esquema = json.loads(
        (
            Path(__file__).parents[1] / "docs/esquemas/cubierta-v1.schema.json"
        ).read_text()
    )
    jsonschema.validate(modelo(), esquema)
