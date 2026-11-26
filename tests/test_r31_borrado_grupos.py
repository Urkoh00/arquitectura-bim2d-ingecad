# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: borrar y recuperar una copia por su cara conserva el grupo de selección completo.
import pytest

from tests import test_r31_copias_grupos as copias

plugin = copias.plugin
reactor_on = copias.reactor_on
modelo = copias.modelo
comprobar_grupos = copias.comprobar_grupos


@pytest.mark.parametrize('bulge', [0, 0.3])
def test_borrar_por_la_cara_de_la_copia_borra_su_eje_y_se_deshace(
        plugin, reactor_on, tmp_path, bulge):
    from core import actions, groups
    from core.document import Document

    sesion, original, seleccion = modelo(plugin, bulge=bulge)
    original_id = sesion.meta(original)['id']
    sesion.history.execute(actions.copy_entities(seleccion, 0, 4))
    ids = comprobar_grupos(sesion)
    copia = next(e for e in sesion.walls().values() if sesion.meta(e)['id'] != original_id)
    cara = next(e for e in sesion.document.doc.groups.get('ARQ_' + copia.dxf.handle)
                if (sesion.meta(e) or {}).get('kind') == 'junction_edge')
    seleccionados = groups.expand(sesion.document, [cara.dxf.handle])
    assert copia.dxf.handle in seleccionados
    borrar = [sesion.document.doc.entitydb.get(handle) for handle in seleccionados]
    profundidad = sesion.history.depth
    sesion.history.execute(actions.EraseCommand(borrar))
    assert comprobar_grupos(sesion) == {original_id}
    assert sesion.history.depth == profundidad + 1
    assert all(list(grupo) for nombre, grupo in sesion.document.doc.groups)
    ruta = tmp_path / 'borrado_sintetico.dxf'
    sesion.document.save_as(ruta)
    recargado = Document.load(ruta)
    assert not recargado.doc.audit().has_errors
    assert len(recargado.doc.groups) == 1
    for _ in range(3):
        sesion.history.undo()
        assert comprobar_grupos(sesion) == ids
        sesion.history.redo()
        assert comprobar_grupos(sesion) == {original_id}
        assert all(list(grupo) for nombre, grupo in sesion.document.doc.groups)
