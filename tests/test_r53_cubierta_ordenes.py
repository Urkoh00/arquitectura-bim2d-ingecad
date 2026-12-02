# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: edición con identidad e historial; el CSV consulta las áreas sin abrir ventanas.
import csv
import math

import pytest

from tests import test_r30_cubiertas_cad as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin


def test_cubedit_sin_dialogos_reutiliza_campos_y_un_deshacer(plugin, monkeypatch):
    sesion, fuente = casos.crear_caso(plugin, 1)
    cad = modulo(plugin, "cubiertas_cad")
    anterior = cad.leer(fuente)

    def prohibido(*args):
        raise AssertionError("Una variante con guion no abre ventanas")

    monkeypatch.setattr(modulo(plugin, "cubiertas_ficha"), "formulario", prohibido)
    herramienta = sesion.tool("-CUBEDIT")
    herramienta.on_selection([fuente])
    cambio = False
    for _ in range(150):
        if herramienta._campos_texto is None:
            break
        campo = herramienta._campos_texto[herramienta._indice_texto]
        if campo.clave == "pendiente_unica":
            herramienta.on_option("90°")
            assert cad.leer(fuente) == anterior
            herramienta.on_option("32")
            cambio = True
        else:
            herramienta.on_enter()
    assert cambio and herramienta._campos_texto is None
    nuevo = cad.leer(fuente)
    assert nuevo["id"] == anterior["id"]
    assert all(lado["slope"] == pytest.approx(0.32) for lado in nuevo["edges"])
    sesion.history.undo()
    assert cad.leer(fuente) == anterior
    sesion.history.redo()
    assert cad.leer(fuente) == nuevo


def test_cubcsv_guarda_el_cuadro_real_sin_alterar_modelo_ni_historial(plugin, tmp_path):
    sesion, fuente = casos.crear_caso(plugin, 1)
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(fuente)
    ruta = tmp_path / "superficies cubierta.csv"
    herramienta = sesion.tool("-CUBCSV")
    herramienta.on_selection([fuente])
    herramienta.on_option(str(ruta))
    with ruta.open(encoding="utf-8", newline="") as fichero:
        filas = list(csv.DictReader(fichero, delimiter=";"))
    total = next(f for f in filas if f["nombre"] == "TOTAL")
    medicion = modulo(plugin, "cubiertas").medir(modelo)
    assert float(total["area_proyectada"]) == pytest.approx(medicion["area_planta"])
    assert float(total["area_real"]) == pytest.approx(medicion["area_faldones"])
    assert cad.leer(fuente) == modelo
    sesion.history.undo()
    assert not [
        e for e in sesion.document.doc.modelspace() if (sesion.meta(e) or {}).get("kind") == "roof"
    ]


def test_csv_del_caso_analitico_de_ochenta_metros(plugin, tmp_path):
    cubiertas = modulo(plugin, "cubiertas")
    modelo = cubiertas.resolver(
        cubiertas.crear_fuente([(0, 0), (10, 0), (10, 8), (0, 8)], nivel_id="nivel", pendiente=0.32)
    )
    ruta = tmp_path / "referencia.csv"
    modulo(plugin, "cubiertas_representacion").escribir_csv(modelo, ruta)
    with ruta.open(encoding="utf-8", newline="") as fichero:
        filas = list(csv.DictReader(fichero, delimiter=";"))
    assert len(filas) == 5
    assert float(filas[-1]["area_proyectada"]) == pytest.approx(80)
    assert float(filas[-1]["area_real"]) == pytest.approx(80 * math.hypot(1, 0.32))
