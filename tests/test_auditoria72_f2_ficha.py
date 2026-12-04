# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la ficha valida y pinta las mismas piezas y carga todos los datos del catálogo.
import sys

import pytest
from PySide6.QtWidgets import QDialogButtonBox

from tests import test_ingecad_integration as integracion
from tests import test_r29b_fichas_perfil as fichas
from tests.escenarios_r27 import modulo
from tests.test_auditoria72_f2_tapajuntas import caso
from tests.test_wall_tools import Session

plugin = integracion.plugin
qapp = fichas.qapp


@pytest.mark.parametrize("tipo", ["door", "window"])
def test_ficha_pinta_tapajuntas_y_recupera_error(plugin, qapp, monkeypatch, tipo):
    errores = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: errores.append(args))
    _aberturas, _muro, registro = caso(plugin, tipo=tipo)
    dialogo, leer = modulo(plugin, "bim_dialogs").carpentry_form(
        Session(plugin).tool("MURO").ctx, {**registro, "_wall_thickness": 0.30}
    )
    try:
        c = dialogo._arq
        dialogo.show()
        qapp.processEvents()
        assert not errores
        assert not c["preview"].error
        assert "tapajuntas" in c["status"].text().lower()
        c["face"].setCurrentIndex(c["face"].findData("distancia"))
        c["setback"].setValue(0.03)
        qapp.processEvents()
        assert not errores
        boton = dialogo.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok)
        assert not boton.isEnabled()
        assert "enrasado" in c["status"].text().lower()
        if "he_hueco" in c:
            assert "PENDIENTE" in c["he_hueco"]["resultado"].text()
        c["setback"].setValue(0)
        qapp.processEvents()
        assert boton.isEnabled()
        assert not c["preview"].error
        assert not c["problems"](leer())
    finally:
        dialogo.hide()


def test_papel_desconocido_se_diagnostica_sin_desaparecer(plugin, qapp, monkeypatch):
    aberturas, _muro, registro = caso(plugin)
    original = aberturas.carpentry_parts

    def piezas(*args, **kwargs):
        resultado = original(*args, **kwargs)
        return [*resultado, {**resultado[0], "role": "papel_inventado"}]

    monkeypatch.setattr(aberturas, "carpentry_parts", piezas)
    errores = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: errores.append(args))
    vista = modulo(plugin, "bim_dialogs").carpentry_preview(lambda: registro, 0.30)
    try:
        vista.show()
        qapp.processEvents()
        assert not errores
        assert "papel_inventado" in vista.error
    finally:
        vista.hide()


@pytest.mark.parametrize("tipo", ["door", "window"])
def test_catalogo_carga_molduras_y_umbral_en_ficha_y_texto(plugin, qapp, tipo):
    sesion = Session(plugin)
    _a, _m, valores = caso(plugin, tipo=tipo, tapajuntas_umbral=0.35)
    valores.update(tapajuntas_ancho=0.08, tapajuntas_espesor=0.022)
    permitidas = modulo(plugin, "roundtrip_model").OPEN_FIELDS
    valores = {k: v for k, v in valores.items() if k in permitidas}
    parametros = modulo(plugin, "parameters_arq")
    defaults = parametros.load_defaults(sesion.document)
    defaults["opening_types"].append(
        {
            "name": "Tipo sintético con molduras",
            "type": tipo,
            "cabinet": False,
            "values": valores,
        }
    )
    parametros._store(sesion.document.doc, defaults)
    ctx = sesion.tool("MURO").ctx
    dialogo, leer = modulo(plugin, "bim_dialogs").carpentry_form(
        ctx,
        {
            **valores,
            "type": tipo,
            "tapajuntas_ancho": 0,
            "tapajuntas_espesor": 0.018,
            "tapajuntas_umbral": 0.20,
        },
    )
    try:
        selector = dialogo._arq["catalog_choice"]
        selector.setCurrentIndex(selector.count() - 1)
        obtenido = leer()
        campos = modulo(plugin, "linea_fichas")
        entrada = {**valores, "type": tipo}
        lista, cambiar = campos.campos_carpinteria(ctx, entrada)
        assert "tapajuntas_umbral" in {c.clave for c in lista}
        texto = {}
        cambiar("_tipo_catalogo", "Tipo sintético con molduras", texto)
        for clave in ("tapajuntas_ancho", "tapajuntas_espesor", "tapajuntas_umbral"):
            assert obtenido[clave] == pytest.approx(valores[clave])
            assert texto[clave] == pytest.approx(valores[clave])
    finally:
        dialogo.hide()


def test_catalogo_sin_molduras_restablece_sus_defectos(plugin, qapp):
    sesion = Session(plugin)
    ctx = sesion.tool("MURO").ctx
    _a, _m, registro = caso(plugin, tipo="door", tapajuntas_umbral=0.35)
    parametros = modulo(plugin, "parameters_arq")
    valores = parametros.load_defaults(sesion.document)
    valores["opening_types"].append(
        {
            "name": "Tipo sin molduras",
            "type": "door",
            "cabinet": False,
            "values": {"leaf": 0.825, "frame_width": 0.03, "height": 2.1},
        }
    )
    parametros._store(sesion.document.doc, valores)
    dialogo, leer = modulo(plugin, "bim_dialogs").carpentry_form(ctx, registro)
    try:
        selector = dialogo._arq["catalog_choice"]
        selector.setCurrentIndex(selector.count() - 1)
        datos = leer()
        assert datos["tapajuntas_ancho"] == 0
        assert datos["tapajuntas_umbral"] == pytest.approx(0.20)
        entrada = dict(registro)
        _campos, cambiar = modulo(plugin, "linea_fichas").campos_carpinteria(
            ctx, entrada
        )
        cambiar("_tipo_catalogo", "Tipo sin molduras", entrada)
        assert entrada["tapajuntas_ancho"] == 0
        assert entrada["tapajuntas_umbral"] == pytest.approx(0.20)
    finally:
        dialogo.hide()


@pytest.mark.parametrize("cara", ["interior", "exterior"])
def test_texto_ofrece_el_mismo_modo_automatico_que_qt(plugin, qapp, cara):
    sesion = Session(plugin)
    _a, _m, datos = caso(plugin, tipo="door", tapajuntas_caras=cara)
    campos = modulo(plugin, "linea_fichas")
    lista, _cambiar = campos.campos_carpinteria(sesion.tool("MURO").ctx, datos)
    selector = next(c for c in lista if c.clave == "tapajuntas_caras")
    assert datos["tapajuntas_caras"] == "ambas"
    assert datos["tapajuntas_caras"] in {v for _n, v in selector.opciones_de(datos)}
