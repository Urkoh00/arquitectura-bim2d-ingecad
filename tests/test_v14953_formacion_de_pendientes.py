# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: pruebas de la formación de pendientes de la cubierta plana hacia sus cazoletas (v1.49.53).
import math
from collections import Counter

import pytest

from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_cad as CAD
from arquitectura_ingecad import cubiertas_formacion as F
from arquitectura_ingecad import cubiertas_pluviales as P
from arquitectura_ingecad import levels as L
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.exchange import build
from arquitectura_ingecad.geom import dominio_cubierta as D
from arquitectura_ingecad.geom.solids import face_volume
from tests.escenario_auditoria4 import Sesion


def _plana(contorno, cazoletas, pendiente=0.015, espesor=0.3, nivel="n"):
    m = C.crear_fuente(contorno, nivel_id=nivel, modo="flat", pendiente=0, espesor=espesor)
    m["formation"] = {"slope": pendiente,
                      "drains": [{"id": f"c{k}", "xy": list(p)} for k, p in enumerate(cazoletas, 1)]}
    return C.resolver(m)


def _caras(e):
    return [(f["outer"], f.get("holes", [])) if isinstance(f, dict) else (f[0], f[1]) for f in e["faces"]]


def test_dos_cazoletas_paños_limahoyas_y_limatesa():
    m = _plana([(0, 0), (12, 0), (12, 8), (0, 8)], [(3, 4), (9, 4)])
    facetas = m["solution"]["facets"]
    # Cada celda de 6 × 8 se ve desde su cazoleta: 4 lados partidos por el pie = 8 paños.
    assert len(facetas) == 16
    assert math.fsum(D.area(f["outer"]) for f in facetas) == pytest.approx(96)
    # Las esquinas quedan a 1,5 % × 5 m; las cazoletas, a la cota de arranque.
    assert F.espesor_maximo(m) == pytest.approx(0.075)
    for f in facetas:
        pendiente = math.hypot(*f["plane"]["gradient"])
        assert 0.015 - 1e-12 <= pendiente <= 0.015 * math.sqrt(2) + 1e-12
        assert C.cota(f["plane"], f["outer"][0]) == pytest.approx(0.0)   # el vértice es la cazoleta
    roles = Counter(a["rol"] for a in C.clasificar_aristas(m))
    assert roles["limatesa"] == 2 and roles["limahoya"] == 16 and roles["alero"] == 12
    limatesa = [a for a in C.clasificar_aristas(m) if a["rol"] == "limatesa"]
    assert all(a["a"][0] == pytest.approx(6) and a["b"][0] == pytest.approx(6) for a in limatesa)


def test_las_identidades_se_conservan_al_volver_a_resolver():
    m = _plana([(0, 0), (12, 0), (12, 8), (0, 8)], [(3, 4), (9, 4)])
    otra = C.resolver(m)
    assert [f["id"] for f in otra["solution"]["facets"]] == [f["id"] for f in m["solution"]["facets"]]


def test_volumen_con_la_cuña_de_la_formacion():
    m = _plana([(0, 0), (6, 0), (6, 6), (0, 6)], [(3, 3)], espesor=0.2)
    caras, volumen = C.solido(m)
    assert face_volume(caras) == pytest.approx(volumen, rel=1e-9)
    # Fondo horizontal a 0,20 m bajo las cazoletas; encima, la superficie interpolada.
    cuna = math.fsum(D.area(f["outer"]) * C.cota(f["plane"], D.centroide(f["outer"])) for f in m["solution"]["facets"])
    assert volumen == pytest.approx(36 * 0.2 + cuna, rel=1e-9)
    assert C.medir(m)["volumen_material"] == pytest.approx(volumen, rel=1e-9)
    assert min(p[2] for cara, _h in caras for p in cara) == pytest.approx(-0.2)


def test_cazoleta_junto_al_peto_y_contorno_en_l():
    contorno = [(0, 0), (10, 0), (10, 4), (5, 4), (5, 9), (0, 9)]
    m = _plana(contorno, [(10, 2), (2.5, 2), (2.5, 7)])   # la primera, contra el borde
    assert math.fsum(D.area(f["outer"]) for f in m["solution"]["facets"]) == pytest.approx(D.area(contorno))
    assert all(math.hypot(*f["plane"]["gradient"]) <= 0.015 * math.sqrt(2) + 1e-12 for f in m["solution"]["facets"])


def test_celda_que_no_se_ve_desde_su_cazoleta_y_datos_imposibles():
    contorno = [(0, 0), (10, 0), (10, 2), (2, 2), (2, 10), (0, 10)]
    with pytest.raises(ValueError, match="no se ve desde ella"):
        _plana(contorno, [(9, 1)])
    with pytest.raises(ValueError, match="fuera de la cubierta"):
        _plana(contorno, [(5, 5)])
    with pytest.raises(ValueError, match="15 %"):
        _plana([(0, 0), (4, 0), (4, 4), (0, 4)], [(2, 2)], pendiente=0.2)
    with pytest.raises(ValueError, match="mismo punto"):
        _plana([(0, 0), (4, 0), (4, 4), (0, 4)], [(2, 2), (2, 2)])


def test_aviso_de_pendiente_fuera_de_la_tabla_2_9():
    assert F.avisos(_plana([(0, 0), (4, 0), (4, 4), (0, 4)], [(2, 2)])) == []
    aviso, = F.avisos(_plana([(0, 0), (4, 0), (4, 4), (0, 4)], [(2, 2)], pendiente=0.08))
    assert "8,00 %" in aviso and "tabla 2.9" in aviso


def test_pluviales_una_cazoleta_y_su_bajante_por_punto_de_recogida():
    m = C.crear_fuente([(0, 0), (12, 0), (12, 8), (0, 8)], nivel_id="n", modo="flat", pendiente=0)
    m["formation"] = {"slope": 0.015, "drains": [{"id": "c1", "xy": [3, 4]}, {"id": "c2", "xy": [9, 4]}]}
    m["drainage"] = {**P.configuracion(), "ground_offset": -6.0}
    m = C.resolver(m)
    piezas = P.generar(m)
    assert Counter(p["role"] for p in piezas) == {"bajante": 2, "cazoleta": 2}
    medida = P.medir(m)
    assert medida["estado"] == "resuelto"
    assert [f["area"] for f in medida["tributarias"]] == pytest.approx([48, 48])
    assert {tuple(p["a"][:2]) for p in piezas} == {(3, 4), (9, 4)}
    # Una sola cazoleta en menos de 100 m²: la tabla 4.6 pide dos; la red queda pendiente,
    # pero la cubierta se sigue resolviendo.
    m["formation"]["drains"].pop()
    m = C.resolver(m)
    medida = P.medir(m)
    assert medida["estado"] == "pendiente" and "tabla 4.6" in medida["avisos"][0]


def test_orden_cazoleta_pone_quita_y_cada_punto_un_deshacer():
    from types import SimpleNamespace

    from arquitectura_ingecad.cubiertas_formacion_tools import CazoletaTool

    with Sesion() as s:
        m = C.crear_fuente([(0, 0), (12, 0), (12, 8), (0, 8)], nivel_id=L.load(s.d.doc)["active"],
                           modo="flat", pendiente=0, espesor=0.3)
        s.h.execute(CAD.crear(C.resolver(m)))
        avisos = []
        s.ctx.echo = avisos.append
        s.ctx.prompt = avisos.append
        s.ctx.services = SimpleNamespace(pick_entity=lambda p: None)
        CazoletaTool._valores.update(pendiente=F.PENDIENTE, quitar=False)
        t = CazoletaTool(s.ctx)
        t.start()
        t.on_option("Pendiente")
        assert t.wants_raw_text()
        t.on_option("2")
        t.on_point((3.0, 4.0))
        t.on_point((9.0, 4.0))
        t.on_point((30.0, 4.0))
        assert any("no está sobre una cubierta plana" in a for a in avisos)
        cubierta, = [e for e in s.d.doc.modelspace() if (metadata(e) or {}).get("kind") == "roof"]
        datos = metadata(cubierta)
        assert datos["formation"]["slope"] == pytest.approx(0.02)
        assert [c["xy"] for c in datos["formation"]["drains"]] == [[3, 4], [9, 4]]
        assert any("sube 0,100 m" in a for a in avisos)
        roof, = [e for e in build(s.d.doc)["elements"] if e["ifc_class"] == "IfcRoof"]
        assert face_volume(_caras(roof)) == pytest.approx(roof["volume"], rel=1e-9)
        formacion = roof["psets"]["ARQ_Cubierta"]["formacion_pendientes"]
        assert formacion["cazoletas"] == 2 and formacion["espesor_maximo"] == pytest.approx(0.1)
        t.on_option("Q")
        t.on_point((8.0, 4.0))
        assert [c["xy"] for c in metadata(cubierta)["formation"]["drains"]] == [[3, 4]]
        s.h.undo()
        assert len(metadata(cubierta)["formation"]["drains"]) == 2
        s.h.undo()
        s.h.undo()
        assert "formation" not in metadata(cubierta)


def test_la_ficha_cambia_la_pendiente_o_quita_la_formacion():
    from arquitectura_ingecad.cubiertas_ficha import aplicar_campos, campos

    m = _plana([(0, 0), (6, 0), (6, 6), (0, 6)], [(3, 3)])
    lista, datos = campos(m, {"levels": [{"id": "n", "name": "Planta"}], "active": "n"})
    assert datos["formacion"] == pytest.approx(0.015)
    assert aplicar_campos(m, {**datos, "formacion": 0.02})["formation"]["slope"] == pytest.approx(0.02)
    assert "formation" not in aplicar_campos(m, {**datos, "formacion": 0.0})


def test_peto_sobre_la_formacion():
    m = C.crear_fuente([(0, 0), (8, 0), (8, 6), (0, 6)], nivel_id="n", modo="flat", pendiente=0)
    m["formation"] = {"slope": 0.02, "drains": [{"id": "c1", "xy": [4, 3]}]}
    m["parapet"] = {"height": 1.0, "thickness": 0.2}
    m = C.resolver(m)
    celdas, _e, _i, coronacion, _f = C.celdas_peto(m)
    # Coronación a 1 m sobre lo más alto de la formación bajo el peto: sus esquinas.
    assert coronacion == pytest.approx(1.0 + F.espesor_maximo(m))
    assert F.espesor_maximo(m) == pytest.approx(0.02 * 5)
    assert all(abs(sup["gradient"][0]) + abs(sup["gradient"][1]) > 0 for _p, sup, _t in celdas)
    assert C.avisos_peto(m) == []


def test_en_planta_limas_y_cazoletas():
    with Sesion() as s:
        m = C.crear_fuente([(0, 0), (12, 0), (12, 8), (0, 8)], nivel_id=L.load(s.d.doc)["active"], modo="flat", pendiente=0)
        m["formation"] = {"slope": 0.015, "drains": [{"id": "c1", "xy": [3, 4]}, {"id": "c2", "xy": [9, 4]}]}
        s.h.execute(CAD.crear(C.resolver(m)))
        datos = [metadata(e) or {} for e in s.d.doc.modelspace()]
        assert sum(d.get("kind") == CAD.CAZOLETA for d in datos) == 6          # cuadrado y aspa, por dos
        # Las 16 limahoyas y las 2 limatesas interiores; el contorno lo dibuja la cubierta.
        assert sum(d.get("kind") == "roof_edge" for d in datos) == 18
