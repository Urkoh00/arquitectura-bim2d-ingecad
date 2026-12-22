# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: v1.49.51: meseta partida de la escalera en L, bordes de forjado, listones, vuelo de la
#   albardilla, peto de la cubierta plana y tejas en planta.
import math
from types import SimpleNamespace

import pytest

from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_cad as CAD
from arquitectura_ingecad import cubiertas_representacion_cad as RC
from arquitectura_ingecad import defensas as DF
from arquitectura_ingecad import escaleras as E
from arquitectura_ingecad import escaleras_pasamanos as EP
from arquitectura_ingecad import slabs
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.exchange import build
from arquitectura_ingecad.geom import solids as S
from arquitectura_ingecad.geom.solids import face_volume
from arquitectura_ingecad.levels import load
from tests.escenario_auditoria4 import Sesion


def _cerrado(e):
    return face_volume([(f["outer"], f.get("holes", [])) if isinstance(f, dict) else (f[0], f[1])
                        for f in e["faces"]])


# --- Escalera en L con la meseta partida -------------------------------------------------------

def _escalera(esquina, **extra):
    d = E.normalizar({"stair_type": "l", "corner": esquina, "risers": 16, "rise": 2.8, **extra})
    d.update(position=[0.0, 0.0], rotation=0.0, id="e")
    return d


@pytest.mark.parametrize("esquina, peldanos", [("diagonal", 2), ("abanico", 3)])
def test_meseta_partida_peldanos_cotas_y_tipo_ifc(esquina, peldanos):
    d = _escalera(esquina)
    c = E.contrahuella(d)
    tramos = E.tramos(d)
    # Las contrahuellas de la meseta salen de los tramos: el total no cambia.
    assert sum(tramos) + peldanos - 1 == 16
    mesetas = E.disposicion(d)["mesetas"]
    assert len(mesetas) == peldanos and all(m["peldano"] for m in mesetas)
    assert [m["cota"] for m in mesetas] == pytest.approx([(tramos[0] + j) * c for j in range(peldanos)])
    # Los peldaños de la meseta llenan exactamente el cuadrado de la esquina.
    area = math.fsum(abs(E._area(m["contorno"])) for m in mesetas)
    assert area == pytest.approx(d["width"] ** 2)
    # Todos convergen en la esquina interior.
    largo = (tramos[0] - 1) * d["going"]
    assert all(tuple(m["contorno"][0]) == pytest.approx((largo, d["width"] / 2)) for m in mesetas)
    assert E.tipo_ifc(d) == "QUARTER_WINDING_STAIR"
    # Las líneas de contrahuella siguen la subida: de ellas salen los pasamanos.
    _eje, lineas = E.eje_y_lineas(d)
    assert len(lineas) == 16 and all(a.s < b.s for a, b in zip(lineas, lineas[1:]))


def test_meseta_partida_solido_cerrado_y_sin_huecos():
    for esquina in ("diagonal", "abanico"):
        d = _escalera(esquina, handrail_inner="barandilla")
        celdas = S._snap(E.celdas(d))
        caras = S.boundary(celdas)
        volumen = math.fsum(abs(E._area(p)) * (z1 - z0) for p, (z0, z1) in celdas)
        assert face_volume(caras) == pytest.approx(volumen, rel=1e-9)
        assert EP.elementos(d)


def test_meseta_partida_solo_en_l_y_comprobaciones_de_tramo_curvo():
    with pytest.raises(ValueError):
        E.normalizar({"stair_type": "recta", "corner": "diagonal"})
    criterios = {c for c, *_r in E.comprobaciones(_escalera("abanico"))}
    assert "Huella a 50 cm del borde interior" in criterios
    assert "Longitud de la meseta" not in criterios
    restringido = {c: e for c, _v, _l, e in E.comprobaciones(_escalera("diagonal", use="restringido"))}
    # Los peldaños convergen en un punto: no tienen 5 cm en el lado estrecho.
    assert restringido["Huella en el lado estrecho"] == "INCUMPLE"


# --- Bordes de forjado ------------------------------------------------------------------------

def _forjado(bordes):
    m = slabs.validate({"id": "f", "outer": [(0, 0), (6, 0), (6, 4), (0, 4)], "holes": [], "thickness": 0.3,
                        "base": 2.7, "edges": bordes})
    return m, slabs.region(m["outer"], m["holes"])


def test_borde_escalonado_y_descolgado():
    m, geo = _forjado({"0": {"tipo": "escalonado", "escalones": 3, "retranqueo": 0.05}})
    caras, volumen = slabs.solido_con_bordes(geo, m)
    # Lado de 6 m: la banda media pierde 0,05 y la inferior 0,10, cada una de 0,10 de canto.
    assert volumen == pytest.approx(24 * 0.3 - 6 * 0.1 * (0.05 + 0.10))
    assert face_volume(caras) == pytest.approx(volumen)
    m, geo = _forjado({"1": {"tipo": "descolgado", "descuelgue": 0.4, "retranqueo": 0.25}})
    caras, volumen = slabs.solido_con_bordes(geo, m)
    assert volumen == pytest.approx(24 * 0.3 + 4 * 0.25 * 0.4)
    assert min(v[2] for c, _h in caras for v in c) == pytest.approx(2.3)


def test_bordes_validados_y_lados_rectos_no_se_guardan():
    m, _geo = _forjado({"0": {"tipo": "recto"}, "7": {"tipo": "escalonado"},
                        "2": {"tipo": "escalonado", "escalones": 2, "retranqueo": 0.04}})
    assert list(m["edges"]) == ["2"]
    for malo in ({"tipo": "cornisa"}, {"tipo": "escalonado", "escalones": 0},
                 {"tipo": "descolgado", "descuelgue": 0}):
        with pytest.raises(ValueError):
            _forjado({"0": malo})


def test_orden_bordeforjado_un_lado_y_un_deshacer():
    from arquitectura_ingecad.slab_tools import BordeForjadoTool

    with Sesion() as s:
        orden = slabs.create([(0, 0), (6, 0), (6, 4), (0, 4)], thickness=0.3, top=3.0)
        s.h.execute(orden)
        avisos = []
        s.ctx.echo = avisos.append
        s.ctx.prompt = avisos.append
        s.ctx.services = SimpleNamespace(pick_entity=lambda p: orden.entity)
        t = BordeForjadoTool(s.ctx)
        t.start()
        t.on_option("T")
        t.on_option("D")
        t.on_option("D")
        assert t.wants_raw_text()
        t.on_option("0,40")
        t.on_point((6.0, 2.0))                       # lado derecho: el 1
        assert metadata(orden.entity)["edges"] == {"1": {"tipo": "descolgado", "escalones": 1,
                                                         "retranqueo": 0.05, "descuelgue": 0.40}}
        forjado, = [e for e in build(s.d.doc)["elements"] if e["ifc_class"] == "IfcSlab"]
        assert forjado["volume"] == pytest.approx(24 * 0.3 + 4 * 0.05 * 0.40)
        assert "lado 2: con descuelgue" in forjado["psets"]["ARQ_Forjado"]["Bordes"]
        s.h.undo()
        assert "edges" not in metadata(orden.entity)


# --- Listones y vuelo de la albardilla ---------------------------------------------------------

def test_barandilla_de_listones():
    with Sesion() as s:
        d = DF.defaults("listones")
        s.aplicar(A.create_wall((0, 0), (4, 0), d["thickness"], d["height"], wall_category="defensa",
                                defense_type="listones"), kind="wall")
        e, = build(s.d.doc)["elements"]
        assert (e["ifc_class"], e["enums"]["PredefinedType"]) == ("IfcRailing", "BALUSTRADE")
        assert _cerrado(e) == pytest.approx(e["volume"], rel=1e-6)
        # Listones de 8 cm a lo largo con el 55 % de huecos: separación entre ejes 0,08 / 0,45.
        pasamanos = 4 * 0.04 * 0.05
        listones = (e["volume"] - pasamanos) / (0.04 * 1.05 * DF.SLAT)
        assert listones == pytest.approx(math.floor(4 / (DF.SLAT / 0.45)) + 1)


def test_vuelo_de_la_albardilla_en_esquina_sin_solape():
    from shapely.geometry import Polygon

    with Sesion() as s:
        for a, b in (((0, 0), (4, 0)), ((4, 0), (4, 3))):
            s.aplicar(A.create_wall(a, b, 0.15, 1.0, wall_category="defensa", defense_type="antepecho",
                                    coping="plana", coping_overhang=0.05, reference="eje"), kind="wall")
        albardillas = [e for e in build(s.d.doc)["elements"] if e["ifc_class"] == "IfcCovering"]
        planos = []
        for e in albardillas:
            assert e["quantities"]["Width"] == pytest.approx(0.25)
            abajo = [f["outer"] if isinstance(f, dict) else f[0] for f in e["faces"]]
            abajo = [c for c in abajo if all(abs(v[2] - 1.0) < 1e-9 for v in c)]
            planos.append(Polygon([v[:2] for v in abajo[0]]))
        # Las dos se encuentran en el inglete, con su vuelo, sin solaparse.
        assert planos[0].intersection(planos[1]).area == pytest.approx(0.0, abs=1e-12)
        assert planos[0].union(planos[1]).bounds == pytest.approx((0.0, -0.125, 4.125, 3.0))
        with pytest.raises(ValueError):
            DF.overhang({"coping_overhang": 0.5})


# --- Cubiertas: peto y tejas --------------------------------------------------------------------

def _cubierta(s, puntos, **extra):
    nivel = load(s.d.doc)["active"]
    return C.crear_fuente(puntos, nivel_id=nivel, **extra)


def test_peto_de_cubierta_plana():
    with Sesion() as s:
        m = _cubierta(s, [(0, 0), (10, 0), (10, 6), (0, 6)], modo="flat", pendiente=0, espesor=0.3)
        m["parapet"] = {"height": 1.0, "thickness": 0.2}
        s.h.execute(CAD.crear(C.resolver(m)))
        cubierta, peto = build(s.d.doc)["elements"]
        assert (peto["ifc_class"], peto["enums"]["PredefinedType"], peto["host"]) == ("IfcWall", "PARAPET", m["id"])
        assert peto["volume"] == pytest.approx(60 - 9.6 * 5.6)
        assert _cerrado(peto) == pytest.approx(peto["volume"])
        cima = max(v[2] for f in cubierta["faces"] for v in (f["outer"] if isinstance(f, dict) else f[0]))
        assert min(v[2] for f in peto["faces"] for v in (f["outer"] if isinstance(f, dict) else f[0])) == pytest.approx(cima)
        # Su cara interior se dibuja en planta.
        interiores = [e for e in s.d.doc.modelspace() if (metadata(e) or {}).get("role") == "peto"]
        assert len(interiores) == 4


def test_peto_rechaza_espesores_imposibles():
    # Desde la 1.49.52 el peto admite vuelo y cubiertas inclinadas (tests/test_v14952_…).
    with Sesion() as s:
        m = _cubierta(s, [(0, 0), (10, 0), (10, 6), (0, 6)], modo="flat", pendiente=0)
        m["parapet"] = {"height": 1.0, "thickness": 0.0}
        with pytest.raises(ValueError):
            C.validar_fuente(m)
        m["parapet"] = {"height": 1.0, "thickness": 4.0}
        with pytest.raises(ValueError):
            C.validar_fuente(m)


def test_rayado_recortado_al_faldon():
    lineas = RC.rayado([(0, 0), (4, 0), (2, 2)], (0.0, 1.0), 0.5)
    assert len(lineas) == 7                     # x = 0,5 … 3,5
    for a, b in lineas:
        assert a[0] == pytest.approx(b[0]) and min(a[1], b[1]) == pytest.approx(0.0)
        assert max(a[1], b[1]) == pytest.approx(min(a[0], 4 - a[0]))


@pytest.mark.parametrize("acabado, tipo", [("rayado", "LINE"), ("tejas", "HATCH")])
def test_tejas_en_planta_y_material_en_el_rotulo(acabado, tipo):
    with Sesion() as s:
        m = _cubierta(s, [(0, 0), (10, 0), (10, 6), (0, 6)], pendiente=0.3, material="Teja cerámica")
        m["representation"] = {"enabled": True, "tejas": acabado, "rotulo_material": True}
        s.h.execute(CAD.crear(C.resolver(m)))
        tejas = [e for e in s.d.doc.modelspace() if (metadata(e) or {}).get("kind") == RC.TEJAS]
        assert tejas and {e.dxftype() for e in tejas} == {tipo}
        assert {e.dxf.layer for e in tejas} == {"ARQ-CUB-TEJAS"}
        rotulos = [e.dxf.text for e in s.d.doc.modelspace() if e.dxftype() == "TEXT" and "%" in e.dxf.text]
        assert rotulos and all(r.startswith("TEJA CERÁMICA · ") for r in rotulos)
