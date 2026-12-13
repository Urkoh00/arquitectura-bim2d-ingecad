# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: aviso de vistas obsoletas, ficha de solo lectura y actualización idéntica por texto.
from copy import deepcopy
from types import SimpleNamespace

import ezdxf
import pytest

from tests import test_r29b_fichas_perfil as perfiles
from tests import test_r32_vistas_estado as casos
from tests.escenarios_r27 import modulo
from tests.test_vistas_arq import _detalles, casa

plugin = casos.plugin
qapp = perfiles.qapp


def cambiar_muro(sesion, ancla):
    dependencias = sesion.meta(ancla)["dependency_ids"]
    muro = next(e for ident, e in sesion.walls().items() if ident in dependencias)
    sesion.history.execute(modulo(sesion.plugin, "architectural_v10").edit_wall(muro, height=4.0))


def test_auditoria_avisa_y_no_modifica_geometria_contrato_ni_historial(plugin):
    sesion = casa(plugin)
    ancla = casos.crear_vista(sesion)
    cambiar_muro(sesion, ancla)
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    datos = deepcopy(sesion.meta(ancla))
    profundidad = sesion.history.depth
    informe = modulo(plugin, "quality").audit_architecture(sesion.document)
    assert "1 vistas obsoletas (Actualizar)" in informe["incidencias"]
    assert sesion.meta(ancla) == datos and sesion.history.depth == profundidad
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes
    modulo(plugin, "vistas_arq").actualizar(sesion.tool("SECCIONARQ").ctx, solo_obsoletas=True)
    assert not any(
        "vistas obsoletas" in aviso
        for aviso in modulo(plugin, "quality").audit_architecture(sesion.document)["incidencias"]
    )


@pytest.mark.parametrize("perfil", ["planos", "bim", "termico"])
def test_ficha_muestra_estado_de_solo_lectura_y_acciones_compartidas(
    plugin, qapp, monkeypatch, perfil
):
    monkeypatch.setenv("ARQ_PERFIL", perfil)
    sesion = casa(plugin)
    ancla = casos.crear_vista(sesion)
    cambiar_muro(sesion, ancla)
    ficha = modulo(plugin, "vistas_ficha")
    cuadro, leer = ficha.formulario(sesion.tool("SECCIONARQ").ctx, ancla)
    assert cuadro._arq["estado"].text() == "obsoleta"
    assert cuadro._arq["estado"].isReadOnly()
    assert cuadro._arq["id"].text() == sesion.meta(ancla)["id"]
    assert leer() == {"accion": "conservar"}
    cuadro._arq["accion"].setCurrentIndex(cuadro._arq["accion"].findData("actualizar"))
    historial = sesion.history.depth
    ficha.aplicar(sesion.tool("SECCIONARQ").ctx, ancla, leer())
    assert sesion.history.depth == historial + 1
    assert casos.estado(sesion, ancla)["estado"] == "al día"
    cuadro.close()
    cuadro.deleteLater()


def test_variante_propiedades_reutiliza_estado_y_actualizar_sin_dialogo(plugin, monkeypatch):
    sesion = casa(plugin)
    ancla = casos.crear_vista(sesion)
    cambiar_muro(sesion, ancla)
    detalle = _detalles(sesion, sesion.meta(ancla)["id"], 'titulo')[0]
    monkeypatch.setattr(sesion.services, "pick_entity", lambda _p: detalle)

    def prohibido(*_a, **_k):
        raise AssertionError("Una variante con guion no abre ventanas")

    monkeypatch.setattr(modulo(plugin, "vistas_ficha"), "formulario", prohibido)
    herramienta = sesion.tool("-PROPIEDADESARQ")
    herramienta.on_point((20.0, 0.0))
    assert any("Estado: obsoleta" in texto for texto in sesion.out)
    assert herramienta._campos_texto[0].clave == "accion"
    herramienta.on_option("Actualizar vista")
    assert casos.estado(sesion, ancla)["estado"] == "al día"


def test_detalles_y_doble_clic_resuelven_la_identidad_de_la_vista(plugin, monkeypatch):
    sesion = casa(plugin)
    ancla = casos.crear_vista(sesion)
    detalle = _detalles(sesion, sesion.meta(ancla)["id"], 'titulo')[0]
    propiedades = modulo(plugin, "arq_properties")
    assert propiedades.resolve_arch_entity(sesion.document, detalle)[0] is ancla
    llamadas = []
    monkeypatch.setattr(
        propiedades, "editar_propiedades", lambda ctx, e: llamadas.append(e) or True
    )
    assert modulo(plugin, "double_click").on_double_click(
        SimpleNamespace(document=sesion.document), detalle
    )
    assert llamadas == [ancla]


@pytest.mark.parametrize("orden", ["-SECCIONARQ", "-ALZADOARQ"])
def test_variante_de_vista_ofrece_actualizar_solo_obsoletas(plugin, orden):
    sesion = casa(plugin)
    ancla = casos.crear_vista(sesion)
    cambiar_muro(sesion, ancla)
    herramienta = sesion.tool(orden)
    assert herramienta.on_option("Obsoletas")
    assert casos.estado(sesion, ancla)["estado"] == "al día"


def test_guardar_y_recargar_conserva_la_huella_y_el_estado(plugin, tmp_path):
    sesion = casa(plugin)
    ancla = casos.crear_vista(sesion)
    original = deepcopy(sesion.meta(ancla))
    destino = tmp_path / "vista_sintetica_r32.dxf"
    sesion.document.doc.saveas(destino)
    dibujo = ezdxf.readfile(destino)
    _entidad, datos = modulo(plugin, "vistas_arq").vistas(dibujo)[0]
    assert datos == original
    assert modulo(plugin, "vistas_estado").estado(dibujo, datos)["estado"] == "al día"


def test_la_ayuda_incluye_variantes_y_actualizacion_selectiva(plugin):
    ayuda = modulo(plugin, "ayuda")
    assert {"-SECCIONARQ", "-ALZADOARQ"} <= ayuda.ordenes()
    assert any("Obsoletas" in linea for linea in ayuda.texto("R32"))
