# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: puerta y ventana comparten cerco real, molduras apoyadas y límite configurable.
import math

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo

plugin = integracion.plugin


def caso(plugin, espesor=0.30, tipo="window", lado=1, bisagra=0, curva=False, **extra):
    aberturas = modulo(plugin, "openings")
    muro = modulo(plugin, "geom.junctions").Wall(
        "muro", (0, 0), (5, 0), espesor, bulge=0.1 if curva else 0
    )
    registro = aberturas.normalise(
        {
            "type": tipo,
            "offset": 1,
            "width": 0.9,
            "height": 1.2 if tipo == "window" else 2.1,
            "sill": 0.9 if tipo == "window" else 0,
            "side": lado,
            "hinge": bisagra,
            "frame_depth": 0.10,
            "face": "centrada",
            "tapajuntas_ancho": 0.07,
            "tapajuntas_espesor": 0.018,
            "tapajuntas_caras": "ambas",
            **extra,
        }
    )
    return aberturas, muro, registro


@pytest.mark.parametrize("espesor", [0.15, 0.20, 0.30])
@pytest.mark.parametrize("lado", [-1, 1])
@pytest.mark.parametrize("bisagra", [0, 1])
@pytest.mark.parametrize("curva", [False, True])
def test_ventana_sin_molduras_flotantes(plugin, espesor, lado, bisagra, curva):
    aberturas, muro, registro = caso(
        plugin, espesor, lado=lado, bisagra=bisagra, curva=curva
    )
    piezas = aberturas.carpentry_parts(muro, registro, 0)
    plano, trasladado = aberturas.proxy(muro, registro)
    inferior, superior = aberturas.frame_band(plano, trasladado)
    molduras = [p for p in piezas if p["role"] == "trim"]
    assert len(molduras) == (
        6 if plano.hi - plano.lo <= 0.20 + aberturas.TOLERANCIA else 3
    )
    for pieza in molduras:
        bajo, alto = pieza["box"][2:4]
        separacion = min(abs(bajo - superior), abs(alto - inferior))
        assert separacion == pytest.approx(aberturas.PART_GAP, abs=1e-8)
    assert (
        modulo(plugin, "memoria_carpinteria").medir(muro, registro)["plantillas"]
        == piezas
    )


@pytest.mark.parametrize("tipo", ["door", "window"])
@pytest.mark.parametrize("espesor,umbral,caras", [(0.30, 0.35, 2), (0.15, 0.10, 1)])
def test_umbral_lo_determina_el_proyectista(plugin, tipo, espesor, umbral, caras):
    aberturas, muro, registro = caso(plugin, espesor, tipo, tapajuntas_umbral=umbral)
    assert registro["tapajuntas_umbral"] == umbral
    piezas = aberturas.carpentry_parts(muro, registro, 0)
    assert sum(p["role"] == "trim" for p in piezas) == 3 * caras
    assert (
        modulo(plugin, "memoria_carpinteria").definir(muro, registro)[
            "tapajuntas_umbral"
        ]
        == umbral
    )


@pytest.mark.parametrize("tipo", ["door", "window"])
def test_retranqueo_rechazado_no_cambia_el_registro(plugin, tipo):
    aberturas, muro, registro = caso(plugin, tipo=tipo, face="distancia", setback=0.03)
    with pytest.raises(ValueError, match="enrasado"):
        aberturas.carpentry_parts(muro, registro, 0)


@pytest.mark.parametrize("umbral", [-0.1, math.nan, math.inf])
def test_umbral_no_valido_se_diagnostica(plugin, umbral):
    aberturas, _muro, registro = caso(plugin)
    assert aberturas.dimension_problems({**registro, "tapajuntas_umbral": umbral})


@pytest.mark.parametrize("tipo", ["door", "window"])
@pytest.mark.parametrize("curva", [False, True])
def test_contrato_dxf_y_deshacer_comparten_el_umbral_y_sus_piezas(
    plugin, tmp_path, tipo, curva
):
    from core.document import Document

    from tests.test_wall_tools import Session

    sesion = Session(plugin)
    arq = modulo(plugin, "architectural_v10")
    pared = arq.create_wall((0, 0), (5, 0), 0.30, 3, bulge=0.1 if curva else 0)
    sesion.history.execute(pared)
    cambio = arq.create_opening(
        pared.entity,
        1,
        width=0.9,
        kind=tipo,
        height=1.2 if tipo == "window" else 2.1,
        sill=0.9 if tipo == "window" else 0,
        tapajuntas_ancho=0.07,
        tapajuntas_umbral=0.35,
    )
    sesion.history.execute(cambio)
    antes = dict(sesion.meta(cambio.entity))
    assert antes["tapajuntas_umbral"] == 0.35
    contrato = sesion.export(tmp_path)
    pieza = next(e for e in contrato["elements"] if e["id"] == antes["id"])
    assert sum(p["role"] == "trim" for p in pieza["parts"]) == 6
    assert pieza["volume"] == pytest.approx(sum(p["volume"] for p in pieza["parts"]))
    ruta = tmp_path / "carpinteria.dxf"
    sesion.document.save_as(ruta)
    reabierto = Document.load(ruta)
    meta = modulo(plugin, "architectural").metadata
    assert (
        next(
            meta(e)
            for e in reabierto.doc.modelspace()
            if (meta(e) or {}).get("id") == antes["id"]
        )
        == antes
    )
    sesion.history.execute(arq.edit_opening(cambio.entity, tapajuntas_umbral=0.10))
    assert sesion.meta(cambio.entity)["id"] == antes["id"]
    sesion.history.undo()
    assert sesion.meta(cambio.entity) == antes
    sesion.history.redo()
    assert sesion.meta(cambio.entity)["tapajuntas_umbral"] == 0.10


@pytest.mark.parametrize(
    "tipo,operacion",
    [
        ("door", "SWINGING"),
        ("door", "SLIDING"),
        ("window", "SIDEHUNG"),
        ("window", "SLIDING"),
    ],
)
def test_planta_incluye_los_mismos_montantes_que_las_piezas(plugin, tipo, operacion):
    aberturas, muro, registro = caso(plugin, tipo=tipo, operation=operacion)
    piezas = aberturas.carpentry_parts(muro, registro, 0)
    planta = aberturas.plan_symbol(muro, registro)
    for pieza in piezas:
        if pieza["role"] == "trim" and pieza["trim_part"] == "jamb":
            a, b, p, q, _lo, _hi = pieza["box"]
            poligono = [
                muro.point(a, p),
                muro.point(b, p),
                muro.point(b, q),
                muro.point(a, q),
            ]
            assert ("poly", poligono, True) in planta
