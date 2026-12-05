# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: agrupar las lecturas repetidas no cambia entidades, superficies interiores ni Deshacer.
from copy import deepcopy

import pytest

from scripts.medir_rendimiento import construir
from tests.aceptacion_planos2d import estado, modulo


@pytest.mark.parametrize("k", [1, 2, 3])
def test_regeneracion_agrupa_lecturas_sin_cache_entre_ordenes(monkeypatch, k):
    sesion = construir(k)
    clase = modulo("wall_network").RegenerateContoursCommand
    original = clase._current
    llamadas = []

    def contar(self, espacio, kind="junction_edge"):
        llamadas.append(kind)
        return original(self, espacio, kind)

    monkeypatch.setattr(clase, "_current", contar)
    antes = estado(sesion)
    recintos = {
        sesion.datos(e)["id"]: deepcopy(sesion.datos(e))
        for e in sesion.entidades("space")
    }
    sesion.history.execute(clase())
    assert len(llamadas) <= 8
    for _ in range(3):
        sesion.history.undo()
        assert estado(sesion) == antes
        sesion.history.redo()
        assert {
            sesion.datos(e)["id"]: sesion.datos(e) for e in sesion.entidades("space")
        } == recintos
    assert all(r["area"] == pytest.approx(4.7 * 4.7) for r in recintos.values())
