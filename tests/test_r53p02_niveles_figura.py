# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la figura acotada usa forjados reales y su edición se propaga en un solo Deshacer.
from copy import deepcopy

import pytest

from tests import test_r53p02_alturas as modelos
from tests import test_r53p02_fichas_altura as fichas
from tests.escenarios_r27 import modulo

plugin = modelos.plugin
qapp = fichas.qapp


def caso(plugin):
    sesion, muro, forjado = modelos.caso(plugin)
    inferior = modulo(plugin, 'slabs').create(
        [(-1, -1), (7, -1), (7, 7), (-1, 7)], top=0, thickness=.2,
        level_id=sesion.meta(muro)['level_id'], level='Planta baja'
    )
    modulo(plugin, 'transactions').apply_architectural_change(sesion.tool('MURO').ctx, inferior)
    return sesion, muro, forjado


def test_figura_cota_todas_las_caras_y_actualiza_el_espesor_propuesto(plugin):
    sesion, _muro, forjado = caso(plugin)
    catalogo = modulo(plugin, 'levels').load(sesion.document)
    datos = modulo(plugin, 'niveles_esquema').datos_esquema(
        sesion.document.doc, catalogo, catalogo['levels'][1]['id']
    )
    assert datos['cota_planta'] == pytest.approx(3)
    assert datos['cara_superior'] == pytest.approx(3)
    assert datos['cara_inferior'] == pytest.approx(2.8)
    assert datos['espesor'] == pytest.approx(.2)
    assert datos['altura_libre'] == pytest.approx(2.8)
    catalogo['_forjados_espesores'] = {sesion.meta(forjado)['id']: .3}
    nuevo = modulo(plugin, 'niveles_esquema').datos_esquema(
        sesion.document.doc, catalogo, catalogo['levels'][1]['id']
    )
    assert nuevo['cara_superior'] == pytest.approx(3)
    assert nuevo['cara_inferior'] == pytest.approx(2.7)
    assert nuevo['altura_libre'] == pytest.approx(2.7)


def test_niveles_edita_el_forjado_y_las_alturas_en_la_misma_transaccion(plugin, qapp):
    sesion, muro, forjado = caso(plugin)
    niveles = modulo(plugin, 'levels')
    original = deepcopy(sesion.meta(muro))
    profundidad = sesion.history.depth
    dialogo, leer = niveles.form(sesion.tool('MURO').ctx, niveles.load(sesion.document))
    try:
        estado = dialogo._arq
        estado['table'].setCurrentCell(1, 0)
        qapp.processEvents()
        assert estado['esquema'].datos['cara_inferior'] == pytest.approx(2.8)
        estado['espesor_forjado'].setValue(.3)
        assert estado['esquema'].datos['cara_inferior'] == pytest.approx(2.7)
        assert modulo(plugin, 'slabs').read(forjado)['thickness'] == pytest.approx(.2)
        niveles.apply(sesion.tool('MURO').ctx, leer())
        assert sesion.history.depth == profundidad + 1
        assert sesion.meta(muro)['height'] == pytest.approx(2.7)
        assert modulo(plugin, 'slabs').read(forjado)['thickness'] == pytest.approx(.3)
        sesion.history.undo()
        assert sesion.meta(muro) == original
        assert modulo(plugin, 'slabs').read(forjado)['thickness'] == pytest.approx(.2)
        sesion.history.redo()
        assert sesion.meta(muro)['height'] == pytest.approx(2.7)
    finally:
        dialogo.close()


def test_cancelar_la_figura_no_cambia_el_modelo(plugin, qapp):
    sesion, muro, forjado = caso(plugin)
    original = deepcopy(sesion.meta(muro))
    profundidad = sesion.history.depth
    niveles = modulo(plugin, 'levels')
    dialogo, _leer = niveles.form(sesion.tool('MURO').ctx, niveles.load(sesion.document))
    dialogo._arq['table'].setCurrentCell(1, 0)
    dialogo._arq['espesor_forjado'].setValue(.4)
    dialogo.reject()
    assert sesion.history.depth == profundidad
    assert sesion.meta(muro) == original
    assert modulo(plugin, 'slabs').read(forjado)['thickness'] == pytest.approx(.2)


def test_sin_forjado_no_se_inventa_el_espesor_ni_la_altura(plugin):
    from tests.test_wall_tools import Session

    sesion = Session(plugin)
    catalogo = modulo(plugin, 'levels').load(sesion.document)
    datos = modulo(plugin, 'niveles_esquema').datos_esquema(
        sesion.document.doc, catalogo, catalogo['active']
    )
    assert datos['espesor'] is None
    assert datos['altura_libre'] is None
    assert datos['cara_inferior'] is None


def test_cota_y_espesor_simultaneos_comparten_el_forjado_propuesto(plugin, qapp):
    sesion, muro, forjado = caso(plugin)
    niveles = modulo(plugin, 'levels')
    original = deepcopy(sesion.meta(muro))
    dialogo, leer = niveles.form(sesion.tool('MURO').ctx, niveles.load(sesion.document))
    try:
        dialogo._arq['table'].setCurrentCell(1, 0)
        dialogo._arq['table'].cellWidget(1, 1).setValue(4)
        dialogo._arq['espesor_forjado'].setValue(.3)
        assert dialogo._arq['esquema'].datos['cara_inferior'] == pytest.approx(3.7)
        niveles.apply(sesion.tool('MURO').ctx, leer())
        assert sesion.meta(muro)['height'] == pytest.approx(3.7)
        assert modulo(plugin, 'slabs').read(forjado)['base'] == pytest.approx(3.7)
        sesion.history.undo()
        assert sesion.meta(muro) == original
    finally:
        dialogo.close()


def test_figura_rechaza_la_propuesta_que_dejaria_alturas_no_positivas(plugin, qapp):
    sesion, muro, forjado = caso(plugin)
    niveles = modulo(plugin, 'levels')
    original = deepcopy(sesion.meta(muro))
    dialogo, leer = niveles.form(sesion.tool('MURO').ctx, niveles.load(sesion.document))
    try:
        dialogo._arq['table'].setCurrentCell(1, 0)
        dialogo._arq['espesor_forjado'].setValue(4)
        with pytest.raises(ValueError, match='positiva'):
            leer()
        assert sesion.meta(muro) == original
        assert modulo(plugin, 'slabs').read(forjado)['thickness'] == pytest.approx(.2)
    finally:
        dialogo.close()
