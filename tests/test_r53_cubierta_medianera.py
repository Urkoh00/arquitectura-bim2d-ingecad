# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la medianera no genera faldón; se anota su borde y se rechaza el cierre imposible.
import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def caso(plugin):
    sesion = Session(plugin)
    modelo = modulo(plugin, "cubiertas").crear_fuente(
        [(0, 0), (10, 0), (10, 8), (0, 8)], nivel_id="nivel", pendiente=0.32
    )
    return sesion, modelo


def test_medianera_por_lado_no_avanza_y_se_anota(plugin):
    sesion, modelo = caso(plugin)
    ficha = modulo(plugin, "cubiertas_ficha")
    lista, datos = ficha.campos(modelo, {"levels": [{"id": "nivel", "name": "Planta"}]})
    lado = modelo["edges"][0]["id"]
    campo = next(c for c in lista if c.clave == lado + ".role")
    datos.update(detalle_por_lado=True, rep_enabled=True)
    datos[lado + ".role"] = campo.leer("medianera")
    cubiertas = modulo(plugin, "cubiertas")
    resuelto = cubiertas.resolver(ficha.aplicar_campos(modelo, datos))
    assert resuelto["edges"][0]["role"] == "gable"
    assert resuelto["edges"][0]["slope"] is None
    assert all(lado not in f["source_edge_ids"] for f in resuelto["solution"]["facets"])
    assert cubiertas.medir(resuelto)["area_planta"] == pytest.approx(80)
    assert any(a["rol"] == "medianera" for a in cubiertas.clasificar_aristas(resuelto))
    espacio = sesion.document.doc.modelspace()
    fuente = espacio.add_lwpolyline([(0, 0), (10, 0), (10, 8), (0, 8)], close=True)
    creadas = modulo(plugin, "cubiertas_representacion_cad").dibujar(espacio, fuente, resuelto, 0)
    assert any("Medianera" in getattr(e.dxf, "text", "") for e in creadas)


def test_todos_los_lados_sin_faldon_rechazan_el_cierre(plugin):
    _sesion, modelo = caso(plugin)
    ficha = modulo(plugin, "cubiertas_ficha")
    _lista, datos = ficha.campos(modelo, {"levels": [{"id": "nivel", "name": "Planta"}]})
    datos["detalle_por_lado"] = True
    for lado in modelo["edges"]:
        datos[lado["id"] + ".role"] = "medianera"
    with pytest.raises(ValueError, match="aleros"):
        modulo(plugin, "cubiertas").resolver(ficha.aplicar_campos(modelo, datos))
