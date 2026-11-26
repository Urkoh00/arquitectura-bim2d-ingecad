# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: una edición de cubierta regenera sus barras y cantidades en el mismo Deshacer.
import csv
import math
from copy import deepcopy

import ezdxf
import pytest

from tests import test_r30_cubiertas_cad as techos
from tests.escenarios_r27 import modulo
from tests.test_c1_d2 import bridge

plugin = techos.plugin
reactor_on = techos.reactor_on


def crear_estructura(plugin):
    sesion, techo = techos.crear_caso(plugin, numero=1)
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(techo)
    modelo["structure"] = modulo(plugin, "cubiertas_estructura").configuracion()
    modelo["structure"].update(spacing_s=1.0, spacing_d=1.5)
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
    )
    return sesion, techo


def miembros(sesion):
    return [
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "roof_member"
    ]


def test_barras_bim_en_planta_contrato_nivel_y_solidos_cerrados(plugin):
    sesion, techo = crear_estructura(plugin)
    fuente = modulo(plugin, "cubiertas_cad").leer(techo)
    barras = miembros(sesion)
    assert len(barras) == 41
    contrato = modulo(plugin, "exchange").build(sesion.document.doc)
    bridge().validate_contract(contrato)
    piezas = [
        e for e in contrato["elements"] if e["ifc_class"] in ("IfcBeam", "IfcMember")
    ]
    assert len(piezas) == len(barras)
    assert {e["id"] for e in piezas} == {sesion.meta(e)["id"] for e in barras}
    assert all(
        e["level_id"] == fuente["level_id"] and e["params"]["roof_id"] == fuente["id"]
        for e in piezas
    )
    assert all(e["params"]["section"]["profile"] == "rect" for e in piezas)
    assert sum(e["quantities"]["NetVolume"] for e in piezas) == pytest.approx(
        modulo(plugin, "cubiertas").medir(fuente)["estructura"]["volumen_madera"]
    )


def test_pendiente_y_contorno_regeneran_sin_dobles_y_un_solo_deshacer(plugin):
    sesion, techo = crear_estructura(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    inter = modulo(plugin, "exchange")
    modelo = cad.leer(techo)
    antes = inter.build(sesion.document.doc)
    ids = {sesion.meta(e)["id"] for e in miembros(sesion)}
    for lado in modelo["edges"]:
        lado["slope"] = 0.75
    profundidad = sesion.history.depth
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
    )
    despues = inter.build(sesion.document.doc)
    assert despues != antes and sesion.history.depth == profundidad + 1
    assert {sesion.meta(e)["id"] for e in miembros(sesion)} == ids
    for _ in range(3):
        sesion.history.undo()
        assert inter.build(sesion.document.doc) == antes
        sesion.history.redo()
        assert inter.build(sesion.document.doc) == despues
        assert len(miembros(sesion)) == len(ids)
    modelo = cad.leer(techo)
    for vertice in modelo["outer"]["vertices"]:
        if vertice["xy"][0] == 8.0:
            vertice["xy"][0] = 10.0
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
    )
    assert len(miembros(sesion)) > len(ids)
    bridge().validate_contract(inter.build(sesion.document.doc))


def test_cuadro_y_csv_son_el_mismo_despiece_y_persisten_en_dxf(plugin, tmp_path):
    sesion, techo = crear_estructura(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(techo)
    modelo["structure"]["profiles"]["cumbrera"].update(material="acero", density=7850.0)
    modelo["structure"]["table_insert"] = [12.0, 0.0]
    modelo["structure"]["table_include_bim"] = True
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
    )
    fuente = cad.leer(techo)
    modulo_cad = modulo(plugin, "cubiertas_estructura_cad")
    fichero = tmp_path / "despiece.csv"
    resumen = modulo_cad.escribir_csv(fuente, fichero)
    with fichero.open(encoding="utf-8-sig", newline="") as entrada:
        filas = list(csv.DictReader(entrada, delimiter=";"))
    assert sum(int(f["piezas"]) for f in filas) == resumen["piezas"]
    assert sum(
        float(f["masa"]) for f in filas if f["material"] == "acero"
    ) == pytest.approx(resumen["masa_acero"])
    assert {
        fila["papel"]: float(fila["longitud"])
        for fila in filas
        if fila["registro"] == "arista"
    } == modulo(plugin, "cubiertas").medir(fuente)["longitudes"]
    textos = [
        e.dxf.text
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "roof_schedule"
    ]
    assert any("TOTAL: madera" in texto and "acero" in texto for texto in textos)
    assert any("ARISTAS DE LA CUBIERTA" in texto for texto in textos)
    destino = tmp_path / "subestructura_sintetica.dxf"
    sesion.document.doc.saveas(destino)
    dibujo = ezdxf.readfile(destino)
    otra = next(
        e for e in dibujo.modelspace() if (sesion.meta(e) or {}).get("kind") == "roof"
    )
    assert cad.leer(otra) == fuente
    assert (
        modulo(plugin, "exchange").build(dibujo)["elements"]
        == (modulo(plugin, "exchange").build(sesion.document.doc)["elements"])
    )


def test_rechazo_de_seccion_invalida_no_deja_geometria_ni_historial(plugin):
    sesion, techo = crear_estructura(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    anterior = modulo(plugin, "exchange").build(sesion.document.doc)
    modelo = deepcopy(cad.leer(techo))
    modelo["structure"]["profiles"]["par"]["width"] = 0.0
    profundidad = sesion.history.depth
    with pytest.raises(ValueError):
        cad.editar(techo, modelo)
    assert sesion.history.depth == profundidad
    assert modulo(plugin, "exchange").build(sesion.document.doc) == anterior


def test_cambia_el_nivel_sin_separar_la_estructura_del_techo(plugin):
    sesion, _techo = crear_estructura(plugin)
    niveles = modulo(plugin, "levels")
    catalogo = niveles.load(sesion.document)
    catalogo["levels"][0]["elevation"] = 2.0
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    niveles.apply(sesion.tool("MURO").ctx, catalogo)
    despues = modulo(plugin, "exchange").build(sesion.document.doc)
    a = {
        e["id"]: e
        for e in antes["elements"]
        if e["ifc_class"] in ("IfcBeam", "IfcMember")
    }
    b = {
        e["id"]: e
        for e in despues["elements"]
        if e["ifc_class"] in ("IfcBeam", "IfcMember")
    }
    assert a.keys() == b.keys()
    for ident in a:
        assert math.dist(
            a[ident]["params"]["axis"]["start"], b[ident]["params"]["axis"]["start"]
        ) == pytest.approx(2.0)
    sesion.history.undo()
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes


@pytest.mark.parametrize("operacion", ["copia", "simetria", "matriz"])
def test_copias_nativas_rehacen_con_uuid_y_reticula_coherentes(
    plugin, reactor_on, operacion
):
    from core import actions, modify

    sesion, techo = crear_estructura(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(techo)
    modelo["structure"].update(spacing_s=0.6, spacing_d=1.2)
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
    )
    seleccion = list(
        sesion.document.doc.groups.get(cad.PREFIJO_GRUPO + techo.dxf.handle)
    )
    iniciales = modulo(plugin, "exchange").build(sesion.document.doc)
    if operacion == "copia":
        orden = actions.copy_entities(seleccion, 20.0, 0.0)
    elif operacion == "simetria":
        orden = actions.mirror_entities(
            seleccion, (8.0, 0.0), (8.0, 8.0), keep_source=True
        )
    else:
        orden = modify.array_rect(seleccion, 2, 2, 20.0, 20.0)
    sesion.history.execute(orden)
    despues = modulo(plugin, "exchange").build(sesion.document.doc)
    bridge().validate_contract(despues)
    estructuras = [
        e for e in despues["elements"] if e["ifc_class"] in ("IfcBeam", "IfcMember")
    ]
    assert len(estructuras) == 59 * (4 if operacion == "matriz" else 2)
    assert len({e["id"] for e in estructuras}) == len(estructuras)
    if operacion == "simetria":
        copia = [e for e in estructuras if e["params"]["roof_id"] != modelo["id"]]
        for original in iniciales["elements"]:
            if original["ifc_class"] not in ("IfcBeam", "IfcMember"):
                continue
            eje = original["params"]["axis"]
            a, b = ([16 - eje[k][0], eje[k][1], eje[k][2]] for k in ("start", "end"))
            assert any(
                (
                    math.dist(a, p["params"]["axis"]["start"]) <= 1e-7
                    and math.dist(b, p["params"]["axis"]["end"]) <= 1e-7
                )
                or (
                    math.dist(a, p["params"]["axis"]["end"]) <= 1e-7
                    and math.dist(b, p["params"]["axis"]["start"]) <= 1e-7
                )
                for p in copia
            )
    for _ in range(3):
        sesion.history.undo()
        assert modulo(plugin, "exchange").build(sesion.document.doc) == iniciales
        sesion.history.redo()
        assert modulo(plugin, "exchange").build(sesion.document.doc) == despues


def test_perfiles_casi_iguales_no_se_confunden_por_su_rotulo(plugin):
    sesion, techo = crear_estructura(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    nombres = []
    for ancho in (0.080000001, 0.080000002):
        modelo = cad.leer(techo)
        modelo["structure"]["profiles"]["par"]["width"] = ancho
        modulo(plugin, "transactions").apply_architectural_change(
            sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
        )
        contrato = modulo(plugin, "exchange").build(sesion.document.doc)
        nombres.append(
            next(
                e["type_name"]
                for e in contrato["elements"]
                if e["params"].get("role") == "par"
            )
        )
    assert nombres[0] != nombres[1]
