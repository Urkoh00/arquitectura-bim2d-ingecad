# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: NIVELES guarda un espesor genérico de forjado por planta cuando no hay forjado real.
import pytest

from tests import test_r53p02_fichas_altura as fichas
from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_r27_configuracion_texto import responder
from tests.test_wall_tools import Session

qapp = fichas.qapp


def _con_primera(plugin, espesor=None):
    sesion = Session(plugin)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    primera = {'id': 'primera_v14913', 'name': 'Primera', 'elevation': 3.0}
    if espesor is not None:
        primera['slab_thickness'] = espesor
    catalogo['levels'].append(primera)
    sesion.history.execute(niveles.StoreCatalog(catalogo))
    return sesion, niveles


def test_el_catalogo_valida_el_espesor_generico(plugin):
    niveles = modulo(plugin, 'levels')
    base = {'schema': 1, 'active': 'a', 'levels': [{'id': 'a', 'name': 'Baja', 'elevation': 0.0}]}
    base['levels'][0]['slab_thickness'] = '0.3'
    assert niveles.validate(base)['levels'][0]['slab_thickness'] == 0.3
    for malo in (0.0, -0.1, float('nan'), 'grueso'):
        base['levels'][0]['slab_thickness'] = malo
        with pytest.raises(ValueError, match='genérico'):
            niveles.validate(base)


def test_la_figura_usa_el_generico_sin_forjado_real(plugin):
    sesion, niveles = _con_primera(plugin, .3)
    catalogo = niveles.load(sesion.document)
    catalogo['levels'][0]['slab_thickness'] = .25
    datos = modulo(plugin, 'niveles_esquema').datos_esquema(
        sesion.document.doc, catalogo, 'primera_v14913')
    assert datos['generico'] is True and datos['forjado_id'] is None
    assert datos['cara_superior'] == pytest.approx(3.0)
    assert datos['cara_inferior'] == pytest.approx(2.7)
    assert datos['altura_libre'] == pytest.approx(2.7)   # sobre la cara superior de la baja (0)


def test_sin_generico_no_se_supone_espesor(plugin):
    sesion, niveles = _con_primera(plugin)
    datos = modulo(plugin, 'niveles_esquema').datos_esquema(
        sesion.document.doc, niveles.load(sesion.document), 'primera_v14913')
    assert datos['espesor'] is None and datos['generico'] is False


def test_la_ficha_edita_el_generico_y_se_deshace(plugin, qapp):
    sesion, niveles = _con_primera(plugin)
    ctx = sesion.tool('MURO').ctx
    dialogo, leer = niveles.form(ctx, niveles.load(sesion.document))
    try:
        estado = dialogo._arq
        estado['table'].setCurrentCell(1, 0)
        qapp.processEvents()
        assert estado['espesor_forjado'].isEnabled()
        assert 'genérico' in estado['etiqueta_espesor'].text()
        estado['espesor_forjado'].setValue(.35)
        assert estado['esquema'].datos['cara_inferior'] == pytest.approx(2.65)
        niveles.apply(ctx, leer())
    finally:
        dialogo.close()
    primera = next(v for v in niveles.load(sesion.document)['levels'] if v['id'] == 'primera_v14913')
    assert primera['slab_thickness'] == pytest.approx(.35)
    sesion.history.undo()
    primera = next(v for v in niveles.load(sesion.document)['levels'] if v['id'] == 'primera_v14913')
    assert 'slab_thickness' not in primera


def test_forjado_toma_el_generico_de_la_planta_activa(plugin):
    sesion, niveles = _con_primera(plugin, .32)
    catalogo = niveles.load(sesion.document)
    catalogo['active'] = 'primera_v14913'
    sesion.history.execute(niveles.StoreCatalog(catalogo))
    assert sesion.tool('FORJADO').values['thickness'] == pytest.approx(.32)


def test_variante_por_texto_fija_y_quita_el_generico(plugin):
    sesion, niveles = _con_primera(plugin)
    responder(sesion.tool('-NIVELES'), {'accion': 'Editar', 'nivel': 'Primera', 'forjado': '30cm'})
    primera = next(v for v in niveles.load(sesion.document)['levels'] if v['id'] == 'primera_v14913')
    assert primera['slab_thickness'] == pytest.approx(.3)
    responder(sesion.tool('-NIVELES'), {'accion': 'Editar', 'nivel': 'Primera', 'forjado': '0'})
    primera = next(v for v in niveles.load(sesion.document)['levels'] if v['id'] == 'primera_v14913')
    assert 'slab_thickness' not in primera
