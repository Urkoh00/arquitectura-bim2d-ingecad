# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el punto del cuadro no deja cambios parciales y distingue un fallo de restauración.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_r30_cubiertas_cad import crear_caso

plugin = integracion.plugin


def preparar(plugin, orden):
    sesion, entidad = crear_caso(plugin)
    herramienta = sesion.tool(orden)
    herramienta.entidad = entidad
    herramienta.modelo = modulo(plugin, "cubiertas_cad").leer(entidad)
    _, valores = modulo(plugin, "cubiertas_pluviales_tools").campos(herramienta.modelo)
    herramienta._aceptar({**valores, "action": "cuadro"})
    assert herramienta.pendiente_cuadro
    modulo(plugin, "incidencias_ejecucion").limpiar()
    return sesion, entidad, herramienta


@pytest.mark.parametrize("orden", ["PLUVIALCUBIERTA", "-PLUVIALCUBIERTA"])
@pytest.mark.parametrize("punto", [None, (1,), (float("nan"), 2), (float("inf"), 2)])
def test_punto_invalido_no_contamina_la_propuesta(plugin, orden, punto):
    sesion, _, herramienta = preparar(plugin, orden)
    propuesta = deepcopy(herramienta.nuevo)
    huella = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth
    herramienta.on_point(punto)
    assert herramienta.nuevo == propuesta
    assert herramienta.pendiente_cuadro
    assert "<fin>" not in sesion.out
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == huella
    assert sesion.history.depth == profundidad


@pytest.mark.parametrize("orden", ["PLUVIALCUBIERTA", "-PLUVIALCUBIERTA"])
@pytest.mark.parametrize("tipo_error", [ValueError, KeyError, TypeError, OSError, RuntimeError])
def test_excepcion_de_aplicacion_diagnosticada_segun_su_causa(
    plugin, monkeypatch, orden, tipo_error
):
    sesion, entidad, herramienta = preparar(plugin, orden)
    propuesta = deepcopy(herramienta.nuevo)
    huella = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)

    def rechazar():
        raise tipo_error("Fallo inducido de aplicación")

    monkeypatch.setattr(herramienta, "_aplicar", rechazar)
    herramienta.on_point((10, 12))
    assert herramienta.nuevo == propuesta
    assert herramienta.pendiente_cuadro == (tipo_error is ValueError)
    assert ("<fin>" in sesion.out) == (tipo_error is not ValueError)
    registro = modulo(plugin, "incidencias_ejecucion").consultar(sesion.document.doc)[-1]
    assert registro["tipo"] == tipo_error.__name__
    assert registro["handle"] == entidad.dxf.handle
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == huella
    if tipo_error is RuntimeError:
        assert any("revise" in texto.lower() for texto in sesion.out)


@pytest.mark.parametrize("orden", ["PLUVIALCUBIERTA", "-PLUVIALCUBIERTA"])
def test_fallo_real_de_regeneracion_revierte_y_admite_otro_punto(plugin, monkeypatch, orden):
    sesion, entidad, herramienta = preparar(plugin, orden)
    modelo = deepcopy(sesion.meta(entidad))
    propuesta = deepcopy(herramienta.nuevo)
    huella = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth

    def rechazar(*_):
        raise ValueError("Fallo inducido después de editar la cubierta")

    with monkeypatch.context() as contexto:
        contexto.setattr(modulo(plugin, "wall_network").RegenerateContoursCommand,
                         "_new_symbols", rechazar)
        herramienta.on_point((10, 12))
    assert sesion.meta(entidad) == modelo
    assert herramienta.nuevo == propuesta
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == huella
    assert sesion.history.depth == profundidad
    herramienta.on_point((11, 13))
    assert not herramienta.pendiente_cuadro
    assert sesion.history.depth == profundidad + 1
    despues = deepcopy(sesion.meta(entidad))
    assert despues["id"] == modelo["id"]
    assert despues["drainage"]["table_insert"] is not None
    sesion.history.undo()
    assert sesion.meta(entidad) == modelo
    sesion.history.redo()
    assert sesion.meta(entidad) == despues


def test_fallo_de_restauracion_interrumpe_con_aviso_explicito(plugin, monkeypatch):
    sesion, _, herramienta = preparar(plugin, "-PLUVIALCUBIERTA")

    def rechazar(*_):
        raise ValueError("Fallo inicial inducido")

    def no_restaurar(*_):
        raise RuntimeError("Respaldo no restaurado: fallo inducido")

    monkeypatch.setattr(modulo(plugin, "wall_network").RegenerateContoursCommand,
                        "_new_symbols", rechazar)
    monkeypatch.setattr(modulo(plugin, "respaldo_creacion").RespaldoCreacion,
                        "restaurar", no_restaurar)
    herramienta.on_point((10, 12))
    assert not herramienta.pendiente_cuadro
    assert sesion.out[-1] == "<fin>"
    assert any("Fallo al restaurar" in texto for texto in sesion.out)
    assert any("revise" in texto.lower() for texto in sesion.out)
