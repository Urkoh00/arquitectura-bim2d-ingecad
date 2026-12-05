# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las ventanas nuevas leen el dibujo y conservan las medidas explícitas de sus modelos.
from copy import deepcopy
from types import SimpleNamespace

import pytest

from core.commands import History
from core.document import Document
from tests import test_ingecad_integration as integracion
from tests import test_r29b_fichas_perfil as fichas
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin
qapp = fichas.qapp


def configurar(sesion, plugin, antepecho):
    parametros = modulo(plugin, "parameters_arq")
    valores = parametros.load_defaults(sesion.document)
    valores["window"].update(width=1.43, height=1.11, sill=antepecho)
    sesion.history.execute(parametros.SetArchitecturalDefaults(valores))
    return deepcopy(valores["window"])


def medidas(valores):
    return {clave: valores[clave] for clave in ("width", "height", "sill")}


def test_dibujo_nuevo_usa_el_mismo_antepecho_que_la_definicion_geometrica(plugin):
    sesion = Session(plugin)
    parametros = modulo(plugin, "parameters_arq")
    esperado = modulo(plugin, "openings").DEFAULTS["window"]["sill"]
    assert parametros.load_defaults(sesion.document)["window"]["sill"] == esperado


def test_ficha_sin_dibujo_usa_la_definicion_inicial(plugin, qapp, monkeypatch):
    import sys

    errores = []
    monkeypatch.setattr(sys, "excepthook", lambda *datos: errores.append(datos))
    dialogo, leer = modulo(plugin, "bim_dialogs").carpentry_form(
        SimpleNamespace(services=None),
        {"type": "door", "width": 0.885, "height": 2.1, "sill": 0.0})
    try:
        control = dialogo._arq["typ"]
        control.setCurrentIndex(control.findData("window"))
        qapp.processEvents()
        assert not errores
        assert medidas(leer()) == pytest.approx(
            medidas(modulo(plugin, "openings").DEFAULTS["window"]))
        assert leer()["operation"] in modulo(plugin, "openings").OPERATIONS["window"]
    finally:
        dialogo.close()


@pytest.mark.parametrize("orden", ["VENTANAARQ", "-VENTANAARQ"])
@pytest.mark.parametrize("antepecho", [0.61, 1.37])
def test_orden_arranca_con_los_parametros_guardados(plugin, orden, antepecho):
    sesion = Session(plugin)
    esperado = configurar(sesion, plugin, antepecho)
    assert medidas(sesion.tool(orden).v) == esperado


@pytest.mark.parametrize("antepecho", [0.61, 1.37])
def test_cambio_de_tipo_por_opcion_lee_el_dibujo(plugin, antepecho):
    sesion = Session(plugin)
    esperado = configurar(sesion, plugin, antepecho)
    herramienta = sesion.tool("CARPINTERIA")
    herramienta.on_option("Ventana")
    assert medidas(herramienta.v) == esperado


@pytest.mark.parametrize("editar", [False, True])
@pytest.mark.parametrize("antepecho", [0.61, 1.37])
def test_cambio_de_tipo_en_ficha_y_texto_es_coherente(
    plugin, qapp, editar, antepecho
):
    sesion = Session(plugin)
    esperado = configurar(sesion, plugin, antepecho)
    contexto = sesion.tool("MURO").ctx
    origen = {"type": "door", "width": 0.885, "height": 2.1, "sill": 0.0}
    dialogo, leer = modulo(plugin, "bim_dialogs").carpentry_form(
        contexto, origen, editing=editar)
    try:
        control = dialogo._arq["typ"]
        control.setCurrentIndex(control.findData("window"))
        qapp.processEvents()
        texto = deepcopy(origen)
        _, cambiar = modulo(plugin, "linea_fichas").campos_carpinteria(
            contexto, texto, editar=editar)
        cambiar("type", "window", texto)
        texto["type"] = "window"
        objetivo = medidas(origen) if editar else esperado
        assert medidas(leer()) == pytest.approx(objetivo)
        assert medidas(texto) == pytest.approx(objetivo)
    finally:
        dialogo.close()


def test_catalogo_explicito_prevalece_en_ficha_y_texto(plugin, qapp):
    sesion = Session(plugin)
    configurar(sesion, plugin, 1.37)
    parametros = modulo(plugin, "parameters_arq")
    valores = parametros.load_defaults(sesion.document)
    tipo = {"name": "Ventana de ensayo", "type": "window", "values": {
        "width": 1.1, "height": 0.8, "sill": 0.52, "leaves": 1, "operation": "FIXED"}}
    valores["opening_types"].append(tipo)
    sesion.history.execute(parametros.SetArchitecturalDefaults(valores))
    contexto = sesion.tool("MURO").ctx
    origen = {"type": "door", "width": 0.885, "height": 2.1, "sill": 0.0}
    dialogo, leer = modulo(plugin, "bim_dialogs").carpentry_form(contexto, origen)
    try:
        selector = dialogo._arq["catalog_choice"]
        selector.setCurrentIndex(selector.findText(tipo["name"]))
        qapp.processEvents()
        texto = deepcopy(origen)
        _, cambiar = modulo(plugin, "linea_fichas").campos_carpinteria(contexto, texto)
        cambiar("_tipo_catalogo", tipo["name"], texto)
        assert medidas(leer()) == pytest.approx(medidas(tipo["values"]))
        assert medidas(texto) == medidas(tipo["values"])
    finally:
        dialogo.close()


def test_deshacer_rehacer_parametros_y_reabrir_lee_el_valor_actual(plugin, tmp_path):
    sesion = Session(plugin)
    configurar(sesion, plugin, 0.61)
    configurar(sesion, plugin, 1.37)
    assert sesion.tool("VENTANAARQ").v["sill"] == 1.37
    sesion.history.undo()
    assert sesion.tool("VENTANAARQ").v["sill"] == 0.61
    sesion.history.redo()
    ruta = tmp_path / "parametros.dxf"
    sesion.document.save_as(ruta)
    nueva = Session(plugin)
    nueva.document = Document.load(ruta)
    nueva.history = History(nueva.document)
    nueva.services.window.document = nueva.document
    assert nueva.tool("-VENTANAARQ").v["sill"] == 1.37


def test_editar_una_ventana_no_aplica_los_defectos_del_proyecto(plugin, qapp):
    sesion = Session(plugin)
    configurar(sesion, plugin, 1.37)
    contexto = sesion.tool("MURO").ctx
    original = {"type": "window", "width": 1.1, "height": 0.8, "sill": 0.52}
    dialogo, leer = modulo(plugin, "bim_dialogs").carpentry_form(
        contexto, original, editing=True)
    try:
        assert medidas(leer()) == pytest.approx(medidas(original))
        assert original == {"type": "window", "width": 1.1, "height": 0.8, "sill": 0.52}
    finally:
        dialogo.close()
