# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 005: el `level_offset` del mobiliario se recalcula y solo se marca
como cambio cuando de verdad difiere (antes se recalculaba pero no se marcaba y
se perdía). Se prueba el ayudante puro `_mueble_level_offset`."""
from arquitectura_ingecad import sync


class _Doc:
    """Dibujo mínimo cuyo catálogo de niveles devuelve lo que se le pasa."""
    def __init__(self, niveles):
        self._niveles = niveles


def _parche_niveles(monkeypatch, niveles):
    monkeypatch.setattr(sync, 'load', lambda drawing: {'levels': niveles}, raising=False)
    import arquitectura_ingecad.levels as L
    monkeypatch.setattr(L, 'load', lambda drawing: {'levels': niveles})


def test_offset_obsoleto_se_detecta(monkeypatch):
    _parche_niveles(monkeypatch, [{'id': 'L1', 'name': 'P1', 'elevation': 3.0}])
    new = {'kind': 'furniture', 'level_id': 'L1', 'base': 0.0, 'level_offset': 99.0}
    objetivo, cambia = sync._mueble_level_offset(new, _Doc(None), 1e-9)
    assert cambia is True
    assert abs(objetivo - (-3.0)) < 1e-9


def test_offset_ya_correcto_no_cambia(monkeypatch):
    _parche_niveles(monkeypatch, [{'id': 'L1', 'name': 'P1', 'elevation': 3.0}])
    new = {'kind': 'furniture', 'level_id': 'L1', 'base': 0.0, 'level_offset': -3.0}
    objetivo, cambia = sync._mueble_level_offset(new, _Doc(None), 1e-9)
    assert cambia is False
    assert abs(objetivo - (-3.0)) < 1e-9


def test_sin_nivel_o_nivel_ausente_no_aplica(monkeypatch):
    _parche_niveles(monkeypatch, [{'id': 'L1', 'name': 'P1', 'elevation': 3.0}])
    assert sync._mueble_level_offset({'kind': 'furniture'}, _Doc(None), 1e-9) == (None, False)
    ausente = {'kind': 'furniture', 'level_id': 'XX', 'base': 0.0, 'level_offset': 0.0}
    assert sync._mueble_level_offset(ausente, _Doc(None), 1e-9) == (None, False)
