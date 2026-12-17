# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sección quebrada y cotas de alturas en alzados y secciones (v1.49.38).
import itertools
import math

import pytest

from arquitectura_ingecad import levels as L
from arquitectura_ingecad import slabs, vistas_arq
from arquitectura_ingecad import vistas_cotas as VC
from arquitectura_ingecad import vistas_quebrada as Q
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.geom import vistas as GV
from arquitectura_ingecad.vistas_estado import estados
from tests.escenario_auditoria4 import Sesion


def _caja(ident, x0, x1, y0, y1, z0, z1, clase="IfcWall"):
    a, b, c, d = (x0, y0), (x1, y0), (x1, y1), (x0, y1)
    caras = [[(*p, z0) for p in (a, d, c, b)], [(*p, z1) for p in (a, b, c, d)]]
    caras += [[(*p, z0), (*q, z0), (*q, z1), (*p, z1)] for p, q in ((a, b), (b, c), (c, d), (d, a))]
    return {"id": ident, "ifc_class": clase, "name": ident, "faces": [{"outer": f, "holes": []} for f in caras]}


def _area(anillo):
    return abs(GV._area2(anillo))


# --- Línea quebrada ----------------------------------------------------------------------

def test_el_trazo_endereza_y_guarda_tramos():
    trazo = Q.Trazo((0, 0), (4, 0))
    for punto in ((4.1, 2.0), (9.0, 2.3), (9.2, -1.0), (12.0, -1.1)):
        trazo.poner(punto)
    assert trazo.puntos == [(0, 0), (4, 0), (4, 2), (9, 2), (9, -1), (12, -1)]
    datos = trazo.datos((6.0, 8.0))
    assert datos["q"] == [12, 0] and datos["quiebros"] == [[4, 2], [9, -1]]
    assert trazo.datos((6.0, -3.0))["quiebros"] == [[4, -2], [9, 1]]
    trazo.poner((12.1, 3.0))
    with pytest.raises(ValueError, match="salto"):
        trazo.datos((0, 9))
    assert trazo.retroceder() and trazo.completo
    with pytest.raises(ValueError, match="retroceder"):
        trazo.poner((5.0, -1.2))


@pytest.mark.parametrize("texto,valor", (("4,50:1,20; 8:0", [[4.5, 1.2], [8, 0]]), ("Recta", []), ("", []), ("3:-1.5", [[3, -1.5]])))
def test_texto_de_los_quiebros(texto, valor):
    assert Q.leer(texto) == valor and Q.leer(Q.mostrar(valor)) == valor


@pytest.mark.parametrize("malo", ([[0, 1]], [[12, 1]], [[5, 0]], [[6, 1], [5, 2]], [[4, 1], [6, 1]], [[float("nan"), 1]]))
def test_quiebros_imposibles(malo):
    with pytest.raises(ValueError):
        GV.CamaraQuebrada((0, 0), (12, 0), (0, 5), malo)


@pytest.mark.parametrize("grados,origen,lado", list(itertools.product((0.0, 37.0), ((0.0, 0.0), (702345.1, 4301234.5)), (1, -1))))
def test_cada_tramo_es_su_seccion_recta_puesta_en_su_sitio(grados, origen, lado):
    c, s = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    poner = lambda x, y: (origen[0] + x * c - y * s, origen[1] + x * s + y * c)
    elementos = [_caja("a", 1, 2, -3, 6, 0, 3), _caja("b", 5, 6, 1, 8, 0, 2.5), _caja("suelo", -1, 13, -6, 9, -0.3, 0, "IfcSlab")]
    for e in elementos:
        for cara in e["faces"]:
            cara["outer"] = [(*poner(p[0], p[1]), p[2]) for p in cara["outer"]]
    quiebros = [[4.0, 2.0], [9.0, -1.0]]
    cam = GV.CamaraQuebrada(poner(0, 0), poner(12, 0), poner(0, 5 * lado), quiebros)
    entera = GV.vista(elementos, cam)
    suma = 0.0
    for s0, s1, t in Q.tramos(quiebros, 12.0):
        recta = GV.vista(elementos, GV.Camara(poner(s0, t * lado), poner(s1, t * lado), poner(s0, (t + 5) * lado)))
        suma += sum(_area(r) for k in recta["cortes"] for r in k["anillos"])
    assert sum(_area(r) for k in entera["cortes"] for r in k["anillos"]) == pytest.approx(suma, abs=1e-6)
    assert entera["largo"] == pytest.approx(12.0)


def test_los_saltos_no_se_dibujan_y_las_lineas_siguen():
    elementos = [_caja("suelo", -1, 13, -6, 9, -0.3, 0, "IfcSlab"), _caja("muro", 3, 5, -6, 9, 0, 3), _caja("fondo", -1, 13, 10, 11, 0, 4)]
    vista = GV.vista(elementos, GV.CamaraQuebrada((0, 0), (12, 0), (0, 5), [[4.0, 2.0], [8.0, 0.5]]))
    contornos = [c for k in vista["cortes"] for c in k["contornos"]]
    for puntos, cerrado in contornos:
        lados = list(zip(puntos, puntos[1:] + (puntos[:1] if cerrado else [])))
        assert not [1 for a, b in lados if abs(a[0] - b[0]) < 1e-9 and min(abs(a[0] - 4), abs(a[0] - 8)) < 1e-6]
    largo = lambda quien: sum(math.dist(a, b) for k in vista["cortes"] if k["id"] == quien for p, c in k["contornos"]
                              for a, b in zip(p, p[1:] + (p[:1] if c else [])))
    assert largo("suelo") == pytest.approx(2 * 12 + 2 * 0.3)
    assert largo("muro") == pytest.approx(2 * 2 + 2 * 3)
    # la coronación del muro del fondo es una sola línea, no tres
    arriba = [(a, b) for a, b, _q in vista["vistos"] if abs(a[1] - 4) < 1e-9 and abs(b[1] - 4) < 1e-9]
    assert len(arriba) == 1 and abs(arriba[0][0][0] - arriba[0][1][0]) == pytest.approx(12.0)


def test_lo_que_solo_esta_a_un_lado_del_salto_si_se_cierra():
    vista = GV.vista([_caja("muro", 3, 5, -1, 1, 0, 3)], GV.CamaraQuebrada((0, 0), (12, 0), (0, 5), [[4.0, 2.0]]))
    (corte,) = vista["cortes"]
    assert corte["contornos"] == [(corte["anillos"][0], True)]


# --- En el dibujo ------------------------------------------------------------------------

def _casa(s):
    cat = L.load(s.d)
    baja, alta = cat["levels"][0]["id"], "n1"
    cat["levels"].append({"id": alta, "name": "Planta primera", "elevation": 3.0})
    s.h.execute(L.StoreCatalog(cat))
    esquinas = [(0, 0), (10, 0), (10, 8), (0, 8)]
    muros = []
    for nivel, cota in ((baja, 0.0), (alta, 3.0)):
        nombre = "Planta baja" if nivel == baja else "Planta primera"
        for a, b in zip(esquinas, esquinas[1:] + esquinas[:1]):
            muros.append(s.muro(a, b, 0.3, 2.7, base=cota, level_id=nivel, level=nombre))
    from arquitectura_ingecad.architectural_v10 import create_opening

    for muro, base, alto in ((muros[0], 1.0, 1.2), (muros[4], 0.9, 1.3)):
        s.aplicar(create_opening(muro, 3.0, 1.2, base, alto, "ventana"))
    for cota in (0.0, 3.0, 6.0):
        slabs.apply_new(s.ctx, [(-0.15, -0.15), (10.15, -0.15), (10.15, 8.15), (-0.15, 8.15)], thickness=0.3, top_offset=cota)
    return muros


def _vista(s, tipo="seccion", **extra):
    datos = {"tipo": tipo, "nombre": "A", "p": [-1, 4], "q": [11, 4], "lado": [5, 9], "profundidad": None,
             "insert": [30, 0], **extra}
    if tipo == "alzado":
        datos.update(p=[-1, -3], q=[11, -3], lado=[5, 4])
    return vistas_arq.generar(s.ctx, datos)


def _cotas(s):
    return [e for e in s.de_clase("arq_view_detail") if metadata(e)["role"] == "cota"]


QUIEBROS = [[4.0, -3.0], [8.0, 2.0]]


def test_la_seccion_quebrada_se_dibuja_se_sigue_y_se_deshace():
    from core import actions

    from arquitectura_ingecad.vistas_edicion import aplicar

    with Sesion() as s:
        _casa(s)
        fondo = len(s.entidades())
        vista = _vista(s, quiebros=QUIEBROS)
        datos = metadata(vista.ancla)
        assert datos["quiebros"] == QUIEBROS and vista.resumen["cortados"] >= 7
        (_a, _d, estado), = estados(s.d.doc)
        assert estado["estado"] == "al día", estado
        guia, = [e for e in s.de_clase("arq_view_detail") if metadata(e)["role"] == "guia"]
        assert [tuple(p) for p in guia.get_points("xy")] == [(-1, 4), (3, 4), (3, 1), (7, 1), (7, 6), (11, 6)]
        # mover y girar la guía entera
        contenido = list(s.d.doc.groups.get("ARQGUIA_" + datos["id"]))
        s.h.execute(actions.move_entities(contenido, 0.0, -0.5))
        assert metadata(vista.ancla)["p"] == pytest.approx([-1, 3.5]) and metadata(vista.ancla)["quiebros"] == QUIEBROS
        s.h.undo()
        assert metadata(vista.ancla)["p"] == pytest.approx([-1, 4])
        contenido = list(s.d.doc.groups.get("ARQGUIA_" + datos["id"]))
        s.h.execute(actions.rotate_entities(contenido, (5, 4), 90.0))
        girada = metadata(vista.ancla)
        assert girada["p"] == pytest.approx([5, -2]) and sum(girada["quiebros"], []) == pytest.approx(sum(QUIEBROS, []))
        s.h.undo()
        # la mirada contraria conserva la línea
        aplicar(s.ctx, vista.ancla, {"accion": "invertir"})
        guia, = [e for e in s.de_clase("arq_view_detail") if metadata(e)["role"] == "guia"]
        assert metadata(vista.ancla)["quiebros"] == [[4.0, 3.0], [8.0, -2.0]]
        assert tuple(guia.get_points("xy")[2]) == pytest.approx((3, 1))
        s.h.undo()
        aplicar(s.ctx, vista.ancla, {"accion": "editar", "quiebros": "Recta"})
        assert "quiebros" not in metadata(vista.ancla)
        s.h.undo()
        s.h.undo()
        assert len(s.entidades()) == fondo


def test_los_agarres_mueven_saltos_y_tramos():
    from arquitectura_ingecad.vistas_guias import AgarresVista

    with Sesion() as s:
        _casa(s)
        vista = _vista(s, quiebros=QUIEBROS)
        guia, = [e for e in s.de_clase("arq_view_detail") if metadata(e)["role"] == "guia"]
        agarres = AgarresVista()
        papeles = {a[2]: a[:2] for a in agarres.grips(guia)}
        assert papeles["arq_vista_salto_0"] == pytest.approx((3, 2.5)) and papeles["arq_vista_tramo_1"] == pytest.approx((9, 6))
        assert papeles["arq_vista_fin"] == pytest.approx((11, 6))
        s.h.execute(agarres.drop(s.ctx, guia, 0, "arq_vista_salto_0", (2.0, 7.0)))
        assert sum(metadata(vista.ancla)["quiebros"], []) == pytest.approx([3.0, -3.0, 8.0, 2.0])
        guia, = [e for e in s.de_clase("arq_view_detail") if metadata(e)["role"] == "guia"]
        s.h.execute(agarres.drop(s.ctx, guia, 0, "arq_vista_fin", (12.0, 6.0)))
        assert metadata(vista.ancla)["q"] == pytest.approx([12, 4])
        guia, = [e for e in s.de_clase("arq_view_detail") if metadata(e)["role"] == "guia"]
        s.h.execute(agarres.drop(s.ctx, guia, 0, "arq_vista_salto_1", (1.0, 4.0)))
        assert "Vista sin modificar" in s.avisos[-1]


def test_seccionarq_quebrada_por_puntos():
    from core import commands  # noqa: F401
    from tools.base import Tool

    seccion, alzado = vistas_arq.crear_herramientas(Tool)
    with Sesion() as s:
        _casa(s)
        s.ctx.prompt, s.ctx.finish, s.ctx.services = (lambda _t: None), (lambda: None), None
        orden = seccion(s.ctx)
        orden.start()
        assert orden.on_option("cOtas=No") and orden.on_option("Quebrada")
        for punto in ((-1, 4), (3, 4), (3.1, 1), (7, 1.1), (7, 6), (6.0, 6.0)):
            orden.overlay(punto)
            orden.on_point(punto)
        assert "retroceder" in s.avisos[-1]
        orden.on_enter()
        assert "salto" in s.avisos[-1]
        orden.on_point((11, 6))
        orden.on_enter()
        orden.on_point((5, 20))
        assert orden.preview_segments((30, 0)) and orden.overlay((30, 0))["chosen"]
        orden.on_point((30, 0))
        (_ancla, datos), = vistas_arq.vistas(s.d.doc)
        assert sum(datos["quiebros"], []) == pytest.approx(sum(QUIEBROS, [])) and datos["cotas_alturas"] == list(VC.FILAS)
        otra = alzado(s.ctx)
        otra.start()
        assert otra.con_cotas and not otra.on_option("Quebrada")


# --- Cotas de alturas --------------------------------------------------------------------

def _filas(s, vista):
    from arquitectura_ingecad.exchange import build

    datos = metadata(vista.ancla)
    _d, _cam, resultado, _h = vistas_arq.calcular(s.d.doc, datos)
    return dict(VC.filas(datos["cotas_alturas"], resultado, build(s.d.doc)["elements"], L.load(s.d)["levels"],
                         seccion=datos["tipo"] == "seccion"))


def test_que_se_acota_en_un_alzado_y_en_una_seccion():
    with Sesion() as s:
        _casa(s)
        alzado = _filas(s, _vista(s, "alzado", cotas_alturas=list(VC.FILAS)))
        assert alzado["huecos"] == pytest.approx([0.0, 1.0, 2.2, 3.9, 5.2, 6.0])
        assert alzado["niveles"] == pytest.approx([0.0, 3.0, 6.0]) and alzado["total"] == pytest.approx([0.0, 6.0])
        # por detrás no hay huecos: no se acotan los de la otra fachada
        detras = _vista(s, nombre="C", tipo="alzado", insert=[90, 0])
        datos = {**metadata(detras.ancla), "p": [11, 11], "q": [-1, 11], "lado": [5, 4], "cotas_alturas": ["huecos"]}
        from arquitectura_ingecad.exchange import build
        resultado = vistas_arq.calcular(s.d.doc, datos)[2]
        assert VC.filas(["huecos"], resultado, build(s.d.doc)["elements"], [], seccion=False) == []
        # por la ventana: las caras de los forjados dan las alturas libres
        seccion = _filas(s, _vista(s, nombre="B", p=[3.6, -1], q=[3.6, 9], lado=[9, 4], cotas_alturas=["niveles"]))
        assert seccion == {"niveles": pytest.approx([-0.3, 0.0, 2.7, 3.0, 5.7, 6.0])}


def test_cotasvista_pone_cambia_y_quita_y_la_vista_sigue_al_dia():
    from arquitectura_ingecad.vistas_cotas_tools import CotasVistaTool

    with Sesion() as s:
        muros = _casa(s)
        _vista(s, "alzado")
        _vista(s, nombre="B", insert=[60, 0])
        antes = len(s.entidades())
        assert VC.CAPA not in s.d.doc.layers
        s.ctx.prompt, s.ctx.finish, s.ctx.services = (lambda _t: None), (lambda: None), None
        orden = CotasVistaTool(s.ctx)
        orden.start()
        orden.on_option("toDas")
        textos = [e.dxf.text for e in _cotas(s) if e.dxftype() == "TEXT"]
        assert "6,00" in textos and "1,20" in textos and "2,70" in textos
        assert all(e["estado"] == "al día" for _a, _d, e in estados(s.d.doc)), [e for *_x, e in estados(s.d.doc)]
        s.h.undo()
        assert len(s.entidades()) == antes and not _cotas(s) and VC.CAPA not in s.d.doc.layers
        s.h.redo()
        assert _cotas(s)
        # cambia el edificio: quedan obsoletas y Actualizar las rehace
        from arquitectura_ingecad.architectural_v10 import edit_wall
        s.aplicar(edit_wall(muros[4], height=3.5), kind="wall")
        assert "obsoleta" in {e["estado"] for *_x, e in estados(s.d.doc)}
        vistas_arq.actualizar(s.ctx)
        assert "6,50" in [e.dxf.text for e in _cotas(s) if e.dxftype() == "TEXT"]
        orden.start()
        orden.on_option("Quitar")
        orden.on_option("toDas")
        assert not _cotas(s) and all(VC.CLAVE not in d for _a, d in vistas_arq.vistas(s.d.doc))


def test_las_cotas_no_se_pisan_con_el_dibujo_ni_entre_filas():
    cadenas = [("huecos", [0.0, 1.0, 1.1, 3.0]), ("total", [0.0, 3.0])]
    lineas, textos = VC.trazos(cadenas, -1.0, 0.125)
    assert max(p[0] for a, b in lineas for p in (a, b)) < -1.0
    assert [t for t, _p, _g in textos] == ["1,00", "0,10", "1,90", "3,00"]
    assert [g for _t, _p, g in textos] == [90.0, 0.0, 90.0, 90.0]
    # el texto tumbado de la primera fila no llega a la línea de la segunda
    assert textos[1][1][0] - 4 * 0.125 * 0.75 > lineas[-1][1][0] - 0.125


@pytest.mark.parametrize("valor,esperado", (("", []), ("todas", list(VC.FILAS)), ("total+huecos", ["huecos", "total"]), (None, [])))
def test_eleccion_de_filas(valor, esperado):
    assert VC.leer(valor) == esperado
    with pytest.raises(ValueError):
        VC.leer("otra")


def test_las_vistas_de_siempre_no_cambian():
    """Sin quiebros ni cotas, los datos y la huella son los de la versión anterior."""
    with Sesion() as s:
        _casa(s)
        datos = metadata(_vista(s).ancla)
        assert not {"quiebros", "cotas_alturas"} & datos.keys() and datos["version"] == 7
