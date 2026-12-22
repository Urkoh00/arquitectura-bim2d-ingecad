# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: v1.49.52: peto con vuelo y en cubiertas inclinadas, meseta partida en U y plantas generadas.
import math

import pytest

from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_cad as CAD
from arquitectura_ingecad import escaleras as E
from arquitectura_ingecad import escaleras_pasamanos as EP
from arquitectura_ingecad import levels as L
from arquitectura_ingecad.exchange import build
from arquitectura_ingecad.geom import solids as S
from arquitectura_ingecad.geom.solids import face_volume
from tests.escenario_auditoria4 import Sesion


def _caras(e):
    return [(f["outer"], f.get("holes", [])) if isinstance(f, dict) else (f[0], f[1]) for f in e["faces"]]


def _z(e):
    return [v[2] for c, _h in _caras(e) for v in c]


# --- Peto ------------------------------------------------------------------------------------

def _con_peto(s, puntos, peto, **extra):
    m = C.crear_fuente(puntos, nivel_id=L.load(s.d.doc)["active"], **extra)
    m["parapet"] = peto
    s.h.execute(CAD.crear(C.resolver(m)))
    return m, [e for e in build(s.d.doc)["elements"] if e["id"].startswith(m["id"])]


def test_peto_en_cubierta_plana_con_vuelo_por_el_borde_del_vuelo():
    with Sesion() as s:
        _m, (cubierta, peto) = _con_peto(s, [(0, 0), (10, 0), (10, 6), (0, 6)], {"height": 1.0, "thickness": 0.2},
                                         modo="flat", pendiente=0, espesor=0.3, vuelo=0.5)
        # Contorno de 11 × 7 por el vuelo, menos el interior a 0,20 m.
        assert peto["volume"] == pytest.approx((11 * 7 - 10.6 * 6.6) * 1.0)
        assert face_volume(_caras(peto)) == pytest.approx(peto["volume"])
        assert min(_z(peto)) == pytest.approx(max(_z(cubierta)))


def test_peto_en_cubierta_inclinada_apoyado_en_los_faldones():
    with Sesion() as s:
        _m, (cubierta, peto) = _con_peto(s, [(0, 0), (10, 0), (10, 6), (0, 6)], {"height": 0.6, "thickness": 0.15},
                                         pendiente=0.3, espesor=0.25, vuelo=0.3)
        assert face_volume(_caras(peto)) == pytest.approx(peto["volume"], rel=1e-9)
        # Coronación horizontal, a 0,60 m sobre el punto más alto de la cubierta bajo el peto:
        # su cara interior, que está 0,15 × 0,30 por encima del alero.
        cima = max(_z(peto))
        alero = min(_z(cubierta)) + 0.25
        assert cima == pytest.approx(alero + 0.15 * 0.3 + 0.6, abs=1e-9)
        # El peto empieza en la cara superior del faldón: el volumen es la franja por la altura
        # media sobre los faldones, con la coronación a 0,60 m de su cara interior.
        franja = 10.6 * 6.6 - 10.3 * 6.3
        # El faldón sube 0,15 × 0,30 a lo ancho del peto: la altura media gana la mitad.
        assert peto["volume"] == pytest.approx(franja * (0.6 + 0.15 * 0.3 / 2), rel=1e-3)
        assert peto["quantities"]["Height"] == pytest.approx(cima - min(_z(peto)))


def test_peto_con_pinon_y_contorno_en_l():
    with Sesion() as s:
        m = C.crear_fuente([(0, 0), (10, 0), (10, 4), (6, 4), (6, 8), (0, 8)], nivel_id=L.load(s.d.doc)["active"],
                           pendiente=0.3, espesor=0.25)
        m["edges"][1].update(role="gable", slope=None)
        m["parapet"] = {"height": 0.5, "thickness": 0.15}
        s.h.execute(CAD.crear(C.resolver(m)))
        peto, = [e for e in build(s.d.doc)["elements"] if e["id"].endswith("-peto")]
        assert face_volume(_caras(peto)) == pytest.approx(peto["volume"], rel=1e-9)
        assert peto["enums"]["PredefinedType"] == "PARAPET"


# --- Meseta partida en U ----------------------------------------------------------------------

def _u(esquina, **extra):
    d = E.normalizar({"stair_type": "u", "corner": esquina, "risers": 18, "rise": 3.0, **extra})
    d.update(position=[0.0, 0.0], rotation=0.0, id="e")
    return d


@pytest.mark.parametrize("esquina, peldanos", [("diagonal", 3), ("abanico", 5)])
def test_meseta_partida_en_u(esquina, peldanos):
    d = _u(esquina, landing=1.6)                          # el fondo se ajusta a la anchura
    c, a, gap = E.contrahuella(d), d["width"], d["gap"]
    tramos = E.tramos(d)
    assert sum(tramos) + peldanos - 1 == 18
    mesetas = E.disposicion(d)["mesetas"]
    assert len(mesetas) == peldanos
    assert math.fsum(abs(E._area(m["contorno"])) for m in mesetas) == pytest.approx(a * (2 * a + gap))
    centro = ((tramos[0] - 1) * d["going"], a / 2 + gap / 2)
    assert all(tuple(m["contorno"][0]) == pytest.approx(centro) for m in mesetas)
    assert [m["cota"] for m in mesetas] == pytest.approx([(tramos[0] + j) * c for j in range(peldanos)])
    assert E.tipo_ifc(d) == "HALF_WINDING_STAIR"
    assert E.nombre_tipo(d).endswith(f"({peldanos} peldaños)")
    _eje, lineas = E.eje_y_lineas(d)
    assert len(lineas) == 18 and all(p.s < q.s for p, q in zip(lineas, lineas[1:]))
    celdas = S._snap(E.celdas({**d, "handrail_inner": "barandilla"}))
    volumen = math.fsum(abs(E._area(p)) * (z1 - z0) for p, (z0, z1) in celdas)
    assert face_volume(S.boundary(celdas)) == pytest.approx(volumen, rel=1e-9)
    assert EP.elementos({**d, "handrail_inner": "barandilla", "handrail_outer": "pasamanos"})


def test_u_en_diagonal_corta_en_las_esquinas_exteriores():
    d = _u("diagonal")
    _c, rayos, rect, _e = E.abanico_u(d)
    for (_t, p), q in zip(rayos[1:-1], (rect[1], rect[2])):
        assert p == pytest.approx(q)


# --- Plantas generadas ---------------------------------------------------------------------------

def test_generar_plantas_cotas_y_nombres():
    plantas = L.generar_plantas(3, 1, 2.70, 0.30, altura_sotano=2.50)
    assert [n for n, _z, _c in plantas] == ["Sótano", "Planta baja", "Planta primera", "Planta segunda", "Cubierta"]
    assert [z for _n, z, _c in plantas] == pytest.approx([-2.80, 0.0, 3.0, 6.0, 9.0])
    assert L.nombre_planta(-2) == "Sótano 2" and L.nombre_planta(12) == "Planta 12"
    for malo in ((0, 0), (2, -1), (2.5, 0)):
        with pytest.raises(ValueError):
            L.generar_plantas(*malo)


def test_combinar_conserva_identidad_y_codigo_de_la_planta_a_esa_cota():
    with Sesion() as s:
        antes = L.load(s.d.doc)
        baja = next(v for v in antes["levels"] if v["elevation"] == 0.0)
        nuevo = L.combinar_generadas(antes, L.generar_plantas(2, 1, 2.70, 0.30))
        tras = next(v for v in nuevo["levels"] if v["elevation"] == 0.0)
        assert (tras["id"], tras["name"], tras["slab_thickness"]) == (baja["id"], "Planta baja", 0.30)
        assert [v["name"] for v in nuevo["levels"]] == ["Sótano", "Planta baja", "Planta primera", "Cubierta"]
        assert len({v["codigo"] for v in nuevo["levels"]}) == 4
        # Volver a generar no duplica nada.
        assert L.combinar_generadas(nuevo, L.generar_plantas(2, 1, 2.70, 0.30))["levels"] == nuevo["levels"]


# --- Peto por lados y avisos -----------------------------------------------------------------

def test_peto_solo_en_la_fachada_principal_de_una_nave():
    with Sesion() as s:
        m = C.crear_fuente([(0, 0), (20, 0), (20, 12), (0, 12)], nivel_id=L.load(s.d.doc)["active"],
                           pendiente=0.1, espesor=0.2)
        principal = C.lados_ordenados(m, m["outer"])[0]["id"]
        m["parapet"] = {"height": 1.2, "thickness": 0.2, "edges": [principal]}
        s.h.execute(CAD.crear(C.resolver(m)))
        peto, = [e for e in build(s.d.doc)["elements"] if e["id"].endswith("-peto")]
        # Solo el lado de 20 m, con testeros rectos en los dos extremos.
        assert peto["quantities"]["Length"] == pytest.approx(20.0)
        assert peto["quantities"]["GrossFootprintArea"] == pytest.approx(20 * 0.2)
        assert face_volume(_caras(peto)) == pytest.approx(peto["volume"], rel=1e-9)
        assert peto["psets"]["ARQ_IngeCAD"]["Lados"] == "1"
        # En inclinada: avisa de la altura y del canalón oculto tras el peto.
        aviso = peto["psets"]["ARQ_IngeCAD"]["Aviso"]
        assert "lo habitual es no ponerlo" in aviso and "canalón oculto" in aviso
        textos = [t for _e, t in CAD.avisos_pluviales(s.d.doc)]
        assert any("canalón oculto" in t for t in textos)
        # La cara interior y los dos testeros se dibujan en planta.
        from arquitectura_ingecad.architectural import metadata
        lineas = [e for e in s.d.doc.modelspace() if (metadata(e) or {}).get("role") == "peto"]
        assert len(lineas) == 3


def test_peto_de_25_cm_en_un_piñon_no_avisa():
    with Sesion() as s:
        m = C.crear_fuente([(0, 0), (10, 0), (10, 6), (0, 6)], nivel_id=L.load(s.d.doc)["active"], pendiente=0.3)
        lados = C.lados_ordenados(m, m["outer"])
        lados[1].update(role="gable", slope=None)
        m["parapet"] = {"height": 0.25, "thickness": 0.15, "edges": [lados[1]["id"]]}
        assert C.avisos_peto(m) == []
        m["parapet"]["edges"] = ["otro"]
        with pytest.raises(ValueError):
            C.validar_fuente(m)


def test_cubierta_plana_con_peto_no_avisa():
    with Sesion() as s:
        m = C.crear_fuente([(0, 0), (10, 0), (10, 6), (0, 6)], nivel_id=L.load(s.d.doc)["active"],
                           modo="flat", pendiente=0)
        m["parapet"] = {"height": 1.1, "thickness": 0.2}
        assert C.avisos_peto(m) == []
