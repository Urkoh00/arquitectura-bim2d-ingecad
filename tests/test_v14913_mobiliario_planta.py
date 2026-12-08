# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: convenciones de planta de la biblioteca corregidas en 1.49.13 (camas, asientos, mesas).
import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo

cargar_perfil()

CATALOGO = modulo("muebles_catalogo")
TRAZOS = modulo("muebles_trazos")


def _planta(tipo):
    """Trazos normalizados (0..1) antes de escalar: así se leen las proporciones."""
    trazador = TRAZOS.Trazador()
    datos = CATALOGO.definicion(tipo)
    if tipo.startswith("cama_") or tipo in ("canape", "litera", "cuna"):
        TRAZOS.camas(trazador, tipo)
    elif tipo.startswith("mesa_"):
        TRAZOS.mesas(trazador, tipo, datos)
    else:
        TRAZOS.asientos(trazador, tipo)
    return trazador.trazos


@pytest.mark.parametrize("tipo", ["cama_individual", "cama_doble", "canape", "litera"])
def test_la_colcha_es_cerrada_y_tiene_la_esquina_doblada(tipo):
    trazos = _planta(tipo)
    colcha = [t for t in trazos if t["closed"] and len(t["points"]) == 5]
    assert len(colcha) == 1
    # sin la colcha abierta de la versión anterior
    assert not any(t["points"][:2] == [(0.04, 0.1), (0.96, 0.1)] for t in trazos)


def test_el_canape_no_lleva_una_diagonal_suelta_sino_el_contorno_del_arcon():
    trazos = _planta("canape")
    (x0, y0), (x1, y1) = (0.12, 0.2), (0.88, 0.6)        # la raya de la versión anterior
    assert not any(t["points"] == [(x0, y0), (x1, y1)] for t in trazos)
    assert sum(1 for t in trazos if t["closed"] and t["points"][0] == (0.015, 0.015)) == 1


def test_la_cuna_tiene_piecero_y_barrotes_sin_almohada():
    trazos = _planta("cuna")
    cajas = [t for t in trazos if t["closed"]]
    assert len(cajas) == 4                              # contorno, cabecero, piecero, colchón
    barrotes = [t for t in trazos if not t["closed"]]
    assert len(barrotes) == 10
    assert {round(t["points"][0][0], 2) for t in barrotes} == {0.0, 0.94}
    piezas = {p["nombre"] for p in CATALOGO.geometria(CATALOGO.definicion("cuna"))["piezas"]}
    assert "Almohada" not in piezas and {"Cabecero", "Piecero"} <= piezas


def test_la_litera_dibuja_su_escalera_dentro_de_la_huella():
    trazos = _planta("litera")
    largueros = [t for t in trazos if not t["closed"]
                 and t["points"][0][0] == t["points"][1][0] in (0.84, 0.96)]
    assert len(largueros) == 2
    assert all(0 <= x <= 1 and 0 <= y <= 1 for t in trazos for x, y in t["points"])


@pytest.mark.parametrize("tipo", ["sillon", "sofa_2", "sofa_3"])
def test_los_cojines_quedan_centrados_entre_los_brazos(tipo):
    trazos = _planta(tipo)
    cojines = [t["points"] for t in trazos[2:] if t["closed"]]
    izquierda = min(p[0] for c in cojines for p in c)
    derecha = max(p[0] for c in cojines for p in c)
    assert izquierda - 0.08 == pytest.approx(0.92 - derecha)


@pytest.mark.parametrize("tipo", ["silla", "asiento_ducha"])
def test_silla_sin_brazos(tipo):
    assert all(t["closed"] for t in _planta(tipo))


@pytest.mark.parametrize("tipo", ["mesa_centro", "mesa_jardin", "banco_jardin", "consola",
                                  "escritorio", "tocador"])
def test_tableros_sin_tiradores_de_mueble_contenedor(tipo):
    planta = CATALOGO.simbolo(CATALOGO.definicion(tipo))
    datos = CATALOGO.definicion(tipo)
    cortas = [t for t in planta if not t["closed"] and len(t["points"]) == 2
              and abs(t["points"][1][0] - t["points"][0][0]) == pytest.approx(0.15 * datos["width"])]
    assert cortas == []
