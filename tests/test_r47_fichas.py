# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha y variante de texto usan las mismas prestaciones sin alterar Planos 2D.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = anfitrion.plugin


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
    registro = {
        "type": "window",
        "width": 1.2,
        "height": 1.2,
        "sill": 1,
        "he_envolvente": "si",
        "he_uh": 1.6,
        "he_clase_aire": 3,
        "he_g_vidrio": 0.3,
        "he_obstaculo": "sin_obstaculos",
    }
    ficha, leer = modulo(plugin, "bim_dialogs").carpentry_form(ctx, registro)
    controles = ficha._arq["he_hueco"]
    assert controles["he_fraccion_vidrio"].isHidden()
    assert controles["he_g_protegido"].isHidden()
    assert controles["he_voladizo_vuelo"].isHidden()
    assert "Uh (W/m²K): CUMPLE" in controles["resultado"].text()
    assert "CUMPLE OBJETIVO" in controles["resultado"].text()
    controles["he_uh"].setText("2,2")
    assert leer()["he_uh"] == 2.2
    assert "INCUMPLE" in controles["resultado"].text()
    controles["he_uh"].setText("dato no numérico")
    assert "PENDIENTE" in controles["resultado"].text()
    assert "CUMPLE" not in controles["resultado"].text()
    with pytest.raises(ValueError):
        leer()
    controles["he_uh"].setText("2,2")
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
    registro = {
        "type": "window",
        "width": 1.2,
        "height": 1.2,
        "sill": 1,
        "he_uh": 1.5,
        "he_g_vidrio": 0.0,
    }
    ficha, leer = modulo(plugin, "bim_dialogs").carpentry_form(ctx, registro)
    assert "he_hueco" not in ficha._arq
    assert leer()["he_uh"] == 1.5 and leer()["he_g_vidrio"] == 0.0
    datos = deepcopy(registro)
    campos, _cambiar = modulo(plugin, "linea_fichas").campos_carpinteria(ctx, datos)
    assert not any(c.visible(datos) for c in campos if c.clave.startswith("he_"))
    assert modulo(plugin, "perfiles").PUBLICADOS == modulo(plugin, "perfiles").ORDEN
    ficha.close()


def test_tipo_del_dibujo_aplica_prestaciones_en_ficha_y_texto(plugin, qt, monkeypatch):
    monkeypatch.setenv("ARQ_PERFIL", "termico")
    sesion = Session(plugin)
    ctx = sesion.tool("CARPINTERIA").ctx
    pa = modulo(plugin, "parameters_arq")
    valores = pa.load_defaults(sesion.document)
    valores["opening_types"] = [
        {
            "name": "Tipo sintético",
            "type": "window",
            "values": {
                "width": 1.2,
                "height": 1.2,
                "sill": 1,
                "he_uh": 1.3,
                "he_clase_aire": 4,
                "he_g_vidrio": 0.2,
                "he_envolvente": "si",
                "he_obstaculo": "sin_obstaculos",
            },
        }
    ]
    sesion.history.execute(pa.SetArchitecturalDefaults(valores))
    registro = {"type": "window", "width": 1, "height": 1, "sill": 1}
    ficha, leer = modulo(plugin, "bim_dialogs").carpentry_form(ctx, registro)
    ficha._arq["catalog_choice"].setCurrentIndex(1)
    assert leer()["he_uh"] == 1.3 and leer()["he_clase_aire"] == 4
    datos = deepcopy(registro)
    _campos, cambiar = modulo(plugin, "linea_fichas").campos_carpinteria(ctx, datos)
    cambiar("_tipo_catalogo", "Tipo sintético", datos)
    assert datos["he_uh"] == leer()["he_uh"]
    ficha.close()


def test_parametros_qt_y_texto_configuran_clima_y_ocultan_he_en_planos(plugin, qt, monkeypatch):
    from PySide6.QtWidgets import QDialog

    sesion = Session(plugin)
    pa = modulo(plugin, "parameters_arq")
    bd = modulo(plugin, "bim_dialogs")
    valores = pa.load_defaults(sesion.document)
    monkeypatch.setenv("ARQ_PERFIL", "termico")

    def aceptar(ficha):
        ficha._arq[("general", "zona_cte")].setCurrentIndex(
            ficha._arq[("general", "zona_cte")].findData("D")
        )
        ficha._arq[("general", "severidad_verano")].setCurrentIndex(
            ficha._arq[("general", "severidad_verano")].findData(3)
        )
        ficha._arq[("general", "g_objetivo")].setText("0,35")
        return QDialog.Accepted

    monkeypatch.setattr(QDialog, "exec", aceptar)
    nuevos = bd.architectural_defaults_dialog(sesion.tool("MURO").ctx, valores)
    assert nuevos["general"]["zona_cte"] == "D"
    assert nuevos["general"]["severidad_verano"] == 3
    assert nuevos["general"]["g_objetivo"] == 0.35
    campos, datos = modulo(plugin, "linea_configuracion").campos_parametros(nuevos)
    objetivo = next(c for c in campos if c.clave == "general.g_objetivo")
    assert objetivo.leer("0,35", datos) == nuevos["general"]["g_objetivo"]
    monkeypatch.setenv("ARQ_PERFIL", "planos")
    assert not objetivo.visible(datos)

    def aceptar_planos(ficha):
        assert ("general", "g_objetivo") not in ficha._arq
        return QDialog.Accepted

    monkeypatch.setattr(QDialog, "exec", aceptar_planos)
    conservados = bd.architectural_defaults_dialog(sesion.tool("MURO").ctx, nuevos)
    assert conservados["general"]["g_objetivo"] == 0.35
