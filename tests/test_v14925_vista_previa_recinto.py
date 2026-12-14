# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: desmarcar caras no vuelve colineal el contorno completo de la vista previa.
import sys

import pytest
from PySide6.QtCore import Qt

from tests import test_fichas_tipos_usos as fichas
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_v14922_recintos import escenario

plugin = integracion.plugin
qapp = fichas.qapp


@pytest.mark.parametrize('elegido', [None, 0, 1, 2, 3])
def test_una_cara_o_ninguna_no_producen_division_por_cero(plugin, qapp, monkeypatch, elegido):
    sesion, contexto, recinto = escenario(plugin)
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    errores = []
    monkeypatch.setattr(sys, 'excepthook', lambda *args: errores.append(args))
    cuadro, leer = modulo(plugin, 'vistas_recinto_ficha').formulario(contexto, recinto)
    lista = cuadro._arq['tramos']
    for i in range(lista.count()):
        lista.item(i).setCheckState(Qt.Checked if i == elegido else Qt.Unchecked)
    cuadro.resize(100, 100)
    cuadro.show()
    qapp.processEvents()
    imagen = cuadro.grab()
    assert not imagen.isNull()
    assert leer()['indices'] == ([] if elegido is None else [elegido])
    assert errores == []
    cuadro.reject()
    qapp.processEvents()
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes
