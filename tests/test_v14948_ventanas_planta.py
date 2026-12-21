# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: v1.49.48: la ventana en planta muestra el cerco de 7 cm de fondo, de jamba a jamba, como en 3D.
import math

import pytest

from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import openings as O
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.geom.junctions import walls_from_records
from tests.escenario_auditoria4 import Sesion

CASOS = [dict(operation="SIDEHUNG", leaves=2), dict(operation="SLIDING", leaves=2),
         dict(operation="SIDEHUNG", leaves=1), dict(operation="FIXED", leaves=1)]


def _ventana(espesor=0.30, **bim):
    with Sesion() as s:
        muro = s.muro((0.0, 0.0), (4.0, 0.0), espesor)
        s.aplicar(A.create_opening(muro, 1.4, 1.2, 0.9, 1.2, kind="ventana", **bim), kind="opening")
        registro = next(metadata(e) for e in s.d.doc.modelspace() if (metadata(e) or {}).get("kind") == "opening")
        spec = walls_from_records([(metadata(muro)["id"], metadata(muro))])[0]
        return spec, O.normalise(registro)


def _rectangulo(poligono):
    xs, ys = [p[0] for p in poligono], [p[1] for p in poligono]
    return (min(xs), max(xs), min(ys), max(ys))


def test_fondo_automatico_de_7_cm_y_limitado_por_el_espesor():
    spec, rec = _ventana()
    f0, f1 = O.frame_band(spec, rec)
    assert f1 - f0 == pytest.approx(O.VENTANA_FONDO) == pytest.approx(0.07)
    spec, rec = _ventana(espesor=0.05)
    f0, f1 = O.frame_band(spec, rec)
    assert f1 - f0 == pytest.approx(0.05)
    # Un fondo dado no cambia.
    spec, rec = _ventana(frame_depth=0.10)
    f0, f1 = O.frame_band(spec, rec)
    assert f1 - f0 == pytest.approx(0.10)


@pytest.mark.parametrize("bim", CASOS, ids=lambda b: f"{b['operation']}-{b['leaves']}")
def test_cerco_de_jamba_a_jamba_en_la_planta(bim):
    spec, rec = _ventana(**bim)
    f0, f1 = O.frame_band(spec, rec)
    s0, s1 = float(rec["offset"]), float(rec["offset"]) + float(rec["width"])
    # Muro de (0,0) a (4,0): s es x y el desplazamiento es y.
    esperado = (s0, s1, f0, f1)
    cercos = [_rectangulo(pts) for tipo, pts, *resto in O.plan_symbol(spec, rec)
              if tipo == "poly" and resto and resto[0]]
    assert any(c == pytest.approx(esperado, abs=1e-9) for c in cercos), cercos


@pytest.mark.parametrize("bim", CASOS, ids=lambda b: f"{b['operation']}-{b['leaves']}")
def test_la_planta_cae_dentro_del_cerco_3d(bim):
    """El cerco dibujado ocupa el mismo fondo que las piezas 3D del marco."""
    spec, rec = _ventana(**bim)
    f0, f1 = O.frame_band(spec, rec)
    marcos = [p["prism"] for p in O.carpentry_parts(spec, rec, 0.0) if p["role"] == "frame"]
    assert marcos
    for _contorno, _huecos, o0, o1 in marcos:
        assert (min(o0, o1), max(o0, o1)) == pytest.approx((f0, f1), abs=1e-9)


def test_la_puerta_no_cambia():
    with Sesion() as s:
        muro = s.muro((0.0, 0.0), (4.0, 0.0), 0.30)
        s.aplicar(A.create_opening(muro, 1.0, 0.885, 0.0, 2.1, kind="puerta"), kind="opening")
        rec = O.normalise(next(metadata(e) for e in s.d.doc.modelspace()
                               if (metadata(e) or {}).get("kind") == "opening"))
        spec = walls_from_records([(metadata(muro)["id"], metadata(muro))])[0]
    f0, f1 = O.frame_band(spec, rec)
    assert f1 - f0 == pytest.approx(0.15)
    assert not math.isclose(f1 - f0, O.VENTANA_FONDO)
