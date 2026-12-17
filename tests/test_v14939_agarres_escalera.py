# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: agarres del recorrido de una escalera (v1.49.39).
import math

import pytest

from arquitectura_ingecad import escalera_tools as ET
from arquitectura_ingecad import escaleras as E
from arquitectura_ingecad import escaleras_agarres as EA
from arquitectura_ingecad import slabs
from arquitectura_ingecad.muros_agarres import AgarresArquitectura
from tests.escenario_auditoria4 import Sesion

AGARRE = AgarresArquitectura()


def _escalera(s, puntos=((0, 0), (2.5, 0), (2.5, 2.5)), **valores):
    arranque, angulo, local = ET.en_local([tuple(map(float, p)) for p in puntos])
    ET.insertar(s.ctx, arranque, angulo, {"stair_type": "trazado", "corner": "compensada", "path": local, "risers": 16,
                                          "rise": 2.8, **valores})
    return s.de_clase("stair")[-1]


def _arrastrar(s, e, indice, destino, pasos=3):
    """El gesto completo de IngeCAD: mover varias veces, restaurar y soltar."""
    from core import actions

    papel = AGARRE.grips(e)[indice][2]
    foto = actions.SnapshotCommand([e])
    for k in range(1, pasos + 1):
        x, y, _p = AGARRE.grips(e)[indice]
        assert AGARRE.move(e, indice, papel, (x + (destino[0] - x) * k / pasos, y + (destino[1] - y) * k / pasos))
    orden = AGARRE.drop(s.ctx, e, indice, papel, destino)
    foto.undo(s.d)
    s.h.execute(orden)


def _iguales(a, b):
    return len(a) == len(b) and all(math.dist(p, q) < 1e-6 for p, q in zip(a, b))


def _puntos(e):
    return EA.en_planta(E.leer(e))


@pytest.mark.parametrize("origen,grados", (((0.0, 0.0), 0.0), ((702345.12, 4301234.56), 37.0)))
@pytest.mark.parametrize("esquina", ("compensada", "meseta"))
def test_cada_punto_va_a_donde_se_suelta_y_los_demas_no_se_mueven(origen, grados, esquina):
    c, g = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    en = lambda x, y: (origen[0] + x * c - y * g, origen[1] + x * g + y * c)
    destinos = {0: (-0.4, 0.3), 1: (2.9, -0.3), 2: (2.4, 3.1)}
    with Sesion() as s:
        e = _escalera(s, [en(*p) for p in ((0, 0), (2.6, 0), (2.6, 2.7))], corner=esquina, risers=14)
        inicial, ident = _puntos(e), E.leer(e)["id"]
        for indice, destino in destinos.items():
            antes = s.foto()
            _arrastrar(s, e, indice, en(*destino))
            ahora = _puntos(e)
            for k, p in enumerate(ahora):
                assert math.dist(p, en(*destino) if k == indice else inicial[k]) < 1e-6
            datos = E.leer(e)
            assert datos["id"] == ident and len(E.recorrido(datos)) == 3 and E.celdas(datos)
            assert EA.PREVIA not in s.d.doc.blocks
            s.h.undo()
            assert s.foto() == antes and _iguales(_puntos(e), inicial)


def test_el_centro_la_lleva_entera_con_su_hueco():
    with Sesion() as s:
        s.aplicar(slabs.create([(-3, -3), (9, -3), (9, 9), (-3, 9)], thickness=0.3, top=2.8), kind="slab")
        e = _escalera(s, slab_hole="todo")
        puntos = _puntos(e)
        hueco = lambda: [h for m in s.datos("slab") for h in m["holes"]]
        (antes,) = hueco()
        _arrastrar(s, e, 3, (2.25, 1.5))
        assert _iguales(_puntos(e), [(x + 1.0, y + 1.5) for x, y in puntos])
        (ahora,) = hueco()
        mini = lambda h: (min(p[0] for p in h), min(p[1] for p in h))
        assert mini(ahora) == pytest.approx((mini(antes)[0] + 1.0, mini(antes)[1] + 1.5), abs=1e-6)
        s.h.undo()
        assert hueco() == [antes] and _iguales(_puntos(e), puntos)


def test_si_no_cabe_se_ve_el_recorrido_y_no_cambia_nada():
    with Sesion() as s:
        e = _escalera(s)
        antes = s.foto()
        papel = AGARRE.grips(e)[1][2]
        assert AGARRE.move(e, 1, papel, (0.2, 0.0))
        assert e.dxf.name == EA.PREVIA and len(s.d.doc.blocks.get(EA.PREVIA)) == 1
        e.dxf.name = E.nombre_bloque(E.leer(e))                     # Esc: IngeCAD restaura la escalera
        assert AGARRE.grips(e) and EA.PREVIA not in s.d.doc.blocks
        _arrastrar(s, e, 1, (0.2, 0.0))
        assert s.foto() == antes and "sin modificar" in s.avisos[-1]


def test_llevar_un_punto_sobre_el_de_al_lado_lo_quita():
    with Sesion() as s:
        e = _escalera(s, ((0, 0), (2.5, 0), (2.5, 1.6), (5.0, 1.6)), risers=20)
        _arrastrar(s, e, 2, (2.5, 0.0))
        assert len(_puntos(e)) == 3


def test_la_vista_previa_coincide_con_lo_que_se_guarda():
    with Sesion() as s:
        e = _escalera(s)
        datos = E.leer(e)
        nuevos = EA.con_puntos(datos, EA.arrastrados(datos, 0, (-0.5, 0.4)))
        AGARRE.move(e, 0, EA.PUNTO, (-0.5, 0.4))
        vistos = [[(p[0], p[1]) for p in t.get_points("xy")] for t in e.virtual_entities()]
        esperados = [[E.a_planta(nuevos, p) for p in t["points"]] for t in E.simbolo(nuevos)]
        assert len(vistos) == len(esperados)
        for a, b in zip(vistos, esperados):
            assert all(math.dist(p, q) < 1e-9 for p, q in zip(a, b))


def test_una_simetrica_sigue_siendolo():
    from core.actions import TransformCommand
    from ezdxf.math import Matrix44

    with Sesion() as s:
        e = _escalera(s, handrail_inner="pasamanos")
        s.h.execute(TransformCommand("SIMETRIA", [e], Matrix44.scale(1, -1, 1)))
        datos = E.leer(e)
        assert datos["mirrored"] and _puntos(e)[2] == pytest.approx((2.5, -2.5))
        _arrastrar(s, e, 2, (2.5, -3.0))
        datos = E.leer(e)
        assert datos["mirrored"] and datos["handrail_inner"] == "pasamanos"
        assert _iguales(_puntos(e), [(0, 0), (2.5, 0), (2.5, -3.0)])


def test_las_demas_escaleras_y_bloques_conservan_sus_agarres():
    with Sesion() as s:
        ET.insertar(s.ctx, (0, 0), 0, {"stair_type": "recta"})
        s.d.doc.blocks.new("MESA")
        for e in (*s.de_clase("stair"), s.d.doc.modelspace().add_blockref("MESA", (1, 1))):
            assert AGARRE.grips(e) is None and not AGARRE.move(e, 0, "center", (1, 2))
            assert AGARRE.drop(s.ctx, e, 0, "center", (1, 2)) is None


def test_en_una_capa_bloqueada_no_hay_agarres():
    with Sesion() as s:
        e = _escalera(s)
        s.d.doc.layers.get(e.dxf.layer).lock()
        assert AGARRE.grips(e) is None
