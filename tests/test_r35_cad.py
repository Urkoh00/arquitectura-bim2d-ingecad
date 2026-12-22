# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la red de cubierta conserva sólidos, identidad, nivel e historial nativo.
import csv

import ezdxf
import pytest

from tests import test_r30_cubiertas_cad as techos
from tests.escenarios_r27 import modulo
from tests.test_c1_d2 import bridge

plugin = techos.plugin
reactor_on = techos.reactor_on


def crear(plugin):
    sesion, techo = techos.crear_caso(plugin, numero=1)
    cad = modulo(plugin, "cubiertas_cad")
    fuente = cad.leer(techo)
    fuente["drainage"] = modulo(plugin, "cubiertas_pluviales").configuracion()
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, fuente), kind="roof"
    )
    return sesion, techo


def test_red_real_en_contrato_y_dxf_sin_alterar_identidades_al_leer(plugin, tmp_path):
    sesion, techo = crear(plugin)
    exportar = modulo(plugin, "exchange")
    contrato = exportar.build(sesion.document.doc)
    bridge().validate_contract(contrato)
    piezas = [e for e in contrato["elements"] if e["params"].get("drainage")]
    assert sum(e["params"]["role"] == "bajante" for e in piezas) == 4
    assert all(e["ifc_class"] == {"cazoleta": "IfcWasteTerminal"}.get(e["params"]["role"], "IfcPipeSegment")
               for e in piezas)
    assert all(
        e["volume"] > 0 and e["level_id"] == sesion.meta(techo)["level_id"]
        for e in piezas
    )
    assert len({e["id"] for e in piezas}) == len(piezas)
    from arquitectura_ingecad.geom.soldadura import Soldador
    from tests.test_soldadura_lejos_del_origen import _cerrado

    for pieza in piezas:
        _cerrado(
            pieza["faces"],
            Soldador,
        )
    ruta = tmp_path / "pluviales_sinteticos.dxf"
    sesion.document.doc.saveas(ruta)
    dibujo = ezdxf.readfile(ruta)
    assert exportar.build(dibujo)["elements"] == contrato["elements"]


def test_editar_cubierta_regenera_red_en_un_paso_y_rehacer_es_identico(plugin):
    sesion, techo = crear(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    exportar = modulo(plugin, "exchange")
    antes = exportar.build(sesion.document.doc)
    fuente = cad.leer(techo)
    for vertice in fuente["outer"]["vertices"]:
        vertice["xy"][0] *= 1.5
    profundidad = sesion.history.depth
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, fuente), kind="roof"
    )
    despues = exportar.build(sesion.document.doc)
    assert despues != antes and sesion.history.depth == profundidad + 1
    for _ in range(3):
        sesion.history.undo()
        assert exportar.build(sesion.document.doc) == antes
        sesion.history.redo()
        assert exportar.build(sesion.document.doc) == despues


def test_cuadro_csv_y_medicion_comparten_tributarias_y_despiece(plugin, tmp_path):
    sesion, techo = crear(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    fuente = cad.leer(techo)
    fuente["drainage"].update(table_insert=[12.0, 5.0], table_include_bim=True)
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, fuente), kind="roof"
    )
    fuente = cad.leer(techo)
    ruta = tmp_path / "medicion.csv"
    modulo(plugin, "cubiertas_pluviales_cad").escribir_csv(fuente, ruta)
    with ruta.open(encoding="utf-8-sig", newline="") as entrada:
        filas = list(csv.DictReader(entrada, delimiter=";"))
    assert (
        sum(float(f["superficie"]) for f in filas if f["registro"] == "tributaria")
        == 48
    )
    assert sum(int(f["piezas"]) for f in filas if f["papel"] == "bajante") == 4
    assert sum(
        float(f["superficie"]) for f in filas if f["registro"] == "tramo"
    ) == pytest.approx(48)
    assert all(
        f["colector"] and f["referencia"]
        for f in filas
        if f["registro"] == "tributaria"
    )
    assert any(
        (sesion.meta(e) or {}).get("kind") == "roof_drainage_schedule"
        for e in sesion.document.doc.modelspace()
    )


@pytest.mark.parametrize("operacion", ["copia", "simetria", "matriz"])
def test_copias_nativas_no_duplican_uuid_y_rehacer_conserva_red(
    plugin, reactor_on, operacion
):
    from core import actions, modify

    sesion, techo = crear(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    grupo = sesion.document.doc.groups.get(cad.PREFIJO_GRUPO + techo.dxf.handle)
    seleccion = list(grupo)
    if operacion == "copia":
        orden = actions.copy_entities(seleccion, 20, 0)
    elif operacion == "simetria":
        orden = actions.mirror_entities(seleccion, (10, 0), (10, 10), keep_source=True)
    else:
        orden = modify.array_rect(seleccion, 2, 2, 20, 20)
    exportar = modulo(plugin, "exchange")
    antes = exportar.build(sesion.document.doc)
    sesion.history.execute(orden)
    despues = exportar.build(sesion.document.doc)
    piezas = [e for e in despues["elements"] if e["params"].get("drainage")]
    assert len({e["id"] for e in piezas}) == len(piezas)
    assert len(piezas) == 12 * (4 if operacion == "matriz" else 2)
    for _ in range(3):
        sesion.history.undo()
        assert exportar.build(sesion.document.doc) == antes
        sesion.history.redo()
        assert exportar.build(sesion.document.doc) == despues
