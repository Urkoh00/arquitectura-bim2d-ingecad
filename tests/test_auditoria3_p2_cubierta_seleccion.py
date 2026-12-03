# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los encuentros visibles resuelven sus muros y los datos inválidos cierran CUBCSV.
import pytest

from tests import test_ingecad_integration as integracion
from tests import test_r30_cubiertas_cad as modelos
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session, draw

plugin = integracion.plugin


def test_contornos_visibles_llevan_muros_unicos_a_la_cubierta(plugin, monkeypatch):
    sesion = Session(plugin)
    draw(sesion.tool("MURO"), (0, 0), (8, 0), (8, 6), (0, 6), (0, 0))
    bordes = [
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "junction_edge"
        and len(sesion.meta(e).get("wall_ids", [])) == 1
    ]
    assert len(bordes) >= 4
    cubiertas = modulo(plugin, "cubiertas")
    resolver = cubiertas.contorno_desde_muros
    recibidos = []

    def comprobar(documento, muros):
        muros = list(muros)
        recibidos.extend(muros)
        assert len({m.dxf.handle for m in muros}) == len(muros)
        assert all(sesion.meta(m)["kind"] == "wall" for m in muros)
        return resolver(documento, muros)

    monkeypatch.setattr(cubiertas, "contorno_desde_muros", comprobar)
    herramienta = sesion.tool("CUBIERTAARQ")
    antes = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)
    herramienta._preparar_fuente(sesion.document, [*bordes, bordes[0]])
    assert herramienta.desde_muros
    assert len(recibidos) == 4
    solucion = cubiertas.resolver(herramienta.modelo)
    assert cubiertas.medir(solucion)["area_planta"] == pytest.approx(8.3 * 6.3)
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == antes


@pytest.mark.parametrize("orden", ["CUBCSV", "-CUBCSV"])
def test_csv_con_fuente_invalida_informa_y_finaliza(plugin, orden):
    sesion, cubierta = modelos.crear_caso(plugin, numero=1)
    datos = sesion.meta(cubierta)
    datos["solution"] = None
    modulo(plugin, "architectural")._xdata(
        sesion.document.doc.modelspace(), cubierta, datos
    )
    herramienta = sesion.tool(orden)
    antes = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)
    herramienta.on_selection([cubierta])
    assert any("CUBCSV:" in str(texto) for texto in sesion.out)
    assert "<fin>" in sesion.out
    assert getattr(herramienta, "_campos_texto", None) is None
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == antes
