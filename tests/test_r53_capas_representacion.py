# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Deshacer retira las capas propias nuevas y conserva las que ya pertenecían al dibujo.
import pytest

from tests import test_r30_cubiertas_cad as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin


@pytest.mark.parametrize('capa_preexistente', [False, True])
def test_activar_representacion_restaura_exactamente_las_capas_al_deshacer(
    plugin, capa_preexistente
):
    sesion, fuente = casos.crear_caso(plugin, 1)
    capas = sesion.document.doc.layers
    if capa_preexistente:
        capa = capas.add('ARQ-CUB-NIVEL', color=5)
        capa.description = 'Capa del usuario; conservar'
    anteriores = {c.dxf.name: (c.dxf.handle, c.dxf.color, c.description) for c in capas}
    cad = modulo(plugin, 'cubiertas_cad')
    representacion = modulo(plugin, 'cubiertas_representacion_cad')
    modelo = cad.leer(fuente)
    original = cad.leer(fuente)
    modelo['representation'] = {**representacion.opciones_por_defecto(), 'enabled': True}
    modulo(plugin, 'transactions').apply_architectural_change(
        sesion.tool('MURO').ctx, cad.editar(fuente, modelo), kind='roof'
    )
    assert any((sesion.meta(e) or {}).get('kind') == representacion.CURVA
               for e in sesion.document.doc.modelspace())
    sesion.history.undo()
    assert {c.dxf.name: (c.dxf.handle, c.dxf.color, c.description) for c in capas} == anteriores
    assert cad.leer(fuente) == original
    sesion.history.redo()
    assert cad.leer(fuente)['representation']['enabled']
    assert any((sesion.meta(e) or {}).get('kind') == representacion.CURVA
               for e in sesion.document.doc.modelspace())
    if capa_preexistente:
        capa = capas.get('ARQ-CUB-NIVEL')
        assert (capa.dxf.handle, capa.dxf.color, capa.description) == anteriores[capa.dxf.name]
