# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cierra las reservas de patio y tubos con geometría, cálculo e historial reales.
import math
from copy import deepcopy

import ezdxf
import pytest

from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_estructura as E
from arquitectura_ingecad import estructura_calculo as calculo
from arquitectura_ingecad import estructura_catalogo as catalogo
from arquitectura_ingecad import estructura_modelo as motor
from arquitectura_ingecad import estructura_secciones as secciones
from arquitectura_ingecad.geom import dominio_cubierta as dominio
from arquitectura_ingecad.geom.solids import face_volume
from arquitectura_ingecad.geom.soldadura import Soldador
from tests import test_r34_estructura_cad as casos
from tests import test_r34_estructura_fichas as fichas
from tests.escenarios_r27 import modulo
from tests.test_r28b_b0_cubiertas import cargar
from tests.test_r37_modelo import modelo
from tests.test_soldadura_lejos_del_origen import _cerrado
from tests.test_wall_tools import Session

plugin = casos.plugin
reactor_on = casos.reactor_on
qapp = fichas.qapp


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


@pytest.mark.parametrize(
    "codigo", ["SHS-100x5", "SHS-120x5", "RHS-150x100x5", "RHS-200x100x6"]
)
def test_tubo_hueco_con_radios_pared_cerrada_volumen_y_masa(codigo):
    ficha = catalogo.obtener(codigo)
    assert ficha["r_ext"] == 2 * ficha["espesor"] and ficha["r_int"] == ficha["espesor"]
    perfil = secciones.asignar(codigo)
    exterior, huecos = secciones.anillos(perfil)
    assert len(huecos) == 1 and dominio.contiene((0, 0), huecos[0])
    area_exacta = ficha["b"] * ficha["h"] - (4 - math.pi) * ficha["r_ext"] ** 2
    area_exacta -= (ficha["b"] - 2 * ficha["espesor"]) * (
        ficha["h"] - 2 * ficha["espesor"]
    ) - (4 - math.pi) * ficha["r_int"] ** 2
    assert secciones.area(perfil) == pytest.approx(area_exacta, rel=3e-4)
    caras, volumen = secciones.solido([0, 0, 0], [3, 4, 12], perfil)
    assert _cerrado([{"outer": a, "holes": h} for a, h in caras], Soldador)
    assert face_volume(caras) == pytest.approx(volumen)
    assert volumen == pytest.approx(13 * secciones.area(perfil))
    assert volumen * perfil["density"] == pytest.approx(13 * ficha["peso"])
    assert caras[0][1] and caras[1][1]
    assert secciones.area(perfil) < perfil["width"] * perfil["height"]


@pytest.mark.parametrize("familia", ["SHS", "RHS", "tubulares"])
def test_automatico_elige_el_menor_tubo_admisible_y_no_asigna_al_proponer(familia):
    fuente = modelo()
    fuente["structure"]["profiles"]["par"].update(
        material="acero", resistance_class="S275", density=7850
    )
    fuente["structure"]["verification"]["families"]["par"] = familia
    fuente = C.resolver(fuente)
    antes = deepcopy(fuente)
    propuesta = motor.proponer(fuente)
    elegido = next(p for p in propuesta if p["papel"] == "par")
    assert elegido["codigo"].startswith(
        ("SHS", "RHS") if familia == "tubulares" else familia
    )
    ficha = catalogo.obtener(elegido["codigo"])
    for candidato in motor.candidatos(fuente, "par"):
        if candidato["area"] >= ficha["area"]:
            continue
        copia = deepcopy(fuente)
        copia["structure"]["profiles"]["par"] = secciones.asignar(candidato["code"])
        assert any(
            g["estado"] != "OK"
            for g in motor.verificar(C.resolver(copia))["grupos"]
            if g["papel"] == "par"
        )
    aplicada = deepcopy(fuente)
    for item in propuesta:
        aplicada["structure"]["profiles"][item["papel"]] = item["perfil"]
    aplicada = C.resolver(aplicada)
    assert all(
        g["estado"] == "OK"
        for g in motor.verificar(aplicada)["grupos"]
        if g["papel"] == "par"
    )
    assert fuente == antes


def test_radios_y_pared_escalan_sin_cambiar_iy_tabular():
    perfil = secciones.asignar("SHS-100x5")
    originales = secciones.propiedades(perfil)
    perfil.update(section_scale=2.0, width=0.2, height=0.2)
    propiedades = secciones.propiedades(perfil)
    assert propiedades["r_ext"] == 2 * originales["r_ext"]
    assert propiedades["espesor"] == 2 * originales["espesor"]
    assert propiedades["Iy"] == 16 * originales["Iy"]


def test_familias_compartidas_por_ficha_texto_y_aplicacion_con_un_deshacer(
    plugin, qapp
):
    from tests.test_r37_ordenes import preparado

    sesion, techo = preparado(plugin)
    tools = modulo(plugin, "estructura_tools")
    cad = modulo(plugin, "cubiertas_cad")
    cuadro, leer = tools.formulario(sesion.tool("MURO").ctx, cad.leer(techo), None)
    for clave, valor in (
        ("action", "configurar"),
        ("family.par", "SHS"),
        ("section.par", "medida:S275"),
    ):
        control = cuadro._arq[clave]
        control.setCurrentIndex(control.findData(valor))
    cuadro._arq["rho.par"].setText("7850")
    esperado = tools.configurar(cad.leer(techo), leer())
    cuadro.close()
    cuadro.deleteLater()
    herramienta = sesion.tool("-ESTRUCTURAVERIFICAR")
    herramienta.on_selection([techo])
    fichas.responder(
        herramienta,
        {
            "action": "Configurar",
            "family.par": "SHS",
            "section.par": "Rectangular a medida S275",
            "rho.par": "7850",
        },
    )
    assert cad.leer(techo) == esperado
    profundidad = sesion.history.depth
    herramienta = sesion.tool("-ESTRUCTURAVERIFICAR")
    herramienta.on_selection([techo])
    fichas.responder(herramienta, {"action": "Aplicar propuesta"})
    aplicada = cad.leer(techo)
    assert aplicada["structure"]["profiles"]["par"]["catalogue_code"].startswith("SHS")
    assert sesion.history.depth == profundidad + 1
    contrato = modulo(plugin, "exchange").build(sesion.document.doc)
    assert all(
        e["faces"][0]["holes"]
        for e in contrato["elements"]
        if e["params"].get("role") == "par"
    )
    sesion.history.undo()
    assert cad.leer(techo) == esperado
    sesion.history.redo()
    assert cad.leer(techo) == aplicada
