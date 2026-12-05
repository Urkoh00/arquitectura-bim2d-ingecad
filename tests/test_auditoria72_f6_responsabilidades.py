# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la lectura de fichas no altera la entrada rechazada y la huella conserva sus bytes canónicos.
from copy import deepcopy
from types import SimpleNamespace

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo

SPEC = cargar_perfil()


@pytest.mark.parametrize(
    "clave,valor", [("height", 0), ("thickness", -1), ("base", float("nan"))]
)
def test_lectura_de_ficha_rechazada_no_modifica_los_parametros(clave, valor):
    datos = deepcopy(modulo("parameters_arq").DEFAULTS)
    antes = deepcopy(datos)
    editores = {("wall", clave): SimpleNamespace(value=lambda: valor)}
    with pytest.raises(ValueError):
        modulo("bim_dialogs").read_defaults_dialog(datos, editores)
    assert datos == antes


def test_lectura_valida_conserva_datos_ajenos_y_no_escribe_su_entrada():
    datos = deepcopy(modulo("parameters_arq").DEFAULTS)
    datos["general"]["tercero"] = {"lista": [1, "intacto"]}
    antes = deepcopy(datos)
    editores = {
        ("wall", "height"): SimpleNamespace(value=lambda: 3.4),
        ("wall", "material"): SimpleNamespace(text=lambda: " Acabado propio "),
        ("general", "usar_usos"): SimpleNamespace(isChecked=lambda: True),
    }
    leidos = modulo("bim_dialogs").read_defaults_dialog(datos, editores)
    assert datos == antes
    assert leidos["wall"]["height"] == 3.4
    assert leidos["wall"]["material"] == "Acabado propio"
    assert leidos["general"]["usar_usos"] is True
    assert leidos["general"]["tercero"] == antes["general"]["tercero"]
