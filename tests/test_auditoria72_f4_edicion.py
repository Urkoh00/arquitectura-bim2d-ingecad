# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: EDITARARQ informa los datos rechazados y conserva modelo, identidad y transacción.
from copy import deepcopy

import pytest

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo

SPEC = cargar_perfil()


def caso(monkeypatch, respuesta):
    sesion = Sesion(SPEC)
    pared = sesion.muro((0, 0), (5, 0), height=3)
    sesion.servicios.designada = pared
    ficha = modulo("bim_dialogs")
    monkeypatch.setattr(ficha, "available", lambda *_: True)
    monkeypatch.setattr(ficha, "wall_properties", lambda *_: respuesta)
    return sesion, pared


@pytest.mark.parametrize(
    "valores", [{"height": 0}, {"thickness": 0}, {"base": float("nan")}]
)
def test_construir_edicion_invalida_se_informa_sin_propagar(monkeypatch, valores):
    sesion, pared = caso(monkeypatch, valores)
    anterior = modulo("conversion_plan").fingerprint(sesion.document.doc)
    datos = deepcopy(sesion.datos(pared))
    profundidad = sesion.history.depth
    sesion.herramienta("EDITARARQ").on_point((1, 0))
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == anterior
    assert sesion.datos(pared) == datos and sesion.history.depth == profundidad
    assert sum("No se pudo editar" in texto for texto in sesion.salida) == 1
    assert sesion.salida[-1] == "<fin>"


def test_cancelar_edicion_no_crea_un_paso_de_historial(monkeypatch):
    sesion, _ = caso(monkeypatch, None)
    anterior = modulo("conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth
    sesion.herramienta("EDITARARQ").on_point((1, 0))
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == anterior
    assert sesion.history.depth == profundidad
    assert sesion.salida[-1] == "<fin>"


def test_edicion_valida_conserva_identidad_y_un_deshacer(monkeypatch):
    sesion, pared = caso(monkeypatch, {"height": 3.4})
    antes = deepcopy(sesion.datos(pared))
    profundidad = sesion.history.depth
    sesion.herramienta("EDITARARQ").on_point((1, 0))
    despues = deepcopy(sesion.datos(pared))
    assert despues["height"] == 3.4 and despues["id"] == antes["id"]
    assert sesion.history.depth == profundidad + 1
    sesion.history.undo()
    assert sesion.datos(pared) == antes
    sesion.history.redo()
    assert sesion.datos(pared) == despues
