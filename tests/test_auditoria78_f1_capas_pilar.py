# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la regeneración registra las capas del recubrimiento y conserva su identidad al deshacer.
from copy import deepcopy

import pytest

from core.document import Document
from core.layers import NewLayerCommand
from tests.escenarios_r27 import modulo
from tests import test_ingecad_integration as integracion
from tests.test_wall_tools import Session


plugin = integracion.plugin
PARTICIONES = "ARQ-PARTICIONES"
AISLAMIENTOS = "ARQ-AISLAMIENTOS"


def caso(plugin, aislamiento="sin", recubrimiento=0.07):
    """El DXF de origen es válido y aún no contiene capas de dibujo derivado."""
    sesion = Session(plugin)
    muros = modulo(plugin, "architectural_v10")
    pilares = modulo(plugin, "columns")
    for nombre in (muros.WALL_LAYER, pilares.PILLAR_LAYER):
        sesion.history.execute(NewLayerCommand(nombre))
    puntos = [(0, 0), (6, 0), (6, 5), (0, 5), (0, 0)]
    for inicio, final in zip(puntos, puntos[1:]):
        sesion.history.execute(muros.create_wall(
            inicio, final, 0.2, 3, 0, "eje", wall_category="fachada"))
    sesion.history.execute(pilares.column_command((2, 2), {
        "shape": "rect", "width": 0.3, "depth": 0.3, "height": 3,
        "base": 0, "rotation": 0, "cover": recubrimiento,
        "insulation_mode": aislamiento, "insulation_thickness": 0.05,
    }))
    comprobar_capas(sesion.document.doc)
    return sesion


def comprobar_capas(dibujo):
    assert not [entidad.dxf.layer for entidad in dibujo.modelspace()
                if entidad.dxf.layer not in dibujo.layers]


def detalles(sesion):
    return [entidad for entidad in sesion.document.doc.modelspace()
            if (sesion.meta(entidad) or {}).get("cover_role")]


def regenerar(sesion, plugin):
    cambio = modulo(plugin, "wall_network").RegenerateContoursCommand()
    sesion.history.execute(cambio)
    return cambio


@pytest.mark.parametrize("perfil", ["planos", "termico"])
@pytest.mark.parametrize("aislamiento", ["sin", "con"])
def test_unionesarq_crea_solo_las_capas_usadas(plugin, monkeypatch, perfil, aislamiento):
    monkeypatch.setenv("ARQ_PERFIL", perfil)
    sesion = caso(plugin, aislamiento)
    contexto = sesion.tool("MURO").ctx
    plugin.commands["UNIONESARQ"](contexto)
    comprobar_capas(sesion.document.doc)
    assert PARTICIONES in sesion.document.doc.layers
    assert (AISLAMIENTOS in sesion.document.doc.layers) == (aislamiento == "con")
    assert {e.dxf.layer for e in detalles(sesion)} == (
        {PARTICIONES, AISLAMIENTOS} if aislamiento == "con" else {PARTICIONES})


@pytest.mark.parametrize("aislamiento", ["sin", "con"])
def test_tres_ciclos_conservan_capas_y_entidades(plugin, aislamiento):
    sesion = caso(plugin, aislamiento)
    huella = modulo(plugin, "conversion_plan").fingerprint
    antes = huella(sesion.document.doc)
    profundidad = sesion.history.depth
    regenerar(sesion, plugin)
    despues = huella(sesion.document.doc)
    capas = {e.dxf.layer for e in detalles(sesion)}
    identidades = {nombre: sesion.document.doc.layers.get(nombre).dxf.handle
                   for nombre in capas}
    entidades = {e.dxf.handle for e in detalles(sesion)}
    assert sesion.history.depth == profundidad + 1
    for _ in range(3):
        sesion.history.undo()
        assert huella(sesion.document.doc) == antes
        assert all(nombre not in sesion.document.doc.layers for nombre in capas)
        sesion.history.redo()
        comprobar_capas(sesion.document.doc)
        assert huella(sesion.document.doc) == despues
        assert {e.dxf.handle for e in detalles(sesion)} == entidades
        assert {nombre: sesion.document.doc.layers.get(nombre).dxf.handle
                for nombre in capas} == identidades


@pytest.mark.parametrize("estado", ["normal", "bloqueada", "apagada", "inutilizada"])
def test_no_se_apropia_de_capas_preexistentes(plugin, estado):
    sesion = caso(plugin, "con")
    for nombre in (PARTICIONES, AISLAMIENTOS):
        capa = sesion.document.doc.layers.add(nombre, color=2, lineweight=50)
        if estado == "bloqueada":
            capa.lock()
        elif estado == "apagada":
            capa.off()
        elif estado == "inutilizada":
            capa.freeze()
    originales = {nombre: deepcopy(sesion.document.doc.layers.get(nombre).dxfattribs())
                  for nombre in (PARTICIONES, AISLAMIENTOS)}
    regenerar(sesion, plugin)
    for accion in (sesion.history.undo, sesion.history.redo):
        accion()
        comprobar_capas(sesion.document.doc)
        assert {nombre: sesion.document.doc.layers.get(nombre).dxfattribs()
                for nombre in originales} == originales


def test_aislamiento_existente_no_oculta_la_particion_ausente(plugin):
    sesion = caso(plugin, "con")
    sesion.document.doc.layers.add(AISLAMIENTOS, color=4)
    regenerar(sesion, plugin)
    comprobar_capas(sesion.document.doc)
    assert PARTICIONES in sesion.document.doc.layers
    sesion.history.undo()
    assert PARTICIONES not in sesion.document.doc.layers
    assert sesion.document.doc.layers.get(AISLAMIENTOS).dxf.color == 4


def test_sin_recubrimiento_no_crea_capas_vacias(plugin, monkeypatch):
    monkeypatch.setenv("ARQ_PERFIL", "planos")
    sesion = caso(plugin, recubrimiento=0)
    regenerar(sesion, plugin)
    comprobar_capas(sesion.document.doc)
    assert not detalles(sesion)
    assert PARTICIONES not in sesion.document.doc.layers
    assert AISLAMIENTOS not in sesion.document.doc.layers


@pytest.mark.parametrize("aislamiento", ["sin", "con"])
def test_guardar_reabrir_y_regenerar_sin_duplicar(plugin, tmp_path, aislamiento):
    sesion = caso(plugin, aislamiento)
    regenerar(sesion, plugin)
    comprobar_capas(sesion.document.doc)
    numero = len(detalles(sesion))
    antes = {e.dxf.layer: sesion.document.doc.layers.get(e.dxf.layer).dxf.handle
             for e in detalles(sesion)}
    ruta = tmp_path / "recubrimiento.dxf"
    sesion.document.save_as(ruta)
    sesion.document = Document.load(ruta)
    sesion.history.document = sesion.document
    comprobar_capas(sesion.document.doc)
    regenerar(sesion, plugin)
    comprobar_capas(sesion.document.doc)
    assert len(detalles(sesion)) == numero
    assert {nombre: sesion.document.doc.layers.get(nombre).dxf.handle
            for nombre in antes} == antes


def test_fallo_posterior_restaura_todo_y_permite_reintentar(plugin, monkeypatch):
    sesion = caso(plugin, "con")
    huella = modulo(plugin, "conversion_plan").fingerprint
    antes = huella(sesion.document.doc)
    profundidad = sesion.history.depth
    cambio = modulo(plugin, "wall_network").RegenerateContoursCommand()

    def fallar(*_):
        raise ValueError("Fallo inducido tras dibujar los recubrimientos")

    with monkeypatch.context() as contexto:
        contexto.setattr(cambio, "_new_symbols", fallar)
        with pytest.raises(ValueError, match="Fallo inducido"):
            sesion.history.execute(cambio)
    assert huella(sesion.document.doc) == antes
    assert sesion.history.depth == profundidad
    comprobar_capas(sesion.document.doc)
    regenerar(sesion, plugin)
    comprobar_capas(sesion.document.doc)
