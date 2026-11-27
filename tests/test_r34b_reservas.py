# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cierra las reservas de patio y tubos con geometría, cálculo e historial reales.
import math
from copy import deepcopy

import ezdxf
import pytest

from arquitectura import cubiertas as C
from arquitectura import cubiertas_estructura as E
from arquitectura import estructura_calculo as calculo
from arquitectura import estructura_modelo as motor
from arquitectura.geom import dominio_cubierta as dominio
from tests import test_r34_estructura_cad as casos
from tests.escenarios_r27 import modulo
from tests.test_r28b_b0_cubiertas import cargar
from tests.test_wall_tools import Session

plugin = casos.plugin
reactor_on = casos.reactor_on


def patio(brochales=True):
    fuente = cargar(4)["model"]
    manuales = fuente["solution"]["facets"]
    fuente["solution"] = None
    fuente["structure"] = E.configuracion()
    fuente["structure"]["brochales"] = brochales
    fuente["layers"] = [
        {
            "id": "capa-patio",
            "material": "paquete",
            "thickness": fuente["thickness"]["value"],
        }
    ]
    fuente["structure"]["verification"] = motor.configuracion(fuente)
    fuente["structure"]["verification"].update(snow=0.8, densities={"paquete": 300})
    for perfil in fuente["structure"]["profiles"].values():
        perfil["resistance_class"] = "C24"
    return C.resolver(fuente, panos_manuales=manuales)


def crear_patio(plugin, brochales=True):
    sesion = Session(plugin)
    fuente = patio(brochales)
    fuente["level_id"] = modulo(plugin, "levels").load(sesion.document)["active"]
    fuente["base_offset"] = 3.0
    orden = modulo(plugin, "cubiertas_cad").crear(fuente)
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, orden, kind="roof"
    )
    return sesion, orden.entity


def test_patio_recortado_tiene_un_brochal_por_lado_y_acredita_los_24_pares():
    fuente = patio(False)
    cortados = {
        f["id"] for f in motor.verificar(fuente)["por_barra"] if "hueco" in f["motivo"]
    }
    assert len(cortados) == 24
    fuente["structure"]["brochales"] = True
    fuente = C.resolver(fuente)
    assert all(not f["holes"] for f in fuente["solution"]["facets"])
    piezas = E.generar(fuente)
    brochales = [p for p in piezas if p["role"] == "brochal"]
    assert len(brochales) == 4
    lados = {
        lado["id"]
        for lado in fuente["edges"]
        if lado["ring_id"] == fuente["holes"][0]["id"]
    }
    assert {
        ident
        for p in brochales
        for ident in p["support_declaration"]["source_edge_ids"]
    } == lados
    assert all(
        len(refs) == 1
        for p in brochales
        for refs in p["support_declaration"]["end_support_references"]
    )
    filas = motor.verificar(fuente)["por_barra"]
    assert all(f["estado"] in ("OK", "NO CUMPLE") for f in filas if f["id"] in cortados)
    assert E.generar(C.resolver(fuente)) == piezas


def test_reacciones_del_brochalo_llegan_a_los_enlaces_de_sus_extremos():
    fuente = patio()
    casos_por_id, _ = motor.preparar(fuente)
    por_referencia = {
        E.clave_referencia(c["pieza"]["reference"]): c for c in casos_por_id.values()
    }
    for caso in casos_por_id.values():
        if caso["papel"] != "brochal":
            continue
        assert caso["puntuales"]
        respuesta = calculo.respuesta_biapoyada(
            caso["luz"], caso["G"], [(x, g) for x, g, _ in caso["puntuales"]]
        )
        assert respuesta["reaccion_a"] + respuesta["reaccion_b"] == pytest.approx(
            caso["G"] * caso["luz"] + math.fsum(g for _, g, _ in caso["puntuales"])
        )
        for indice, refs in enumerate(
            caso["pieza"]["support_declaration"]["end_support_references"]
        ):
            receptor = por_referencia[E.clave_referencia(refs[0])]
            reaccion = respuesta["reaccion_a" if indice == 0 else "reaccion_b"]
            assert any(
                g == pytest.approx(reaccion) for _, g, _ in receptor["puntuales"]
            )


def test_sin_brochales_se_conserva_el_diagnostico_y_no_se_apoyan_en_correas():
    fuente = patio(False)
    assert not any(p["role"] == "brochal" for p in E.generar(fuente))
    afectados = [
        f for f in motor.verificar(fuente)["por_barra"] if "hueco" in f["motivo"]
    ]
    assert len(afectados) == 24 and all(f["estado"] == "SIN DATOS" for f in afectados)


def test_brochales_en_un_deshacer_rehacer_y_persistencia_dxf(plugin, tmp_path):
    sesion, techo = crear_patio(plugin, False)
    cad = modulo(plugin, "cubiertas_cad")
    inicial = cad.leer(techo)
    ids_iniciales = {
        p["id"] for p in modulo(plugin, "cubiertas_estructura").generar(inicial)
    }
    nuevo = deepcopy(inicial)
    nuevo["structure"]["brochales"] = True
    profundidad = sesion.history.depth
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, nuevo), kind="roof"
    )
    assert sesion.history.depth == profundidad + 1
    despues = cad.leer(techo)
    piezas = modulo(plugin, "cubiertas_estructura").generar(despues)
    assert len(piezas) == len(ids_iniciales) + 4
    assert ids_iniciales <= {p["id"] for p in piezas}
    contrato = modulo(plugin, "exchange").build(sesion.document.doc)
    sesion.history.undo()
    assert cad.leer(techo) == inicial
    sesion.history.redo()
    assert cad.leer(techo) == despues
    assert modulo(plugin, "exchange").build(sesion.document.doc) == contrato
    ruta = tmp_path / "patio.dxf"
    sesion.document.doc.saveas(ruta)
    dibujo = ezdxf.readfile(ruta)
    releida = next(
        e for e in dibujo.modelspace() if (sesion.meta(e) or {}).get("kind") == "roof"
    )
    assert cad.leer(releida) == despues


def test_copia_de_patio_conserva_referencias_sin_compartir_ids(plugin, reactor_on):
    from core import actions

    sesion, techo = crear_patio(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    originales = {sesion.meta(e)["id"] for e in casos.miembros(sesion)}
    grupo = list(sesion.document.doc.groups.get(cad.PREFIJO_GRUPO + techo.dxf.handle))
    sesion.history.execute(actions.copy_entities(grupo, 20, 0))
    fuentes = [
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "roof"
    ]
    copia = next(e for e in fuentes if e is not techo)
    copiada = cad.leer(copia)
    nuevas = modulo(plugin, "cubiertas_estructura").generar(copiada)
    assert len([p for p in nuevas if p["role"] == "brochal"]) == 4
    assert not originales & {p["id"] for p in nuevas}
    assert all(
        f["estado"] != "SIN DATOS"
        for f in modulo(plugin, "estructura_modelo").verificar(copiada)["por_barra"]
        if f["papel"] == "par"
    )
    sesion.history.undo()
    sesion.history.redo()
    restaurada = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("id") == copiada["id"]
    )
    assert cad.leer(restaurada) == copiada
