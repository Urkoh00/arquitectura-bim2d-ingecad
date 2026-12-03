# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: borrar una rejilla bloqueada termina sin preguntas vacías ni cambios.
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_m4_borrar_rejilla import _construir

plugin = integracion.plugin


def test_rejilla_unica_bloqueada_cierra_y_conserva_modelo_e_historial(plugin):
    sesion, rejillas, _transacciones, _contexto = _construir(plugin)
    sesion.document.doc.layers.get(rejillas.LAYER).lock()
    huella = modulo(plugin, 'conversion_plan').fingerprint
    antes = huella(sesion.document.doc)
    profundidad = sesion.history.depth
    sesion.out.clear()
    sesion.tool('BORRARREJILLA')
    assert sesion.out[-1] == '<fin>'
    assert '' not in sesion.out
    assert any('bloquead' in texto.casefold() for texto in sesion.out)
    assert sesion.history.depth == profundidad
    assert huella(sesion.document.doc) == antes
    assert len(rejillas.grid_ids(sesion.document.doc)) == 1
