# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el amueblado optimizado da el mismo resultado y hace menos operaciones (contadores, no tiempos).
"""Parte 6 (rendimiento). Las pruebas no miden segundos —dependen de la máquina—:

- *Equivalencia*: se desactiva toda poda por cajas (``boxes_apart`` siempre falso) y el
  resultado debe ser el mismo que con la poda activa.
- *Operaciones*: se cuentan lecturas de XDATA y llamadas geométricas, que son estables.
"""

import math

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo
from tests.test_r49_ficha_y_amueblado import crear_recinto

SPEC = cargar_perfil()
USOS = ("Cocina", "Dormitorio", "Salón", "Baño", "Lavandería")


def cuadricula(k, lado=5.0):
    from scripts.medir_rendimiento import construir

    return construir(k, lado=lado, puertas_por_recinto=2, usos=USOS)


def aseo(sesion, angulo=0, origen=(100.0, 100.0)):
    a = math.radians(angulo)
    puntos = [
        (
            origen[0] + px * math.cos(a) - py * math.sin(a),
            origen[1] + px * math.sin(a) + py * math.cos(a),
        )
        for px, py in ((0, 0), (3, 0), (3, 3), (0, 3))
    ]
    crear_recinto(sesion, "Aseo accesible", puntos=puntos)
    return [
        e for e in sesion.entidades("space") if "Aseo" in str(sesion.datos(e)["use"])
    ][-1]


def sin_ids(valor):
    """Quita los identificadores aleatorios de cada ejecución; el resto se compara exacto."""
    if isinstance(valor, dict):
        return {k: sin_ids(v) for k, v in valor.items() if k != "recinto_id"}
    if isinstance(valor, (list, tuple)):
        return [sin_ids(v) for v in valor]
    return valor


def contar(monkeypatch, objetivos):
    cuentas = {nombre: 0 for _, _, nombre in objetivos}
    for propietario, atributo, nombre in objetivos:
        original = getattr(propietario, atributo)

        def envuelto(*a, _o=original, _n=nombre, **kw):
            cuentas[_n] += 1
            return _o(*a, **kw)

        monkeypatch.setattr(propietario, atributo, envuelto)
    return cuentas


def test_la_poda_por_cajas_no_cambia_ninguna_propuesta(monkeypatch):
    sesion = cuadricula(2)
    dibujo = sesion.document.doc
    auto = modulo("muebles_auto")
    poligonos = modulo("geom.polygon")
    espacios = sesion.entidades("space")
    con_poda = [sin_ids(auto.proponer(dibujo, e)) for e in espacios]
    assert any(p["colocadas"] for p in con_poda)
    monkeypatch.setattr(poligonos, "boxes_apart", lambda *_a, **_k: False)
    sin_poda = [sin_ids(auto.proponer(dibujo, e)) for e in espacios]
    assert con_poda == sin_poda


@pytest.mark.parametrize("angulo", (0, 30, 90))
def test_el_aseo_accesible_no_cambia_al_reutilizar_piezas_convexas(monkeypatch, angulo):
    sesion = cuadricula(1)
    entidad = aseo(sesion, angulo)
    dibujo = sesion.document.doc
    bano = modulo("bano_distribucion")
    poligonos = modulo("geom.polygon")
    con_poda = sin_ids(bano.proponer(dibujo, entidad))
    assert len(con_poda["colocadas"]) == 14
    monkeypatch.setattr(poligonos, "boxes_apart", lambda *_a, **_k: False)
    assert sin_ids(bano.proponer(dibujo, entidad)) == con_poda


def test_barridos_decodifica_cada_entidad_una_sola_vez(monkeypatch):
    sesion = cuadricula(2)
    dibujo = sesion.document.doc
    entidades = len(list(dibujo.modelspace()))
    for nombre, destino in (
        ("muebles_auto", "barridos"),
        ("bano_distribucion", "barridos_puertas"),
    ):
        componente = modulo(nombre)
        cuentas = contar(monkeypatch, [(componente, "metadata", "lecturas")])
        getattr(componente, destino)(dibujo, 0)
        assert cuentas["lecturas"] == entidades, nombre


def test_las_reservas_lejanas_no_llegan_a_la_interseccion(monkeypatch):
    """En una cuadrícula de 16 recintos, una propuesta solo cruza geometría vecina.

    Se exige una cota holgada, lejos del producto candidatos × reservas.
    """
    sesion = cuadricula(4)
    dibujo = sesion.document.doc
    poligonos = modulo("geom.polygon")
    cuentas = contar(monkeypatch, [(poligonos, "overlap_area", "interseccion")])
    espacio = sesion.entidades("space")[len(sesion.entidades("space")) // 2]
    modulo("muebles_auto").proponer(dibujo, espacio)
    assert cuentas["interseccion"] <= 150


def test_el_aseo_calcula_las_piezas_convexas_de_los_obstaculos_una_vez(monkeypatch):
    sesion = cuadricula(3)
    entidad = aseo(sesion)
    poligonos = modulo("geom.polygon")
    cuentas = contar(monkeypatch, [(poligonos, "convex_parts", "piezas")])
    modulo("bano_distribucion").proponer(sesion.document.doc, entidad)
    # La cota protege la reutilización sin depender de segundos de ejecución.
    assert cuentas["piezas"] <= 80


def test_banco_usa_muros_compartidos_y_superficies_interiores():
    from scripts.medir_rendimiento import construir

    sesion = construir(2)
    muros = [sesion.datos(e) for e in sesion.entidades("wall")]
    tramos = [tuple(sorted((tuple(m["a"]), tuple(m["b"])))) for m in muros]
    assert len(tramos) == len(set(tramos)) == 12
    assert len(sesion.entidades("space")) == 4
    assert all(
        sesion.datos(e)["area"] == pytest.approx(4.7 * 4.7)
        for e in sesion.entidades("space")
    )
