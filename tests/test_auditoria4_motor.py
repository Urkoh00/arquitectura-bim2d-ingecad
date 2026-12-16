# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el mismo edificio da los mismos encuentros, contornos, recintos y sólidos junto al
#   origen y en coordenadas UTM, con cualquier giro y con referencias mezcladas.
import math
import random

import pytest
from ezdxf.math import Matrix44

from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import cabinets, exchange
from arquitectura_ingecad.geom import bands, origen_local, polygon, solids, spaces
from arquitectura_ingecad.geom import junctions as J
from arquitectura_ingecad.geom.soldadura import es_estanco
from tests.escenario_auditoria4 import Sesion, caja_con_tabique

LEJOS = (702345.678, 4301234.567)
GIROS = [0.0, math.radians(27.3), None]


def planta(azar, giro):
    """Rejilla con encuentros en L, T y X, espesores y referencias al azar."""
    xs, ys = [0.0], [0.0]
    for _ in range(azar.randint(2, 4)):
        xs.append(xs[-1] + azar.uniform(1.5, 5))
    for _ in range(azar.randint(1, 3)):
        ys.append(ys[-1] + azar.uniform(1.5, 5))
    x1, y1 = xs[-1], ys[-1]
    ejes = [((0, 0), (x1, 0)), ((x1, 0), (x1, y1)), ((x1, y1), (0, y1)), ((0, y1), (0, 0))]
    ejes += [((x, 0), (x, y1)) for x in xs[1:-1]] + [((0, y), (x1, y)) for y in ys[1:-1]]
    c, s = math.cos(giro), math.sin(giro)
    return [(*((c * p[0] - s * p[1], s * p[0] + c * p[1]) for p in eje),
             azar.choice([.1, .15, .25, .3]), azar.choice(["eje", "izquierda", "derecha"]))
            for eje in ejes]


def registros(muros, o=(0.0, 0.0)):
    return [(f"w{i}", dict(a=(a[0] + o[0], a[1] + o[1]), b=(b[0] + o[0], b[1] + o[1]),
                           thickness=t, reference=r, height=3.0, base=0.0))
            for i, (a, b, t, r) in enumerate(muros)]


def medir(muros, o=(0.0, 0.0)):
    red = bands.solve_records(registros(muros, o), [])
    abiertos = sum(not es_estanco(solids.wall_solid(red.walls[i]["pieces"], w.a, w.u, 0.0, 3.0, spec=w)[0])[0]
                   for i, w in red.specs.items())
    return (len(J.plan_items(red)), len(red.warnings), abiertos,
            [len(huecos) for _exterior, huecos in spaces.components(red)]), {
        i: g["area"] for i, g in red.walls.items()}


@pytest.mark.parametrize("giro", GIROS)
def test_la_planta_no_cambia_en_utm(giro):
    azar = random.Random(11)
    for _ in range(25):
        muros = planta(azar, azar.uniform(0, math.pi) if giro is None else giro)
        (cerca, areas), (lejos, areas_lejos) = medir(muros), medir(muros, LEJOS)
        assert lejos == cerca
        assert cerca[1:3] == (0, 0)
        assert all(abs(areas[i] - areas_lejos[i]) < 1e-7 for i in areas)


def test_referencias_mezcladas_no_dejan_piezas_solapadas():
    azar = random.Random(3)
    for _ in range(500):                    # sin la limpieza de púas fallan 5 de estas 500
        red = bands.solve_records(registros(planta(azar, azar.uniform(0, math.pi))), [])
        for geometria in red.walls.values():
            piezas = geometria["pieces"]
            solape = sum(polygon.overlap_area([p], [q]) for i, p in enumerate(piezas) for q in piezas[i + 1:])
            assert solape < 1e-9


def test_una_pua_desaparece_sin_tocar_las_esquinas():
    con_pua = [(0, 0), (4, 0), (4.1, 0), (4, 0), (4, 1), (0, 1)]
    assert J._sin_puas(con_pua) == [(0, 0), (4, 0), (4, 1), (0, 1)]


def test_el_resultado_lejano_conserva_la_forma_publica():
    muros = registros([((0, 0), (8, 0), .3, "eje"), ((8, 0), (8, 5), .3, "eje"),
                       ((8, 5), (0, 5), .3, "eje"), ((0, 5), (0, 0), .3, "eje")], LEJOS)
    pilar = [("p", dict(center=(LEJOS[0] + 4, LEJOS[1]), shape="rect", width=.4, depth=.4, height=3., base=0.,
                        polygon=[(LEJOS[0] + x, LEJOS[1] + y) for x, y in
                                 ((3.8, -.2), (4.2, -.2), (4.2, .2), (3.8, .2))]))]
    red = bands.solve_records(muros, pilar)
    assert red.specs["w0"].a == muros[0][1]["a"]
    assert all(origen_local.LEJOS < p[0] for g in red.walls.values() for pieza in g["pieces"] for p in pieza)
    assert red.columns["p"][0] == pytest.approx(pilar[0][1]["polygon"][0], abs=1e-9)
    assert red.column_bands["p"][0][2] == red.columns["p"]
    sala, _ = spaces.space_at(red, (LEJOS[0] + 2, LEJOS[1] + 2))
    assert sala["area"] == pytest.approx(7.7 * 4.7 - .4 * .05, abs=1e-8)
    assert spaces.external_walls(red) == {"w0", "w1", "w2", "w3"}
    paso = {"wall_id": "w0", "offset": 1.0, "width": 1.0, "cabinet_mode": "tabique", "niche_depth": .3,
            "side": 1, "height": 2.4, "sill": 0.0, "type": "armario"}
    recortada = cabinets.red_recintos_desde_registros(red, [paso])
    assert recortada.walls["w0"]["area"] < red.walls["w0"]["area"]
    assert len(J.plan_items(recortada)) > len(J.plan_items(red))


def test_un_tabique_separa_los_recintos_en_cualquier_giro_utm():
    azar = random.Random(9)
    base = [((0, 0), (8, 0), .3, "eje"), ((8, 0), (8, 5), .3, "eje"), ((8, 5), (0, 5), .3, "eje"),
            ((0, 5), (0, 0), .3, "eje"), ((4, 0), (4, 5), .1, "izquierda")]
    for _ in range(120):
        g = azar.uniform(0, math.tau)
        c, s = math.cos(g), math.sin(g)
        def f(p):
            return (c * p[0] - s * p[1], s * p[0] + c * p[1])
        girados = [(f(a), f(b), t, r) for a, b, t, r in base]
        cuadro = [(x + LEJOS[0], y + LEJOS[1]) for x, y in map(f, ((3.85, -2.1), (4.15, -2.1), (4.15, -1.9), (3.85, -1.9)))]
        red = bands.solve_records(registros(girados, LEJOS), [("p", dict(polygon=cuadro, height=3., base=0.))])
        areas = [spaces.space_at(red, (f(p)[0] + LEJOS[0], f(p)[1] + LEJOS[1]))[0]["area"] for p in ((2, 2.5), (6, 2.5))]
        # por la cara izquierda, el tabique ocupa de 3,90 a 4,00 m
        assert areas == pytest.approx([3.75 * 4.7, 3.85 * 4.7], abs=1e-6)


@pytest.mark.parametrize("texto", ['{"kind":"wall","thickness":NaN}', '{"kind":"wall","thickness":Infinity}',
                                   '{"kind":"wall","thickness":1e999}'])
def test_un_numero_no_finito_no_se_lee(texto):
    with pytest.raises(ValueError, match="no finito"):
        MD._json_finito(texto)
    assert MD._json_finito('{"a": 1.5e-3, "b": "NaN"}') == {"a": 1.5e-3, "b": "NaN"}


def test_un_muro_danado_se_nombra_y_no_impide_dibujar_el_resto():
    with Sesion() as s:
        caja_con_tabique(s)
        eje = s.de_clase("wall")[-1]
        eje.set_xdata(MD.APPID, [(1000, '{"kind":"wall","id":"x","thickness":NaN}')])
        muros, _p, _h, avisos = exchange.read_model(s.d.doc, strict=False)
        assert len(muros) == 4
        assert any(eje.dxf.handle in aviso and "dañados" in aviso for aviso in avisos)
        s.muro((0, 8), (5, 8))                      # la regeneración sigue funcionando
        assert len(exchange.read_model(s.d.doc, strict=False)[0]) == 5


def test_los_vertices_se_reparten_igual_con_la_caja_envolvente():
    azar = random.Random(5)
    red = bands.solve_records(registros(planta(azar, 0.4)), [])
    for i, w in red.specs.items():
        caras, volumen = solids.wall_solid(red.walls[i]["pieces"], w.a, w.u, 0.0, 3.0, spec=w)
        assert es_estanco(caras)[0]
        assert solids.face_volume(caras) == pytest.approx(volumen, abs=1e-9)


# ----------------------------------------------------------------- segunda pasada: edificio completo

def _giros(n):
    for i in range(n):
        yield Matrix44.z_rotate(math.radians(7.3 + 24.7 * i)) @ Matrix44.translate(
            702345.12 + 1.37 * i, 4301234.56 + .91 * i, 0)


def test_pilares_en_los_encuentros_no_funden_recintos():
    """Con dos pilares sobre el mismo muro, uno de cada cinco giros unía los dormitorios."""
    from arquitectura_ingecad import exchange
    from arquitectura_ingecad.geom import bands, polygon, spaces
    from core.actions import TransformCommand
    with Sesion() as s:
        for a, b in (((0, 0), (12, 0)), ((12, 0), (12, 9)), ((12, 9), (0, 9)), ((0, 9), (0, 0))):
            s.muro(a, b, .3, reference="izquierda")
        s.muro((0, 4), (12, 4), .1, reference="eje")
        s.muro((6, 4), (6, 9), .15, reference="eje")
        for centro in ((.5, .5), (6, 4), (12, 4)):
            s.pilar(centro)

        def areas():
            muros, pilares, _, _ = exchange.read_model(s.d.doc)
            red = bands.solve_records(muros, pilares)
            return sorted(abs(polygon.area(h)) for _o, hs in spaces.components(red) for h in hs)
        local = areas()
        assert len(local) == 3
        for matriz in _giros(40):
            s.h.execute(TransformCommand("T", s.entidades(), matriz))
            assert areas() == pytest.approx(local, abs=1e-6)
            s.h.undo()


def test_restar_un_pilar_lejano_no_parte_el_muro():
    from arquitectura_ingecad.geom import polygon
    muro = [(0.0, 0.0), (5.0, 0.0), (5.0, .3), (0.0, .3)]
    pilar = [(8.0, .1), (8.3, .1), (8.3, .4), (8.0, .4)]
    assert polygon.convex_difference(muro, pilar) == [muro]


def test_una_cara_corta_desviada_un_nanometro_no_deja_pared_interna():
    from arquitectura_ingecad.geom import solids
    from arquitectura_ingecad.geom.soldadura import es_estanco
    y = 12.0
    celdas = [([(12.0, 0.0), (12.05, 0.0), (12.05, y + 3e-8), (12.0, y)], (0.0, 2.5)),
              ([(12.0, y), (12.05, y), (12.05, y + 1), (12.0, y + 1)], (0.0, 2.5))]
    caras = solids.boundary(celdas)
    assert es_estanco(caras) == (True, 0)
    assert len(caras) == 6


def test_la_barandilla_tiene_los_mismos_montantes_en_utm():
    from core.actions import TransformCommand
    with Sesion() as s:
        s.muro((14, 11), (20, 11), .15, 1.1, reference="eje", wall_category="defensa",
               defense_type="barandilla", void_ratio=.5)

        def volumen():
            return next(e["volume"] for e in s.contrato()["elements"] if e["ifc_class"] == "IfcRailing")
        local = volumen()
        for matriz in _giros(120):
            s.h.execute(TransformCommand("T", s.entidades(), matriz))
            assert volumen() == pytest.approx(local, abs=1e-6)
            s.h.undo()
