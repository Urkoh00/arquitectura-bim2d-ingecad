# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cubiertas en T, apoyo de cumbrera en UTM y reparto de bajantes que sobrevive a
#   mover, girar, reflejar y copiar.
import math
import random
from copy import deepcopy

import pytest
from core import actions
from core.actions import CopyEntitiesCommand, TransformCommand
from ezdxf.math import Matrix44

from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import (cubiertas, cubiertas_cad, cubiertas_estructura,
                                  cubiertas_estructura_cad, cubiertas_pluviales,
                                  cubiertas_reparto, estructura_apoyos, estructura_catalogo,
                                  estructura_secciones, levels, quality)
from arquitectura_ingecad.geom import dominio_cubierta as D
from arquitectura_ingecad.geom.soldadura import es_estanco
from tests.escenario_auditoria4 import UTM, Sesion, giro_utm


def girar(puntos, grados=0.0, o=(0.0, 0.0)):
    c, s = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    return [(c * x - s * y + o[0], s * x + c * y + o[1]) for x, y in puntos]


def resolver(puntos, pinones=(), pendiente=0.5, vuelo=0.0, pendientes=None):
    modelo = cubiertas.crear_fuente(puntos, nivel_id="n", pendiente=pendiente, vuelo=vuelo)
    for i in pinones:
        modelo["edges"][i].update(role="gable", slope=None)
    for lado, valor in zip(modelo["edges"], pendientes or ()):
        lado["slope"] = valor
    return cubiertas.resolver(modelo)


def comprobar(modelo, area):
    assert math.fsum(abs(D.area(f["outer"])) for f in modelo["solution"]["facets"]) == pytest.approx(area, abs=1e-6)
    caras, volumen = cubiertas.solido(modelo)
    assert es_estanco(caras)[0] and volumen > 0


def te(a, d, x0, x1, h):
    return [(0, 0), (a, 0), (a, d), (x1, d), (x1, d + h), (x0, d + h), (x0, d), (0, d)]


@pytest.mark.parametrize("vuelo", [0.0, 0.5])
def test_la_t_con_los_hombros_alineados_se_resuelve(vuelo):
    azar = random.Random(8)
    for _ in range(60):
        a, d, h = azar.uniform(8, 18), azar.uniform(4, 9), azar.uniform(3, 8)
        ancho = azar.uniform(2, 0.8 * a)
        x0 = azar.uniform(0.5, a - ancho - 0.5) if a - ancho > 1 else 0.5
        puntos = girar(te(a, d, x0, x0 + ancho, h), azar.uniform(0, 360))
        comprobar(resolver(puntos, vuelo=vuelo), abs(D.area(cubiertas.dominio_resuelto(
            resolver(puntos, vuelo=vuelo))[0])))


def test_la_t_con_tres_pinones_y_la_cruz_desigual():
    comprobar(resolver(te(12, 6, 3.5, 8.5, 5), (1, 4, 7)), 12 * 6 + 25)
    cruz = [(4, 0), (8, 0), (8, 5), (13, 5), (13, 8), (8, 8), (8, 12), (4, 12), (4, 8), (0, 8), (0, 5), (4, 5)]
    comprobar(resolver(cruz), abs(D.area(cruz)))


def test_la_t_admite_pendientes_distintas():
    comprobar(resolver(te(12, 4, 3, 9, 6), pendientes=[.5, .5, .4, .6, .5, .6, .4, .5]), 48 + 36)


@pytest.mark.parametrize("grados", [0, 10, 27.3, 45, 63.1, 118, 151.7])
@pytest.mark.parametrize("o", [(0.0, 0.0), UTM])
def test_la_cumbrera_conserva_sus_dos_apoyos(grados, o):
    planta = [(0, 0), (9, 0), (9, 6.4), (0, 6.4)]
    with Sesion() as s:
        g = girar(planta, grados, o)
        modelo = cubiertas.crear_fuente([[p[i] - g[0][i] for i in range(2)] for p in g],
                                        nivel_id=levels.load(s.d)["active"], origen=g[0], desfase=3.0, pendiente=.5)
        for i in (1, 3):
            modelo["edges"][i].update(role="gable", slope=None)
        modelo["structure"] = cubiertas_estructura.configuracion()
        cubierta = s.aplicar(cubiertas_cad.crear(modelo), kind="roof")
        ident = MD.metadata(cubierta)["id"]
        for a, b in zip(g, g[1:] + g[:1]):
            s.aplicar(A.create_wall(a, b, .2, reference="izquierda", wall_category="fachada",
                                    height_constraint="roof", roof_id=ident))
        modelo = cubiertas_cad.leer(cubierta)
        cumbrera = next(p for p in cubiertas_estructura.generar(modelo) if p["role"] == "cumbrera")
        assert all(estructura_apoyos.resolver(s.d.doc, modelo)(cumbrera))
        muros = [e for e in s.contrato()["elements"] if e["ifc_class"] == "IfcWall"]
        for extremo in cubiertas_estructura_cad.extremos(modelo, cumbrera, 0.0):
            for muro in muros:
                cotas = estructura_apoyos._cotas_material(muro, extremo)
                assert all(-1e-6 < z < 6.5 for z in cotas)


@pytest.mark.parametrize("o", [(0.0, 0.0), UTM])
def test_un_hastial_bajo_no_acredita_apoyo(o):
    caras = []
    base = girar([(0, 0), (6, 0), (6, .2), (0, .2)], 27.3, o)
    for z, anillo in ((0.0, base[::-1]), (2.0, base)):
        caras.append({"outer": [(*p, z) for p in anillo], "holes": []})
    for a, b in zip(base, base[1:] + base[:1]):
        caras.append({"outer": [(*a, 0.0), (*b, 0.0), (*b, 2.0), (*a, 2.0)], "holes": []})
    punto = girar([(3, .1)], 27.3, o)[0]
    assert estructura_apoyos._cotas_material({"faces": caras}, punto) == pytest.approx([0.0, 2.0])


# ------------------------------------------------------------------ reparto de bajantes

def cubierta_con_reparto(s, o=(0.0, 0.0)):
    nivel = levels.load(s.d)["active"]
    modelo = cubiertas.crear_fuente([(0, 0), (12, 0), (12, 8), (0, 8)], nivel_id=nivel, origen=o,
                                    desfase=3, pendiente=.4)
    modelo["drainage"] = {**cubiertas_pluviales.configuracion(), "intensity": 8000.0}
    modelo = cubiertas.resolver(modelo)
    assert cubiertas_pluviales.medir(modelo)["estado"] == "pendiente"
    cubiertas_reparto.aceptar(modelo)
    return s.aplicar(cubiertas_cad.crear(modelo), kind="roof")


def bajantes(s):
    return [cubiertas_pluviales.medir(cubiertas_cad.leer(e))["bajantes"] for e in s.de_clase("roof")]


ESPEJO = Matrix44.scale(1, -1, 1)
OPERACIONES = {
    "mover": lambda s: TransformCommand("T", s.entidades(), Matrix44.translate(7, 3, 0)),
    "girar 30": lambda s: TransformCommand("T", s.entidades(), Matrix44.z_rotate(math.radians(30))),
    "girar 90": lambda s: TransformCommand("T", s.entidades(), Matrix44.z_rotate(math.radians(90))),
    "llevar a UTM": lambda s: TransformCommand("T", s.entidades(), giro_utm(27.3)),
    "simetría": lambda s: actions.mirror_entities(s.entidades(), (0, 0), (math.cos(.3), math.sin(.3)),
                                                  keep_source=False),
}


@pytest.mark.parametrize("nombre", OPERACIONES)
def test_el_reparto_aceptado_sobrevive(nombre):
    with Sesion() as s:
        cubierta_con_reparto(s)
        antes, foto = bajantes(s), s.foto()
        assert antes[0] > 4
        piezas = len(s.contrato()["elements"])
        s.h.execute(OPERACIONES[nombre](s))
        assert bajantes(s) == antes
        assert len(s.contrato()["elements"]) == piezas and not s.contrato()["issues"]
        s.h.undo()
        assert s.foto() == foto
        s.h.redo()
        assert bajantes(s) == antes


def test_la_copia_conserva_su_reparto():
    with Sesion() as s:
        cubierta_con_reparto(s)
        antes = bajantes(s)
        s.h.execute(CopyEntitiesCommand(s.entidades(), Matrix44.translate(0, 30, 0)))
        assert bajantes(s) == antes * 2
        s.h.undo()
        s.h.redo()
        assert bajantes(s) == antes * 2
        assert len({e["id"] for e in s.contrato()["elements"]}) == len(s.contrato()["elements"])


def test_una_aceptacion_anterior_se_lee_y_sobrevive_al_giro():
    with Sesion() as s:
        entidad = cubierta_con_reparto(s)
        modelo = cubiertas_cad.leer(entidad)
        modelo["drainage"]["distribution_approval"] = cubiertas_reparto.proponer(modelo)["huella"]
        s.aplicar(cubiertas_cad.editar(entidad, cubiertas.resolver(modelo)), kind="roof")
        antes = bajantes(s)
        assert antes[0] > 4
        s.h.execute(OPERACIONES["girar 30"](s))
        assert bajantes(s) == antes


@pytest.mark.parametrize("cambio", [{"intensity": 8100.0}, {"slope_pct": 1.0}, {"section": "rectangular"},
                                    {"max_run": 5.0}])
def test_cambiar_el_calculo_exige_aceptar_otra_vez_y_avisa(cambio):
    with Sesion() as s:
        entidad = cubierta_con_reparto(s)
        modelo = cubiertas_cad.leer(entidad)
        modelo["drainage"].update(cambio)
        s.aplicar(cubiertas_cad.editar(entidad, cubiertas.resolver(modelo)), kind="roof")
        assert bajantes(s) == [0]
        assert any("pluviales pendiente" in aviso for aviso in s.contrato()["issues"])
        assert any("pluviales pendiente" in texto for texto in [repr(quality.audit_architecture(s.d))])


def test_escalar_deja_la_red_pendiente_y_lo_dice():
    with Sesion() as s:
        cubierta_con_reparto(s)
        s.h.execute(TransformCommand("T", s.entidades(), Matrix44.scale(1.5, 1.5, 1.5)))
        assert bajantes(s) == [0]
        cubiertas_cad.notificar_pendientes(s.ctx)
        assert any("pluviales" in aviso and "pendiente" in aviso for aviso in s.avisos)
        assert any("pluviales pendiente" in aviso for aviso in s.contrato()["issues"])


def test_una_aceptacion_danada_se_rechaza():
    for malo in ("abc", 3, {"schema": "otro"}, {"schema": cubiertas_reparto.ESQUEMA, "collectors": [{}]}):
        with pytest.raises(ValueError, match="Aceptación"):
            cubiertas_reparto.validar_aceptacion(malo)


def test_el_pinon_oblicuo_explica_que_hacer():
    modelo = cubiertas.crear_fuente([(0, 0), (10, 0), (12, 7), (0, 7)], nivel_id="n", pendiente=.5, desfase=3)
    modelo["edges"][1].update(role="gable", slope=None)
    modelo["drainage"] = cubiertas_pluviales.configuracion()
    with pytest.raises(ValueError, match="perpendicular al alero"):
        cubiertas.resolver(modelo)


def test_las_propiedades_de_un_perfil_no_tocan_el_catalogo():
    original = deepcopy(estructura_catalogo.obtener("IPE-200"))
    perfil = estructura_secciones.asignar("IPE-200")
    estructura_secciones.propiedades({**perfil, "section_scale": 2.0, "width": perfil["width"] * 2,
                                      "height": perfil["height"] * 2})
    assert estructura_catalogo.obtener("IPE-200") == original
