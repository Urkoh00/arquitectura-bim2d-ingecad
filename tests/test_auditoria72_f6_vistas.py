# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la poda conservadora y la proyección local conservan las vistas y no recuerdan otro modelo.
import math
from copy import deepcopy

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo
from tests.test_vistas_geometria import caja, muro_con_ventana

SPEC = cargar_perfil()


def referencia(elementos, camara):
    geometria = modulo("geom.vistas")
    elementos = [
        e
        for e in elementos
        if e.get("ifc_class") in geometria.CLASES and e.get("faces")
    ]
    cortes = geometria.cortes(elementos, camara)
    vistos = geometria.vistos(elementos, camara, cortes)
    cotas = [p[1] for corte in cortes for anillo in corte["anillos"] for p in anillo]
    cotas.extend(p[1] for a, b, _ in vistos for p in (a, b))
    return {
        "cortes": cortes,
        "vistos": vistos,
        "largo": camara.largo,
        "cotas": (min(cotas), max(cotas)) if cotas else (0.0, 0.0),
    }


def modelo(angulo=0):
    elementos = [
        muro_con_ventana("M", 0, 6, 0, 0.3, 3, 2, 3.2, 0.9, 2.1),
        caja("P", 2, 2, 0, 2.3, 2.3, 4),
        caja("LEJOS", 30, 30, 0, 31, 31, 10),
    ]
    giro = math.radians(angulo)

    def girar(p):
        return [
            p[0] * math.cos(giro) - p[1] * math.sin(giro),
            p[0] * math.sin(giro) + p[1] * math.cos(giro),
            p[2],
        ]

    for elemento in elementos:
        for cara in elemento["faces"]:
            cara["outer"] = [girar(p) for p in cara["outer"]]
            cara["holes"] = [[girar(p) for p in anillo] for anillo in cara["holes"]]
    return elementos, girar


@pytest.mark.parametrize("angulo", [0, 30, 90])
@pytest.mark.parametrize("seccion", [False, True])
def test_vista_identica_a_la_ruta_sin_optimizar(angulo, seccion):
    geometria = modulo("geom.vistas")
    elementos, girar = modelo(angulo)
    camara = geometria.Camara(
        girar((-1, 0.1, 0)),
        girar((7, 0.1, 0)),
        girar((0, 3, 0)),
        seccion=seccion,
        profundidad=6,
    )
    antes = deepcopy(elementos)
    assert geometria.vista(elementos, camara) == referencia(elementos, camara)
    assert elementos == antes


def test_vertices_repetidos_se_transforman_una_vez_por_vista(monkeypatch):
    geometria = modulo("geom.vistas")
    elementos = [caja(str(i), i * 2, 0, 0, i * 2 + 1, 0.3, 3) for i in range(20)]
    camara = geometria.Camara((-1, 0.1), (50, 0.1), (0, 3))
    original = camara.local
    llamadas = []

    def contar(punto):
        llamadas.append(tuple(punto))
        return original(punto)

    monkeypatch.setattr(camara, "local", contar)
    geometria.vista(elementos, camara)
    assert len(llamadas) <= len(
        {tuple(p) for e in elementos for c in e["faces"] for p in c["outer"]}
    )


def test_un_elemento_alejado_no_llega_al_corte_exacto(monkeypatch):
    geometria = modulo("geom.vistas")
    elementos = [caja(str(i), i * 10, 0, 0, i * 10 + 1, 0.3, 3) for i in range(20)]
    original = geometria._corte_elemento
    llamados = []

    def contar(elemento, camara):
        llamados.append(elemento["id"])
        return original(elemento, camara)

    monkeypatch.setattr(geometria, "_corte_elemento", contar)
    geometria.vista(elementos, geometria.Camara((-1, 0.1), (3, 0.1), (0, 3)))
    assert llamados == ["0"]


def test_reutilizar_camara_no_guarda_vertices_de_otro_modelo():
    geometria = modulo("geom.vistas")
    elementos, _ = modelo()
    camara = geometria.Camara((-1, -1), (7, -1), (0, 3), seccion=False)
    anterior = geometria.vista(elementos, camara)
    for cara in elementos[0]["faces"]:
        for punto in cara["outer"]:
            punto[2] += 2
        for anillo in cara["holes"]:
            for punto in anillo:
                punto[2] += 2
    actual = geometria.vista(elementos, camara)
    assert actual != anterior and actual == referencia(elementos, camara)
