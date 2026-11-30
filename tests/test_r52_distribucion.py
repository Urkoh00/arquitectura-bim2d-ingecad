# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el amueblado accesible reserva transferencia/giro reales y es transaccional.
import math

import pytest
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_r49_ficha_y_amueblado import crear_recinto

SPEC = cargar_perfil()


def recinto(sesion, lado=3, angulo=0):
    radianes = math.radians(angulo)
    puntos = [
        (
            10 + x * math.cos(radianes) - y * math.sin(radianes),
            20 + x * math.sin(radianes) + y * math.cos(radianes),
        )
        for x, y in ((0, 0), (lado, 0), (lado, lado), (0, lado))
    ]
    crear_recinto(sesion, "Aseo accesible", puntos=puntos)
    return sesion.entidades("space")[0]


@pytest.mark.parametrize("angulo", (0, 30, 90))
def test_aseo_completo_tiene_reservas_exactas_y_giro_sin_falsos_volumenes(angulo):
    sesion = Sesion(SPEC)
    entidad = recinto(sesion, angulo=angulo)
    original = len(list(sesion.document.doc.modelspace()))
    informe = modulo("muebles_auto").proponer(sesion.document.doc, entidad)
    assert len(informe["colocadas"]) == 13
    assert len(list(sesion.document.doc.modelspace())) == original
    assert informe["giro"]["diametro"] == 1.5 and not informe["omitidas"]
    assert len(informe["reservas"]) == 5
    poligonos = modulo("geom.polygon")
    assert all(
        abs(poligonos.area(z["points"])) == pytest.approx(0.8 * 1.2)
        for z in informe["reservas"]
    )
    tipos = {d["furniture_type"] for _, d in informe["colocadas"]}
    assert {
        "inodoro_accesible",
        "lavabo_accesible",
        "ducha_accesible",
        "asiento_abatible",
        "giro_150",
        "pulsador_asistencia",
    } <= tipos
    apoyos = [
        (p, d)
        for p, d in informe["colocadas"]
        if d["furniture_type"] == "barra_abatible"
    ]
    assert len(apoyos) == 2
    ejes = []
    for p, d in apoyos:
        caras, _, _ = modulo("muebles_modelo").solido({**d, "position": p})
        assert caras
        # La distancia se comprueba sobre la línea real del tubo, no sobre su caja.
        eje = d["width"] * (0.65 if d["lado"] == "izquierda" else 0.35)
        ejes.append(
            modulo("muebles").puntos_planta({**d, "position": p}, [(eje, 0)])[0]
        )
    assert math.dist(*ejes) == pytest.approx(0.675)


def test_amueblar_inserta_todo_en_un_deshacer_y_no_duplica():
    sesion = Sesion(SPEC)
    recinto(sesion)
    antes = sesion.history.depth
    informe = modulo("muebles_auto").amueblar(sesion.ctx, (11.5, 21.5))
    assert len(informe["colocadas"]) == 13
    assert sesion.history.depth == antes + 1
    elementos = modulo("exchange").build(sesion.document.doc)["elements"]
    assert (
        len([e for e in elementos if e["ifc_class"] == "IfcBuildingElementProxy"]) == 12
    )
    assert len([e for e in elementos if e["ifc_class"] == "IfcSpace"]) == 1
    ids = {sesion.datos(e)["id"] for e in sesion.entidades("furniture")}
    assert len(ids) == 13
    sesion.history.undo()
    assert not sesion.entidades("furniture")
    sesion.history.redo()
    assert {sesion.datos(e)["id"] for e in sesion.entidades("furniture")} == ids
    segundo = modulo("muebles_auto").amueblar(sesion.ctx, (11.5, 21.5))
    assert not segundo["colocadas"] and sesion.history.depth == antes + 1


def test_aseo_pequeno_no_se_amuebla_parcialmente():
    sesion = Sesion(SPEC)
    recinto(sesion, lado=2)
    antes = sesion.history.depth
    informe = modulo("muebles_auto").amueblar(sesion.ctx, (11, 21))
    assert not informe["colocadas"] and informe["omitidas"]
    assert not sesion.entidades("furniture") and sesion.history.depth == antes


def test_un_obstaculo_que_invade_el_diametro_nominal_no_pasa_por_facetado():
    comprobar = modulo("bano_distribucion").giro_libre
    exterior = [(0, 0), (3, 0), (3, 3), (0, 3)]
    angulo = math.pi / 16
    punto = (1.5 + 0.749 * math.cos(angulo), 1.5 + 0.749 * math.sin(angulo))
    obstaculo = [
        punto,
        (punto[0] + 0.01, punto[1]),
        (punto[0] + 0.01, punto[1] + 0.01),
        (punto[0], punto[1] + 0.01),
    ]
    assert not comprobar((1.5, 1.5), exterior, [], [obstaculo])


def test_los_aparatos_del_aseo_no_interpenetran_material():
    from itertools import combinations
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union

    sesion = Sesion(SPEC)
    entidad = recinto(sesion)
    informe = modulo("muebles_auto").proponer(sesion.document.doc, entidad)
    cuerpos = []
    for posicion, datos in informe["colocadas"]:
        if datos["solo_2d"]:
            continue
        caras, _volumen, _partes = modulo("muebles_modelo").solido(
            {**datos, "position": posicion}
        )
        cuerpos.append((datos["furniture_type"], caras))
    cotas = sorted(
        {
            p[2]
            for _tipo, caras in cuerpos
            for exterior, huecos in caras
            for anillo in [exterior, *huecos]
            for p in anillo
        }
    )

    def seccion(caras, cota):
        lineas = []
        soldador = modulo("geom.soldadura").Soldador()
        for exterior, huecos in caras:
            puntos = []
            for lazo in [exterior, *huecos]:
                for a, b in zip(lazo, lazo[1:] + lazo[:1]):
                    if (a[2] - cota) * (b[2] - cota) < 0:
                        t = (cota - a[2]) / (b[2] - a[2])
                        puntos.append(
                            (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                        )
            if len(puntos) == 2:
                unidos = [soldador.punto((*p, 0))[:2] for p in puntos]
                if math.dist(*unidos) > 1e-7:
                    lineas.append(LineString(unidos))
        # Oráculo conservador: llenar un hueco interior puede producir un aviso
        # adicional, pero no ocultar una interpenetración entre aparatos.
        resultado = unary_union(list(polygonize(unary_union(lineas))))
        if lineas:
            assert not resultado.is_empty, "El oráculo no ha cerrado el corte"
        return resultado

    for bajo, alto in zip(cotas, cotas[1:]):
        if alto - bajo < 1e-7:
            continue
        cota = (bajo + alto) / 2
        secciones = [(tipo, seccion(caras, cota)) for tipo, caras in cuerpos]
        for (primero, a), (segundo, b) in combinations(secciones, 2):
            assert a.intersection(b).area <= 1e-8, (
                primero,
                segundo,
                cota,
                a.intersection(b).area,
            )
