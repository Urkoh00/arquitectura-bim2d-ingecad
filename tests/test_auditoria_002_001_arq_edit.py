# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 002 y 001 del panel de Arquitectura en IngeTrazo (`_arq_edit.py`).

002: aplicar/guardar un tipo de muro conserva `wall_category` y propaga
`orden_capas` (no reclasifica a 'fachada' ni pierde el orden de capas).
001: exportar cambios valida antes (modelo editable), con error claro, en vez de
un `KeyError` técnico tras pedir la ruta.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

_RAIZ = Path(__file__).resolve().parents[1]


def _modulo():
    ruta = _RAIZ / "arquitectura_ingetrazo" / "_arq_edit.py"
    spec = importlib.util.spec_from_file_location("_arq_edit_test", ruta)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["_arq_edit_test"] = mod
    spec.loader.exec_module(mod)
    return mod


AE = _modulo()


# --- 002 -------------------------------------------------------------------
def test_aplicar_tipo_propaga_orden_capas_y_conserva_categoria():
    r = {"kind": "wall", "wall_category": "particion", "orden_capas": "cara-dibujada",
         "thickness": 0.07, "material": "LHD"}
    t = {"name": "PYL 1", "layers": [[0.07, "PYL"]], "orden_capas": "cara-dibujada"}  # sin wall_category
    vals = {}
    AE.aplicar_tipo(vals, t, r)
    assert vals["layers"] == t["layers"]
    assert vals["orden_capas"] == "cara-dibujada"      # se propaga
    assert vals["wall_category"] == "particion"        # NO se reclasifica a 'fachada'


def test_entrada_muro_incluye_categoria_y_orden_capas():
    r = {"kind": "wall", "wall_category": "medianera", "orden_capas": "exterior-interior",
         "thickness": 0.3, "material": "Ladrillo", "layers": [[0.3, "Ladrillo"]]}
    entry = AE.entrada_muro("Medianera LP", r, {})
    assert entry["wall_category"] == "medianera"
    assert entry["orden_capas"] == "exterior-interior"
    assert entry["layers"] == [[0.3, "Ladrillo"]]


# --- 001 -------------------------------------------------------------------
class _App:
    def __init__(self, data):
        self._data = data

    def document_data(self, default=None):
        return self._data if self._data is not None else default


def test_estado_editable_sin_modelos_error_claro():
    with pytest.raises(ValueError, match="(?i)modelo"):
        AE.estado_editable(_App({}), None)


def test_estado_editable_varios_modelos_sin_seleccion_valida_error_claro():
    app = _App({"models": {"A": {"editing": {"origin": {}, "current": {}}},
                           "B": {"editing": {"origin": {}, "current": {}}}}})
    with pytest.raises(ValueError, match="(?i)seleccione"):
        AE.estado_editable(app, "NOEXISTE")


def test_estado_editable_un_unico_modelo_se_resuelve_solo():
    editing = {"origin": {"x": 1}, "current": {"x": 2}}
    app = _App({"models": {"A": {"editing": editing}}})
    assert AE.estado_editable(app, None) is editing


def test_estado_editable_sin_edicion_error_claro():
    app = _App({"models": {"A": {}}})
    with pytest.raises(ValueError):
        AE.estado_editable(app, "A")
