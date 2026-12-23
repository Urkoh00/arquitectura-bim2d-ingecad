# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los fallos de lectura y retirada quedan diagnosticados, y los de programación se propagan.
from types import SimpleNamespace

import pytest

from arquitectura_ingecad import frame, sync
from arquitectura_ingecad import incidencias_ejecucion as I


def test_geometria_ilegible_del_marco_se_registra():
    class Entidad:
        def dxftype(self):
            return 'LWPOLYLINE'

        def get_points(self, formato):
            raise ValueError('vértices ilegibles')

    I.limpiar()
    assert frame._vertices(Entidad()) is None
    assert I.consultar()[-1]['operacion'] == 'frame.vertices'
    assert I.consultar()[-1]['mensaje'] == 'vértices ilegibles'


def test_grupo_que_no_se_puede_retirar_se_registra(monkeypatch):
    class Grupo:
        def clear(self):
            raise ValueError('reactor inválido')

    monkeypatch.setattr(sync, 'arq_groups', lambda dibujo: [('ARQ', Grupo())])
    I.limpiar()
    sync.delete_groups(SimpleNamespace())
    assert I.consultar()[-1]['operacion'] == 'sync.delete_groups'


def test_error_de_programacion_no_se_convierte_en_geometria_ausente():
    class Entidad:
        def dxftype(self):
            raise AssertionError('fallo del programa')

    with pytest.raises(AssertionError, match='fallo del programa'):
        frame._vertices(Entidad())
