# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: LINEASAMURO lee igual un plano y el mismo plano en bloques reflejados, girados o anidados.
import math

import ezdxf
import pytest
from ezdxf.math import Matrix44

from arquitectura_ingecad import conversion_normal as N
from arquitectura_ingecad import conversion_plan as P
from tests.escenario_auditoria4 import Sesion

HOJA = .885
ROLES = {"MURO": "muros", "PUERTAS": "puertas", "VENTANAS": "ventanas", "PILAR": "pilares"}


def nuevo():
    doc = ezdxf.new(setup=True)
    doc.header["$INSUNITS"] = 6
    for capa in ROLES:
        doc.layers.new(capa)
    return doc


def puerta(b, tipo, x=1.0, y=.15, capa="PUERTAS"):
    g = {"layer": capa}
    if tipo == "simple":
        b.add_line((x, y), (x, y + HOJA), dxfattribs=g)
        b.add_arc((x, y), HOJA, 0, 90, dxfattribs=g)
    elif tipo == "doble":
        h = HOJA / 2
        for cx, a0, a1 in ((x, 0, 90), (x + HOJA, 90, 180)):
            b.add_line((cx, y), (cx, y + h), dxfattribs=g)
            b.add_arc((cx, y), h, a0, a1, dxfattribs=g)
    elif tipo == "corredera":
        for a, c, f in ((x, x + .47, y - .20), (x + .415, x + HOJA, y - .14)):
            b.add_lwpolyline([(a, f), (c, f), (c, f + .04), (a, f + .04)], close=True, dxfattribs=g)


def vivienda(b, hoja="simple", muros="lineas", pilar=False):
    """8 × 5 m con un tabique, una puerta y una ventana."""
    g = {"layer": "MURO"}
    anillos = [[(1., -.15), (-.15, -.15), (-.15, 5.15), (8.15, 5.15), (8.15, -.15), (1.885, -.15), (1.885, .15),
                (3.95, .15), (3.95, 4.85), (.15, 4.85), (.15, .15), (1., .15)],
               [(4.05, .15), (7.85, .15), (7.85, 4.85), (4.05, 4.85)]]
    for puntos in anillos:
        if muros == "lineas":
            for p, q in zip(puntos, puntos[1:] + puntos[:1]):
                b.add_line(p, q, dxfattribs=g)
        else:
            b.add_lwpolyline(puntos, close=True, dxfattribs=g)
    if hoja:
        puerta(b, hoja)
    if pilar:
        b.add_solid([(5, 2), (5.4, 2), (5, 2.3), (5.4, 2.3)], dxfattribs={"layer": "PILAR"})


def analizar(doc, roles=ROLES, caja=60):
    return P.analyse(doc, (-caja, -caja), (caja, caja), P.Classification(dict(roles)))


def mundo(plan):
    """Lo leído, en puntos del dibujo: muros, y por hueco su centro, clase, bisagra y lado."""
    muros = sorted(tuple(sorted((tuple(round(v, 4) + 0.0 for v in a), tuple(round(v, 4) + 0.0 for v in b)))) + (round(t, 4),)
                   for a, b, t in plan.result[0])
    huecos = []
    for (k, pos, ancho, clase, bisagra, lado), datos in zip(plan.result[1], plan.opening_details):
        a, b, _t = plan.result[0][k]
        u = [(b[i] - a[i]) / math.dist(a, b) for i in (0, 1)]
        centro = [a[i] + u[i] * pos for i in (0, 1)]
        jamba = [round(centro[i] + u[i] * ancho / 2 * bisagra, 4) + 0.0 for i in (0, 1)]
        frente = [round(v * lado, 4) + 0.0 for v in (-u[1], u[0])] if clase == "door" else None
        huecos.append((clase, round(ancho, 4), jamba if clase == "door" else None, frente,
                       datos.get("leaves"), datos.get("operation")))
    return muros, sorted(huecos, key=repr)


def transformado(plan_base, m):
    """El plano de referencia dibujado ya con la transformación, sin bloques."""
    doc = nuevo()
    base = nuevo()
    plan_base(base.modelspace())
    from core.actions import transform_entity
    for e in base.modelspace():
        doc.modelspace().add_foreign_entity(e.copy())
    for e in list(doc.modelspace()):
        transform_entity(e, m)
        llano = N.en_planta(e)
        if llano is not e:
            doc.modelspace().delete_entity(e)
            doc.modelspace().add_entity(llano)
    return doc


INSERCIONES = {
    "normal": {}, "espejo en X": {"xscale": -1}, "espejo en Y": {"yscale": -1},
    "espejo en ambos": {"xscale": -1, "yscale": -1}, "girado": {"rotation": 27.3},
    "espejo y giro": {"xscale": -1, "rotation": 27.3},
}


def matriz(datos):
    return (Matrix44.scale(datos.get("xscale", 1), datos.get("yscale", 1), 1)
            @ Matrix44.z_rotate(math.radians(datos.get("rotation", 0))) @ Matrix44.translate(3, 2, 0))


@pytest.mark.parametrize("muros", ["lineas", "polilineas"])
@pytest.mark.parametrize("hoja", ["simple", "doble", "corredera"])
@pytest.mark.parametrize("insercion", INSERCIONES)
def test_la_vivienda_en_bloque_se_lee_igual_que_suelta(insercion, hoja, muros):
    datos = INSERCIONES[insercion]
    doc = nuevo()
    vivienda(doc.blocks.new("VIV"), hoja, muros)
    doc.modelspace().add_blockref("VIV", (3, 2), dxfattribs=datos)
    plan = analizar(doc)
    assert len(plan.result[0]) == 5
    esperado = analizar(transformado(lambda m: vivienda(m, hoja, muros), matriz(datos)))
    assert mundo(plan) == mundo(esperado)
    (hueco,) = mundo(plan)[1]
    assert hueco[0] == "door" and hueco[1] == pytest.approx(HOJA)
    assert hueco[4] == (1 if hoja == "simple" else 2)
    assert not any("plano XY" in aviso for aviso in plan.warnings)


@pytest.mark.parametrize("insercion", INSERCIONES)
def test_la_bisagra_queda_donde_esta_dibujada(insercion):
    """El giro tiene su centro en la jamba: comprobación directa, sin otro plano."""
    datos = INSERCIONES[insercion]
    doc = nuevo()
    vivienda(doc.blocks.new("VIV"), "simple", "polilineas")
    doc.modelspace().add_blockref("VIV", (3, 2), dxfattribs=datos)
    (_clase, _ancho, jamba, frente, *_resto), = mundo(analizar(doc))[1]
    m = matriz(datos)
    assert math.dist(jamba, tuple(m.transform((1, 0, 0)))[:2]) < .02
    assert math.dist(frente, tuple(m.transform_direction((0, 1, 0)))[:2]) < 1e-3


def test_bloque_dentro_de_bloque_reflejado_dos_veces():
    doc = nuevo()
    puerta(doc.blocks.new("P"), "simple", 0, 0, "0")
    viv = doc.blocks.new("VIV")
    vivienda(viv, None, "polilineas")
    viv.add_blockref("P", (1.885, .15), dxfattribs={"xscale": -1, "layer": "PUERTAS"})
    doc.modelspace().add_blockref("VIV", (0, 0), dxfattribs={"xscale": -1})
    plan = analizar(doc)
    (clase, _ancho, jamba, frente, hojas, _op), = mundo(plan)[1]
    assert (clase, hojas) == ("door", 1)
    assert math.dist(jamba, (-1.885, 0)) < .02 and frente == [0.0, 1.0]


def test_pilares_y_muros_curvos_reflejados():
    doc = nuevo()
    b = doc.blocks.new("VIV")
    vivienda(b, "simple", "polilineas", pilar=True)
    for radio in (3.0, 3.2):
        b.add_arc((20, 0), radio, 20, 110, dxfattribs={"layer": "MURO"})
    doc.modelspace().add_blockref("VIV", (0, 0), dxfattribs={"xscale": -1})
    plan = analizar(doc)
    assert len(plan.result[3]) == 1
    a, b_, espesor, _bulge = plan.result[3][0]
    assert espesor == pytest.approx(.2)
    assert {round(math.dist(p, (-20, 0)), 3) for p in (a, b_)} == {3.1}
    assert sorted(round(math.degrees(math.atan2(p[1], p[0] + 20))) for p in (a, b_)) == [70, 160]
    assert len([v for v in plan.result[2] if v.dxf.layer == "COLUMN"]) == 1 or plan.result[4]


def test_la_fuente_no_se_modifica_y_el_resto_se_cuenta_por_capa():
    doc = nuevo()
    msp = doc.modelspace()
    vivienda(msp, "simple", "lineas")
    arco = msp.add_arc((-3, 0), 1, 0, 90, dxfattribs={"layer": "PUERTAS", "extrusion": (0, 0, -1)})
    for _ in range(2):
        msp.add_circle((0, 0), 1, dxfattribs={"layer": "MURO", "extrusion": (0, 1, 0)})
    plan = analizar(doc)
    assert tuple(arco.dxf.extrusion) == (0, 0, -1) and tuple(arco.dxf.center) == (-3, 0, 0)
    assert any("fuera del plano XY" in a and "2 en la capa MURO" in a for a in plan.warnings)


def test_un_bloque_deformado_conserva_la_puerta_y_avisa():
    doc = nuevo()
    vivienda(doc.modelspace(), None, "lineas")
    b = doc.blocks.new("P")
    b.add_line((0, 0), (0, 1), dxfattribs={"layer": "0"})
    b.add_arc((0, 0), 1, 0, 90, dxfattribs={"layer": "0"})
    for escala_x, x in ((HOJA, 1.0), (-HOJA, 1.885)):
        ref = doc.modelspace().add_blockref("P", (x, .15), dxfattribs={
            "xscale": escala_x, "yscale": .95, "layer": "PUERTAS"})
        plan = analizar(doc)
        (clase, _ancho, jamba, frente, hojas, _op), = mundo(plan)[1]
        assert (clase, hojas, frente) == ("door", 1, [0.0, 1.0])
        assert math.dist(jamba, (x, 0)) < .02
        assert any("hoja aproximada" in a for a in plan.warnings)
        doc.modelspace().delete_entity(ref)


def test_una_elipse_muy_deformada_no_se_toma_por_puerta():
    doc = nuevo()
    e = doc.modelspace().add_ellipse((0, 0), (1, 0), .6, 0, math.pi / 2)
    assert N.giro_aproximado(e) is None
    assert N.giro_aproximado(doc.modelspace().add_ellipse((0, 0), (1, 0), .95)) is None


def test_confirmar_deshacer_y_rehacer_una_vivienda_reflejada():
    with Sesion() as s:
        doc = s.d.doc
        doc.header["$INSUNITS"] = 6
        for capa in ROLES:
            doc.layers.new(capa)
        vivienda(doc.blocks.new("VIV"), "simple", "polilineas")
        doc.modelspace().add_blockref("VIV", (0, 0), dxfattribs={"xscale": -1})
        plan = analizar(doc)
        assert P.commit(s.ctx, plan)
        def resumen():
            return len(s.de_clase("wall")), [(m["type"], m["leaves"]) for m in s.datos("opening")]
        assert resumen() == (5, [("door", 1)])
        s.h.undo()
        assert resumen() == (0, [])
        s.h.redo()
        assert resumen() == (5, [("door", 1)])


def test_dos_lecturas_del_mismo_hueco_comparten_clave():
    from arquitectura_ingecad.conversion_openings import Reader
    lector = Reader([], [], [])
    limite = 1.0000005                       # frontera de redondeo a 6 decimales
    assert lector.clave((limite - 1e-10, 2), .9) == lector.clave((limite + 1e-10, 2), .9)
    assert lector.clave((1, 2), .9) != lector.clave((1.001, 2), .9)
    assert lector.arc_token((1, 2), .9, 0, 1)[0] == lector.arc_token((1, 2 + 1e-9), .9, 0, 1)[0]
    assert lector.line_token((0, 0, 1, 0)) == lector.line_token((1, 1e-9, 0, 0))
