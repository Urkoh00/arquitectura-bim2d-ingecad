# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la red se puede ocultar en planta sin borrarla; cuadro y CSV sitúan sus bajantes reales.
import csv

import pytest

from tests import test_r35_cad as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin


def test_ocultar_la_red_en_planta_no_la_retira_del_modelo(plugin):
    sesion, fuente = casos.crear(plugin)
    modelo = modulo(plugin, "cubiertas_cad").leer(fuente)
    red = modulo(plugin, "cubiertas_pluviales_cad")
    nivel = modulo(plugin, "levels").load(sesion.document)["levels"][0]
    antes = red.elementos(modelo, nivel)
    assert antes
    modelo["representation"] = {"enabled": True, "pluviales": False}
    assert red.dibujar(sesion.document.doc.modelspace(), fuente, modelo, nivel["elevation"]) == []
    assert red.elementos(modelo, nivel) == antes


def test_cuadro_y_csv_situan_las_bajantes_y_la_pendiente(plugin, tmp_path):
    sesion, fuente = casos.crear(plugin)
    modelo = modulo(plugin, "cubiertas_cad").leer(fuente)
    modelo["drainage"]["table_insert"] = [12, 8]
    modelo = modulo(plugin, "cubiertas").resolver(modelo)
    red = modulo(plugin, "cubiertas_pluviales_cad")
    entidades = red.dibujar(sesion.document.doc.modelspace(), fuente, modelo, 0)
    textos = [e.dxf.text for e in entidades if e.dxftype() == "TEXT"]
    assert any("Pendiente" in t for t in textos)
    assert any("B1" in t and "X=" in t and "Y=" in t for t in textos)
    ruta = tmp_path / "pluviales.csv"
    red.escribir_csv(modelo, ruta)
    with ruta.open(encoding="utf-8-sig", newline="") as fichero:
        filas = list(csv.DictReader(fichero, delimiter=";"))
    posiciones = [f for f in filas if f["registro"] == "posicion_bajante"]
    piezas = [
        p for p in modulo(plugin, "cubiertas_pluviales").generar(modelo) if p["role"] == "bajante"
    ]
    assert len(posiciones) == len(piezas)
    for fila, pieza in zip(posiciones, piezas):
        assert float(fila["x"]) == pytest.approx(pieza["a"][0] + modelo["origin_xy"][0])
        assert float(fila["y"]) == pytest.approx(pieza["a"][1] + modelo["origin_xy"][1])
        assert float(fila["pendiente_pct"]) == pytest.approx(modelo["drainage"]["slope_pct"])


def test_trazado_disponible_en_planos_sin_campos_de_dimensionado(plugin, monkeypatch):
    perfiles = modulo(plugin, "perfiles")
    assert perfiles.disponible("PLUVIALCUBIERTA", perfiles.PLANOS)
    _sesion, fuente = casos.crear(plugin)
    modelo = modulo(plugin, "cubiertas_cad").leer(fuente)
    monkeypatch.setenv("ARQ_PERFIL", "planos")
    lista, datos = modulo(plugin, "cubiertas_pluviales_tools").campos(modelo)
    assert "intensity" not in {campo.clave for campo in lista}
    assert datos["intensity"] == modelo["drainage"]["intensity"]


@pytest.mark.parametrize("seccion", [False, True])
def test_vistas_consumen_los_solidos_reales_de_bajantes(plugin, seccion):
    sesion, _fuente = casos.crear(plugin)
    elementos = modulo(plugin, "exchange").build(sesion.document.doc)["elements"]
    bajantes = [e for e in elementos if e["params"].get("role") == "bajante"]
    assert bajantes
    puntos = [p for e in elementos for cara in e["faces"] for p in cara["outer"]]
    izquierda = min(p[0] for p in puntos) - 1
    derecha = max(p[0] for p in puntos) + 1
    frente = min(p[1] for p in puntos) - 1
    if seccion:
        frente = bajantes[0]["params"]["axis"]["start"][1]
    vistas = modulo(plugin, "geom.vistas")
    camara = vistas.Camara(
        (izquierda, frente), (derecha, frente), (izquierda, frente + 1), seccion=seccion
    )
    vista = vistas.vista(elementos, camara)
    observados = {linea[2] for linea in vista["vistos"]}
    observados.update(corte["id"] for corte in vista["cortes"])
    assert observados.intersection(e["id"] for e in bajantes)
