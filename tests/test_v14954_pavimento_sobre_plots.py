# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: pruebas del pavimento horizontal transitable sobre plots de la cubierta plana (v1.49.54).
import math

import pytest

from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_acabado as A
from arquitectura_ingecad import cubiertas_cad as CAD
from arquitectura_ingecad import cubiertas_formacion as F
from arquitectura_ingecad import levels as L
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.exchange import build
from arquitectura_ingecad.geom.solids import face_volume
from tests.escenario_auditoria4 import Sesion


def _cubierta(nivel="n", peto=None, acabado=None, cazoletas=((4, 3),), pendiente=0.02):
    m = C.crear_fuente([(0, 0), (8, 0), (8, 6), (0, 6)], nivel_id=nivel, modo="flat", pendiente=0, espesor=0.3)
    if cazoletas:
        m["formation"] = {"slope": pendiente, "drains": [{"id": f"c{k}", "xy": list(p)} for k, p in enumerate(cazoletas)]}
    if peto:
        m["parapet"] = peto
    m["raised_finish"] = {**A.ACABADO, **(acabado or {})}
    return C.resolver(m)


def _caras(e):
    return [(f["outer"], f.get("holes", [])) if isinstance(f, dict) else (f[0], f[1]) for f in e["faces"]]


def test_cota_y_plots_sobre_la_formacion():
    m = _cubierta()
    medida = A.medidas(m)
    alto = F.espesor_maximo(m)                       # 2 % × 5 m = 0,10 m en las esquinas
    assert alto == pytest.approx(0.10)
    assert medida["cota_superior"] == pytest.approx(0.10 + 0.03 + 0.03)
    assert medida["plot_minimo"] == pytest.approx(0.03)
    assert medida["plot_maximo"] == pytest.approx(0.13)   # sobre la cazoleta
    assert medida["area"] == pytest.approx(48)
    assert medida["plots"] >= 48 / 0.36


def test_por_dentro_del_peto_y_sobre_lo_mas_alto_que_cubre():
    m = _cubierta(peto={"height": 1.2, "thickness": 0.2})
    medida = A.medidas(m)
    assert medida["area"] == pytest.approx(7.6 * 5.6)
    # Lo más alto bajo el pavimento es su esquina interior, no la del borde de la cubierta.
    esperado = max(C.cota(f["plane"], (0.2, 0.2)) for f in m["solution"]["facets"]
                   if C.D.contiene((0.2, 0.2), f["outer"]))
    assert medida["cota_superior"] == pytest.approx(esperado + 0.06)
    assert A.avisos(m, 3.0) == []


def test_aviso_de_proteccion_del_db_sua():
    bajo = _cubierta(peto={"height": 0.8, "thickness": 0.2})
    aviso, = A.avisos(bajo, 3.0)
    assert "0,90 m de protección" in aviso
    aviso, = A.avisos(_cubierta(peto={"height": 1.1, "thickness": 0.2}), 9.0)   # 1,05 m libres
    assert "1,10 m de protección" in aviso
    parcial = dict(bajo)
    parcial["parapet"] = {"height": 1.5, "thickness": 0.2,
                          "edges": [C.lados_ordenados(bajo, bajo["outer"])[0]["id"]]}
    parcial = C.resolver(parcial)
    assert any("lados sin peto" in a for a in A.avisos(parcial, 3.0))


def test_sin_formacion_y_datos_imposibles():
    m = _cubierta(cazoletas=())
    assert A.medidas(m)["cota_superior"] == pytest.approx(0.06)
    with pytest.raises(ValueError, match="espesor de la baldosa"):
        _cubierta(acabado={"thickness": 0.5})
    with pytest.raises(ValueError, match="material"):
        _cubierta(acabado={"material": " "})


def test_exporta_ifccovering_flooring_con_su_cota_y_en_planta_su_rotulo():
    with Sesion() as s:
        nivel = L.load(s.d.doc)["active"]
        s.h.execute(CAD.crear(_cubierta(nivel=nivel, peto={"height": 1.2, "thickness": 0.2})))
        elementos = build(s.d.doc)["elements"]
        pavimento, = [e for e in elementos if e["id"].endswith("-acabado")]
        assert pavimento["ifc_class"] == "IfcCovering" and pavimento["enums"]["PredefinedType"] == "FLOORING"
        assert face_volume(_caras(pavimento)) == pytest.approx(7.6 * 5.6 * 0.03)
        pset = pavimento["psets"]["ARQ_IngeCAD"]
        assert pset["PlotMinimo"] == pytest.approx(0.03) and pset["ModuloBaldosa"] == pytest.approx(0.6)
        cubierta, = [e for e in elementos if e["ifc_class"] == "IfcRoof"]
        tope = max(p[2] for c, _h in _caras(pavimento) for p in c)
        assert tope - max(p[2] for c, _h in _caras(cubierta) for p in c) < 0.06 + 1e-9
        rotulo, = [e for e in s.d.doc.modelspace() if (metadata(e) or {}).get("kind") == CAD.PAVIMENTO]
        assert rotulo.dxf.text.startswith("PAVIMENTO SOBRE PLOTS +0,")


def test_la_ficha_pone_y_quita_el_pavimento():
    from arquitectura_ingecad.cubiertas_ficha import aplicar_campos, campos

    m = _cubierta()
    m.pop("raised_finish")
    m = C.resolver(m)
    _lista, datos = campos(m, {"levels": [{"id": "n", "name": "Planta"}], "active": "n"})
    assert datos["acabado_espesor"] == 0
    con = aplicar_campos(m, {**datos, "acabado_espesor": 0.04, "acabado_camara": 0.05})
    assert con["raised_finish"]["thickness"] == pytest.approx(0.04) and con["raised_finish"]["gap"] == pytest.approx(0.05)
    sin = aplicar_campos(C.resolver(con), {**datos, "acabado_espesor": 0.0})
    assert "raised_finish" not in sin
