# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas y línea guardan la misma referencia superior de muros y pilares.
import pytest

from tests import test_r29b_fichas_perfil as fichas
from tests import test_r53p02_alturas as modelos
from tests.escenarios_r27 import modulo

plugin = modelos.plugin
qapp = fichas.qapp


@pytest.mark.parametrize('clase', ['wall', 'column'])
def test_ficha_y_campos_de_linea_comparten_el_limite_y_la_altura(plugin, qapp, clase):
    sesion, entidad, forjado = modelos.caso(plugin, clase)
    registro = sesion.meta(entidad)
    ctx = sesion.tool('MURO').ctx
    formas = modulo(plugin, 'bim_dialogs')
    dialogo, leer = (formas.wall_form(ctx, registro) if clase == 'wall'
                     else formas.column_form(ctx, registro))
    try:
        assert dialogo._arq['top_reference'].currentData() == 'slab_underside'
        assert dialogo._arq['top_slab'].currentData() == sesion.meta(forjado)['id']
        valores = leer()
        assert valores['height'] == pytest.approx(2.8)
        assert valores['top_reference'] == 'slab_underside'
        assert valores['top_slab_id'] == sesion.meta(forjado)['id']
        campos = modulo(plugin, 'linea_fichas')
        datos = dict(registro)
        lista = (campos.campos_muro(ctx, datos)[0] if clase == 'wall'
                 else campos.campos_pilar(datos, ctx=ctx))
        assert {'top_reference', 'top_slab_id'} <= {c.clave for c in lista}
    finally:
        dialogo.close()


@pytest.mark.parametrize('clase', ['wall', 'column'])
def test_no_se_reasigna_silenciosamente_un_forjado_inexistente_en_la_ficha(plugin, qapp, clase):
    from PySide6.QtWidgets import QDialogButtonBox

    sesion, entidad, _forjado = modelos.caso(plugin, clase)
    registro = {**sesion.meta(entidad), 'top_slab_id': 'forjado_que_no_existe'}
    formas = modulo(plugin, 'bim_dialogs')
    ctx = sesion.tool('MURO').ctx
    dialogo, leer = (formas.wall_form(ctx, registro) if clase == 'wall'
                     else formas.column_form(ctx, registro))
    try:
        assert not dialogo.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).isEnabled()
        with pytest.raises(ValueError, match='[Ff]orjado'):
            leer()
    finally:
        dialogo.close()
