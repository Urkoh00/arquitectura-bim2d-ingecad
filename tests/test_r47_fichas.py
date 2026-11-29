# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha y variante de texto usan las mismas prestaciones sin alterar Planos 2D.
from copy import deepcopy

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session


@pytest.fixture
def qt():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_ficha_termica_y_texto_comparten_datos_y_resultado(plugin, qt, monkeypatch):
    monkeypatch.setenv("ARQ_PERFIL", "termico")
    sesion = Session(plugin)
    ctx = sesion.tool("CARPINTERIA").ctx
    parametros = modulo(plugin, "parameters_arq")
    parametros.guardar_zona(ctx, "C")
    parametros.guardar_verano(ctx, 4, 0.4)
    registro = dict(type="window", width=1.2, height=1.2, sill=1,
                    he_envolvente="si", he_uh=1.6, he_clase_aire=3,
                    he_g_vidrio=0.3, he_obstaculo="sin_obstaculos")
    ficha, leer = modulo(plugin, "bim_dialogs").carpentry_form(ctx, registro)
    controles = ficha._arq["he_hueco"]
    assert "Uh (W/m²K): CUMPLE" in controles["resultado"].text()
    assert "CUMPLE OBJETIVO" in controles["resultado"].text()
    controles["he_uh"].setText("2,2")
    assert leer()["he_uh"] == 2.2
    assert "INCUMPLE" in controles["resultado"].text()
    datos = deepcopy(registro)
    campos, _cambiar = modulo(plugin, "linea_fichas").campos_carpinteria(ctx, datos)
    campo = next(c for c in campos if c.clave == "he_uh")
    assert campo.leer("2,2", datos) == leer()["he_uh"]
    assert campo.leer("sin_fijar", datos) is None
    ficha.close()


def test_planos_no_ofrece_he_y_conserva_los_datos(plugin, qt, monkeypatch):
    monkeypatch.setenv("ARQ_PERFIL", "planos")
    sesion = Session(plugin)
    ctx = sesion.tool("CARPINTERIA").ctx
    registro = dict(type="window", width=1.2, height=1.2, sill=1, he_uh=1.5, he_g_vidrio=0.0)
    ficha, leer = modulo(plugin, "bim_dialogs").carpentry_form(ctx, registro)
    assert "he_hueco" not in ficha._arq
    assert leer()["he_uh"] == 1.5 and leer()["he_g_vidrio"] == 0.0
    datos = deepcopy(registro)
    campos, _cambiar = modulo(plugin, "linea_fichas").campos_carpinteria(ctx, datos)
    assert not any(c.visible(datos) for c in campos if c.clave.startswith("he_"))
    assert modulo(plugin, "perfiles").PUBLICADOS == ("planos",)
    ficha.close()


def test_tipo_del_dibujo_aplica_prestaciones_en_ficha_y_texto(plugin, qt, monkeypatch):
    monkeypatch.setenv("ARQ_PERFIL", "termico")
    sesion = Session(plugin)
    ctx = sesion.tool("CARPINTERIA").ctx
    pa = modulo(plugin, "parameters_arq")
    valores = pa.load_defaults(sesion.document)
    valores["opening_types"] = [dict(name="Tipo sintético", type="window", values={
        "width": 1.2, "height": 1.2, "sill": 1, "he_uh": 1.3, "he_clase_aire": 4,
        "he_g_vidrio": 0.2, "he_envolvente": "si", "he_obstaculo": "sin_obstaculos"})]
    sesion.history.execute(pa.SetArchitecturalDefaults(valores))
    registro = dict(type="window", width=1, height=1, sill=1)
    ficha, leer = modulo(plugin, "bim_dialogs").carpentry_form(ctx, registro)
    ficha._arq["catalog_choice"].setCurrentIndex(1)
    assert leer()["he_uh"] == 1.3 and leer()["he_clase_aire"] == 4
    datos = deepcopy(registro)
    _campos, cambiar = modulo(plugin, "linea_fichas").campos_carpinteria(ctx, datos)
    cambiar("_tipo_catalogo", "Tipo sintético", datos)
    assert datos["he_uh"] == leer()["he_uh"]
    ficha.close()
