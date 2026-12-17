# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: LINEASAMURO: huecos sobre muro continuo, capas en otros idiomas, peldaños, muros de trazo grueso y corrección con clic (v1.49.34).
import math
import random
from collections import Counter

import ezdxf
import pytest

from arquitectura_ingecad import conversion_plan as C
from arquitectura_ingecad.conversion_capas import rol_de_capa
from arquitectura_ingecad.conversion_trazos import peldanos
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session

LUGARES = [(0.0, (0.0, 0.0)), (27.3, (702345.12, 4301234.56))]


class Plano:
    """Vivienda de 12 × 8 m: fachada de 0,30, dos tabiques de 0,10, tres puertas y tres ventanas."""

    def __init__(self, *, muros="MUROS", carpinteria="CARPINTERIA", continuo=False, bloques=False, grados=0.0, origen=(0.0, 0.0), doc=None):
        self.doc = doc or ezdxf.new("R2013")
        self.doc.header["$INSUNITS"] = 6
        self.m, self.capa, self.carp, self.continuo, self.bloques = self.doc.modelspace(), muros, carpinteria, continuo, bloques
        self.giro, self.origen = math.radians(grados), origen
        self.muro((0, 0), (12, 0), 0.3, [(2, 1.2, "v"), (8, 1.0, "p")])
        self.muro((12, 0), (12, 8), 0.3, [(3, 1.5, "v")])
        self.muro((12, 8), (0, 8), 0.3, [(5, 1.2, "v")])
        self.muro((0, 8), (0, 0), 0.3, [])
        self.muro((5, 0.3), (5, 7.7), 0.1, [(1, 0.8, "p")])
        self.muro((5, 4), (11.7, 4), 0.1, [(2, 0.8, "p")])

    def q(self, p):
        c, s = math.cos(self.giro), math.sin(self.giro)
        return (self.origen[0] + p[0] * c - p[1] * s, self.origen[1] + p[0] * s + p[1] * c)

    def linea(self, a, b, capa=None):
        return self.m.add_line(self.q(a), self.q(b), dxfattribs={"layer": capa or self.capa})

    def muro(self, a, b, t, huecos):
        largo = math.dist(a, b)
        u = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
        p = lambda s, o: (a[0] + u[0] * s - u[1] * o, a[1] + u[1] * s + u[0] * o)  # noqa: E731
        cortes = [0, *(x for h in huecos for x in (h[0], h[0] + h[1]) if not self.continuo), largo]
        for i in range(0, len(cortes), 2):
            for o in (0, t):
                self.linea(p(cortes[i], o), p(cortes[i + 1], o))
        rumbo = math.degrees(math.atan2(u[1], u[0]) + self.giro)
        for s, w, tipo in huecos:
            if not self.continuo:
                self.linea(p(s, 0), p(s, t))
                self.linea(p(s + w, 0), p(s + w, t))
            if self.bloques:
                nombre = f"{tipo}_{int(w * 100)}"
                if nombre not in self.doc.blocks:
                    bloque = self.doc.blocks.new(nombre)
                    if tipo == "p":
                        bloque.add_line((0, 0), (0, w))
                        bloque.add_arc((0, 0), w, 0, 90)
                    else:
                        for x in ((0, 0, w, 0), (0, 0.06, w, 0.06), (0, 0, 0, 0.06), (w, 0, w, 0.06)):
                            bloque.add_line(x[:2], x[2:])
                self.m.add_blockref(nombre, self.q(p(s, t if tipo == "p" else t / 2 - 0.03)), dxfattribs={"layer": self.carp, "rotation": rumbo})
            elif tipo == "p":
                self.linea(p(s, t), p(s, t + w), self.carp)
                self.m.add_arc(self.q(p(s, t)), w, rumbo, rumbo + 90, dxfattribs={"layer": self.carp})
            else:
                for o in (t / 2 - 0.03, t / 2 + 0.03):
                    self.linea(p(s, o), p(s + w, o), self.carp)

    def leer(self, **k):
        return leer(self.doc, **k)


def leer(doc, clasificacion=None, **k):
    """Plan de todo el dibujo con las capas que el plugin propone."""
    from ezdxf import bbox

    caja = bbox.extents(doc.modelspace())
    clasificacion = clasificacion or C.Classification(layers=C.guess_roles(C.layers_present(doc)))
    return C.analyse(doc, (caja.extmin.x - 1, caja.extmin.y - 1), (caja.extmax.x + 1, caja.extmax.y + 1), clasificacion, **k)


def _resumen(plan):
    """Muros por espesor y huecos por tipo y ancho."""
    return (Counter(f"{t:.2f}" for _a, _b, t in plan.result[0]), Counter((o[3], f"{o[2]:.2f}") for o in plan.result[1]))


ESPERADO = (Counter({"0.30": 4, "0.10": 2}),
            Counter({("door", "0.80"): 2, ("door", "1.00"): 1, ("window", "1.20"): 2, ("window", "1.50"): 1}))


# --- Huecos sobre un muro sin interrumpir ---------------------------------------

@pytest.mark.parametrize("grados,origen", LUGARES)
@pytest.mark.parametrize("bloques", (False, True))
@pytest.mark.parametrize("continuo", (False, True))
def test_lee_lo_mismo_con_el_muro_cortado_o_continuo(continuo, bloques, grados, origen):
    plan = Plano(continuo=continuo, bloques=bloques, grados=grados, origen=origen).leer()
    assert _resumen(plan) == ESPERADO
    assert any("sin interrumpir" in w for w in plan.warnings) == continuo


def test_la_mano_de_la_puerta_es_la_misma():
    def manos(continuo):
        plan = Plano(continuo=continuo).leer()
        return sorted((f"{w:.2f}", *(f"{x:.2f}" for x in C_punto(plan, k, pos)), bisagra * orden(plan, k), lado * orden(plan, k))
                      for k, pos, w, tipo, bisagra, lado in plan.result[1] if tipo == "door")

    def C_punto(plan, k, pos):
        a, b, _t = plan.result[0][k]
        d = math.dist(a, b)
        return a[0] + (b[0] - a[0]) * pos / d, a[1] + (b[1] - a[1]) * pos / d

    def orden(plan, k):
        a, b, _t = plan.result[0][k]
        return 1 if (b[0] - a[0], b[1] - a[1]) > (0, 0) else -1
    assert manos(True) == manos(False)


def test_puerta_doble_sobre_muro_continuo():
    plano = Plano(continuo=True)
    for x, a0 in ((2.0, 0), (3.6, 90)):                      # dos hojas de 0,80 en la fachada superior, hacia dentro
        plano.m.add_arc((x, 7.7), 0.8, {0: 270, 90: 180}[a0], {0: 360, 90: 270}[a0], dxfattribs={"layer": "CARPINTERIA"})
    plan = plano.leer()
    dobles = [d for d, o in zip(plan.opening_details, plan.result[1]) if d.get("leaves") == 2]
    assert len(dobles) == 1 and Counter(o[3] for o in plan.result[1]) == {"door": 4, "window": 3}


@pytest.mark.parametrize("dibujar", [
    lambda p: p.m.add_arc((8, 6), 0.8, 0, 90, dxfattribs={"layer": "CARPINTERIA"}),       # un giro suelto en la habitación
    lambda p: p.linea((1, 0.9), (3, 0.9), "CARPINTERIA"),                                   # una encimera
    lambda p: p.linea((10, 0.0), (11, 0.0), "CARPINTERIA")])                                # una línea sobre la cara del muro
def test_la_carpinteria_que_no_esta_en_un_muro_no_abre_huecos(dibujar):
    plano = Plano(continuo=True)
    dibujar(plano)
    assert _resumen(plano.leer()) == ESPERADO


# --- Nombres de capa -------------------------------------------------------------

@pytest.mark.parametrize("muros,carpinteria", [("A-WALL", "A-DOOR-GLAZ"), ("Murs", "Menuiserie"), ("Wände", "Carp"), ("Muri", "Serramenti"),
                                               ("Alvenaria", "Esquadrias"), ("ALBAÑILERÍA", "Carpintería ext."), ("01 Fábrica", "02 CARP")])
def test_planos_con_otras_capas(muros, carpinteria):
    plan = Plano(muros=muros, carpinteria=carpinteria).leer()
    assert _resumen(plan)[0] == ESPERADO[0] and len(plan.result[1]) == 6


@pytest.mark.parametrize("nombre,papel", [
    ("A-WALL-PRTN", "particiones"), ("A-GLAZ", "ventanas"), ("S-COLS", "pilares"), ("A-FLOR-STRS", "escaleras"), ("A-ANNO-DIMS", None),
    ("Cloisons", "particiones"), ("Trennwände", "particiones"), ("Fenêtres", "ventanas"), ("Poteaux", "pilares"), ("Soportes", "pilares"),
    ("Gpared", "muros"), ("Fcamara", None), ("Mobiliario", None), ("Ejes", None), ("Acotado muros", None), ("Wall text", None),
    ("Medianeras", "medianeras"), ("Barandillas", "barandillas"), ("Armarios", "armarios"), ("Huecos", "vanos"), ("0", None),
    ("Importe", None), ("Estructura", None), ("Portada", None)])
def test_papel_por_el_nombre(nombre, papel):
    assert rol_de_capa(nombre) == papel


# --- Peldaños, trazos gruesos y rellenos ----------------------------------------

@pytest.mark.parametrize("grados,origen", LUGARES)
def test_una_escalera_en_la_capa_de_muros_no_son_muros(grados, origen):
    plano = Plano(grados=grados, origen=origen)
    for i in range(10):
        plano.linea((6 + 0.28 * i, 1), (6 + 0.28 * i, 2))
    plan = plano.leer()
    assert _resumen(plan) == ESPERADO
    assert any("peldaños" in w for w in plan.warnings)


def test_que_es_un_peldano():
    def fila(*xs, largo=1.0):
        return [(x, 0.0, x, largo) for x in xs]
    assert peldanos(fila(0, 0.28, 0.56, 0.84)) == {0, 1, 2, 3}
    assert not peldanos(fila(0, 0.28, 0.56))                                # pocas
    assert not peldanos(fila(0, 0.30, 4.0, 4.30, 8.0, 8.30))                 # caras de muros paralelos
    assert not peldanos(fila(0, 0.10, 0.20, 0.30, 0.40))                     # capas de un muro
    assert not peldanos(fila(0, 0.21, 0.56, 0.80, 1.14))                     # pasos desiguales
    assert not peldanos(fila(0, 0.28, 0.56, 0.84, largo=6.0))                # caras largas


@pytest.mark.parametrize("como", ["multilinea", "gruesa", "gruesa cerrada", "relleno"])
def test_muros_que_no_son_pares_de_lineas(como):
    doc = ezdxf.new("R2013")
    doc.header["$INSUNITS"] = 6
    m, capa = doc.modelspace(), {"layer": "MUROS"}
    esquinas = [(0, 0), (10, 0), (10, 6), (0, 6)]
    if como == "multilinea":
        m.add_mline([*esquinas], dxfattribs={**capa, "scale_factor": 0.3}).update_geometry()
    elif como == "gruesa":
        m.add_lwpolyline([(x, y, 0.3, 0.3) for x, y in esquinas], dxfattribs=capa)
    elif como == "gruesa cerrada":
        m.add_lwpolyline(esquinas, close=True, dxfattribs={**capa, "const_width": 0.3})
    else:
        relleno = m.add_hatch(dxfattribs=capa)
        relleno.paths.add_polyline_path(esquinas, is_closed=True)
        relleno.paths.add_polyline_path([(0.3, 0.3), (9.7, 0.3), (9.7, 5.7), (0.3, 5.7)], is_closed=True)
    plan = leer(doc)
    assert [f"{t:.2f}" for _a, _b, t in plan.result[0]] == ["0.30"] * (4 if como in ("gruesa cerrada", "relleno") else 3)


# --- Avisos con solución ---------------------------------------------------------

@pytest.mark.parametrize("factor,unidad", [(1000, "milímetros"), (100, "centímetros")])
def test_plano_sin_unidades_en_mm_o_cm(factor, unidad):
    from ezdxf.math import Matrix44

    plano = Plano()
    for e in plano.m:
        e.transform(Matrix44.scale(factor))
    plano.doc.header["$INSUNITS"] = 0
    with pytest.raises(ValueError, match=unidad):
        plano.leer()


def test_caras_poco_paralelas_propone_la_tolerancia():
    azar, plano = random.Random(1), Plano()
    for e in plano.m:
        if e.dxftype() == "LINE" and e.dxf.layer == "MUROS":
            e.dxf.start = [v + azar.uniform(-0.005, 0.005) for v in e.dxf.start.vec2]
            e.dxf.end = [v + azar.uniform(-0.005, 0.005) for v in e.dxf.end.vec2]
    assert any("paralelismo de 0,03 m" in w for w in plano.leer().warnings)
    amplio = plano.leer(parallel=0.03)
    assert len(amplio.result[0]) == 6 and len(amplio.result[1]) == 6
    assert not any("paralelismo" in w for w in (*amplio.warnings, *Plano().leer().warnings))


# --- Corregir con un clic --------------------------------------------------------

def _herramienta(plugin):
    s = Session(plugin)
    Plano(doc=s.document.doc)
    t = s.tool("LINEASAMURO")
    t.classification = C_de(plugin)(layers={"MUROS": "muros", "CARPINTERIA": "carpinteria"})
    t.on_point((-1, -1))
    t.on_point((13, 9))
    return s, t


def C_de(plugin):
    import sys
    return sys.modules[next(m for m in sys.modules if m.endswith(".conversion_plan") and "arquitectura" in m)].Classification


def test_un_clic_cambia_el_hueco_y_vuelve_a_lo_leido(plugin):
    _s, t = _herramienta(plugin)
    plan = t.conversion_preview
    numero = next(i for i, o in enumerate(plan.result[1]) if o[3] == "door" and abs(o[2] - 1.0) < 1e-6)
    leido, detalle = plan.result[1][numero], dict(plan.opening_details[numero])
    vistos = []
    for _ in range(4):
        t.on_point((8.5, 0.15))
        vistos.append(plan.result[1][numero][3])
    assert vistos == ["window", "void", "nada", "door"]
    assert plan.result[1][numero] == leido and plan.opening_details[numero] == detalle


def test_un_clic_quita_un_muro_y_sus_lineas_siguen_a_la_vista(plugin):
    s, t = _herramienta(plugin)
    antes = len(t.conversion_preview.segments)
    t.on_point((10.5, 4.05))                                                # el tabique horizontal
    assert len(t.conversion_preview.segments) < antes
    t.on_point((10.5, 4.05))
    assert len(t.conversion_preview.segments) == antes
    t.on_point((10.5, 4.05))
    t.on_point((8.5, 0.15))                                                 # la puerta de la fachada, ventana
    t.on_enter()
    assert len(s.walls()) == 5
    visibles = [e for e in s.document.doc.modelspace().query("LINE[layer=='MUROS']")]
    assert visibles and all(abs((e.dxf.start.y + e.dxf.end.y) / 2 - 4.05) < 0.06 for e in visibles)
    s.history.undo()
    assert not s.walls()


def test_pulsar_fuera_no_cambia_nada(plugin):
    _s, t = _herramienta(plugin)
    antes = (list(t.conversion_preview.result[1]), set(t.conversion_preview.retirados))
    t.on_point((8.5, 2.0))
    assert (list(t.conversion_preview.result[1]), set(t.conversion_preview.retirados)) == antes


def test_el_edificio_se_resuelve_una_sola_vez(monkeypatch):
    """Antes se resolvían todos los muros del plano por cada ventana."""
    from arquitectura_ingecad.geom import junctions as J

    veces, original = [], J.solve
    monkeypatch.setattr(J, "solve", lambda *a, **k: veces.append(1) or original(*a, **k))
    Plano(bloques=True).leer()
    assert len(veces) == 1
