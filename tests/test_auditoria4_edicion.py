# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: órdenes nativas sobre pilares metálicos, carpinterías y rejillas; escaleras en UTM.
import math
import time

import pytest
from core import actions
from core.actions import CopyEntitiesCommand, TransformCommand
from ezdxf.math import Matrix44

from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import escaleras, grids
from arquitectura_ingecad.sections import parse_section
from tests.escenario_auditoria4 import Sesion, giro_utm

PERFILES = ["HEB 200", "IPE 200", "UPN 120", "2UPN 160 cajon"]


def medidas(sesion, clase="IfcColumn"):
    salida = []
    for e in sesion.contrato()["elements"]:
        if e["ifc_class"] == clase:
            ejes = list(zip(*(p for cara in e["faces"] for p in cara["outer"])))
            salida.append(tuple(max(eje) - min(eje) for eje in ejes))
    return salida


@pytest.mark.parametrize("perfil", PERFILES)
def test_un_perfil_con_cajeado_se_exporta_igual_y_deprisa_en_utm(perfil):
    with Sesion() as s:
        s.pilar((1, 1), **parse_section(perfil), cover=0.07)
        def resumen():
            inicio = time.perf_counter()
            elementos = s.contrato()["elements"]
            return sorted((e["ifc_class"], e["volume"], e["plan_area"]) for e in elementos), \
                time.perf_counter() - inicio
        local, _ = resumen()
        for giro in (0, 27.3):
            s.h.execute(TransformCommand("T", s.entidades(), giro_utm(giro)))
            lejos, tardanza = resumen()
            s.h.undo()
            assert [x[0] for x in lejos] == [x[0] for x in local]
            for a, b in zip(local, lejos):
                assert a[1:] == pytest.approx(b[1:], abs=1e-6)
            assert tardanza < 20            # antes no terminaba


@pytest.mark.parametrize("perfil", PERFILES)
def test_escala_conserva_el_perfil_de_catalogo_y_avisa(perfil):
    with Sesion() as s:
        s.pilar((1, 1), **parse_section(perfil))
        antes = medidas(s)[0]
        s.h.execute(TransformCommand("T", s.entidades(), Matrix44.scale(2, 2, 2)))
        despues = medidas(s)[0]
        assert despues[:2] == pytest.approx(antes[:2], abs=1e-6)
        assert despues[2] == pytest.approx(2 * antes[2])
        datos = s.datos("column")[0]
        assert datos["profile"] == parse_section(perfil)["profile"]
        assert datos["center"] == pytest.approx([2, 2])
        s.h.undo()
        assert medidas(s)[0] == pytest.approx(antes)


def test_un_pilar_rectangular_si_se_escala():
    with Sesion() as s:
        s.pilar((0, 0), width=.3, depth=.5)
        s.h.execute(TransformCommand("T", s.entidades(), Matrix44.scale(2, 2, 2)))
        assert medidas(s)[0] == pytest.approx((.6, 1., 5.4))


HUECOS = {
    "puerta doble": ("door", dict(leaves=2, leaf=.9, main_leaf="left")),
    "puerta simple": ("door", dict(leaves=1)),
    "ventana de dos hojas": ("window", dict(leaves=2, operation="SIDEHUNG")),
    "oscilobatiente": ("window", dict(leaves=1, operation="TILTANDTURN")),
    "corredera": ("window", dict(leaves=2, operation="SLIDING")),
}


@pytest.mark.parametrize("nombre", HUECOS)
def test_simetria_refleja_la_carpinteria_exactamente(nombre):
    clase, opciones = HUECOS[nombre]
    th = math.radians(20)
    espejo = Matrix44.z_rotate(-th) @ Matrix44.scale(1, -1, 1) @ Matrix44.z_rotate(th)
    with Sesion() as s:
        muro = s.muro((0, 0), (5, 0), .2)
        puerta = clase == "door"
        s.aplicar(A.create_opening(muro, 1, 1.6 if puerta else 1.5, 0 if puerta else 1,
                                   2.1 if puerta else 1.2, kind=clase, **opciones), kind="opening")
        def vertices():
            e = next(e for e in s.contrato()["elements"] if e["ifc_class"] in ("IfcDoor", "IfcWindow"))
            return [p for cara in e["faces"] for p in cara["outer"]]
        esperados = [espejo.transform(p) for p in vertices()]
        s.h.execute(actions.mirror_entities(s.entidades(), (0, 0), (math.cos(th), math.sin(th)), keep_source=False))
        obtenidos = vertices()
        assert len(obtenidos) == len(esperados)
        for p in esperados:
            assert min(math.dist(p, q) for q in obtenidos) < 1e-6
        s.h.undo()


def rejilla(s):
    s.ctx.execute(grids.create_grid((20, 0), {"x": "2x4", "y": "2x3"}))
    grids.place_columns(s.ctx, {"shape": "rect", "width": .3, "depth": .3, "height": 2.7, "base": 0.0})


def rejillas(s):
    c = grids.contract(s.d.doc)
    return [sorted(e["label"] for e in g["axes"]) for g in c["grids"]], c["column_links"]


def test_copiar_un_edificio_con_su_rejilla_crea_otra_rejilla_con_sus_pilares():
    marcas = ["1", "2", "3", "A", "B", "C"]
    with Sesion() as s:
        s.muro((0, 0), (5, 0))
        rejilla(s)
        antes = s.foto()
        s.h.execute(CopyEntitiesCommand(s.entidades(), Matrix44.translate(50, 0, 0)))
        for _ in range(2):                          # al copiar y al rehacer
            ejes, enlaces = rejillas(s)
            assert ejes == [marcas, marcas] and len(enlaces) == 18
            assert len({(e["u"], e["v"]) for e in enlaces}) == 18
            assert all(math.hypot(*e["offset"]) < 1e-6 for e in enlaces)
            assert len(s.contrato()["elements"]) == 20
            s.h.undo()
            assert s.foto() == antes
            s.h.redo()


def test_copiar_un_eje_lo_anade_a_su_rejilla_con_una_marca_libre():
    with Sesion() as s:
        rejilla(s)
        eje = next(e for e, m in grids.axes(s.d.doc) if m["label"] == "3")
        s.h.execute(CopyEntitiesCommand([eje], Matrix44.translate(2, 0, 0)))
        ejes, enlaces = rejillas(s)
        assert ejes == [["1", "2", "3", "4", "A", "B", "C"]] and len(enlaces) == 9


def test_una_edicion_que_falla_a_medias_no_deja_rastro(monkeypatch):
    from arquitectura_ingecad import architectural
    with Sesion() as s:
        eje = s.muro((0, 0), (5, 0))
        antes, puntos = MD.metadata(eje), list(eje.get_points("xyb"))
        original, llamadas = architectural.guardar_datos_bim, []
        def falla(espacio, entidad, registro):
            llamadas.append(registro)
            original(espacio, entidad, registro)
            if len(llamadas) == 1:
                raise RuntimeError("fallo inyectado")
            return entidad
        monkeypatch.setattr(architectural, "guardar_datos_bim", falla)
        orden = A.EditArchitecturalCommand(eje, {**antes, "height": 9.0}, points=[(1, 1), (6, 1)])
        with pytest.raises(RuntimeError):
            orden.do(s.d)
        assert MD.metadata(eje) == antes
        assert list(eje.get_points("xyb")) == puntos


def test_el_area_de_la_escalera_no_depende_de_las_coordenadas():
    poligono = [(0, 0), (1.2, 0), (1.2, .28), (0, .28)]
    lejos = [(x + 702345.678, y + 4301234.567) for x, y in poligono]
    assert escaleras._area(poligono) == pytest.approx(.336)
    assert escaleras._area(lejos) == pytest.approx(.336, abs=1e-9)
