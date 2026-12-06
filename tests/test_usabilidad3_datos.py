# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: datos incompletos se localizan y rechazan antes de editar, sin inventar medidas.
from copy import deepcopy

import pytest
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_usabilidad1_agarres import escenario
from tests.test_usabilidad2_muebles import caso

plugin = integracion.plugin
CASOS = {
    'wall': ({'a': [0, 0], 'b': [2, 0], 'thickness': .2, 'height': 3, 'base': 0}, 'height'),
    'column': ({'center': [0, 0], 'shape': 'rect', 'height': 3, 'base': 0}, 'center'),
    'opening': ({'wall_id': 'm', 'offset': 1, 'width': .9, 'height': 2.1,
                 'sill': 0, 'type': 'door'}, 'width'),
    'space': ({'seed': [1, 1], 'height': 3}, 'seed'),
    'slab': ({'outer': [[0, 0], [3, 0], [3, 3]], 'thickness': .2, 'base': 0}, 'outer'),
    'roof': ({'outer': {'id': 'anillo', 'vertices': [
        {'id': 'a', 'xy': [0, 0]}, {'id': 'b', 'xy': [3, 0]},
        {'id': 'c', 'xy': [3, 3]}]}}, 'outer'),
    'arq_view': ({'p': [0, 0], 'q': [3, 0], 'lado': [1, 2]}, 'p'),
    'furniture': ({'furniture_type': 'modulo_bajo', 'width': .6, 'depth': .6,
                   'height': .9, 'base': 0}, 'height'),
}


@pytest.mark.parametrize('tipo', CASOS)
@pytest.mark.parametrize('nulo', [False, True])
def test_campo_obligatorio_ausente_o_nulo_no_se_normaliza(plugin, tipo, nulo):
    registro, campo = deepcopy(CASOS[tipo])
    registro.update(id='identidad', kind=tipo)
    if nulo:
        registro[campo] = None
    else:
        registro.pop(campo)
    anterior = deepcopy(registro)
    api = modulo(plugin, 'validacion_fuentes')
    errores = api.problemas(registro)
    assert any(campo in texto for texto in errores)
    with pytest.raises(ValueError, match=campo):
        api.exigir(registro, entidad='ABC')
    assert registro == anterior


@pytest.mark.parametrize('campo,valor', [('height', True), ('height', 'desconocido'),
                                       ('height', float('nan')), ('a', [None, 0]),
                                       ('b', [0]), ('id', '')])
def test_formato_obligatorio_invalido_tiene_contexto(plugin, campo, valor):
    registro = {'id': 'identidad', 'kind': 'wall', **deepcopy(CASOS['wall'][0]), campo: valor}
    with pytest.raises(ValueError, match=campo) as error:
        modulo(plugin, 'validacion_fuentes').exigir(registro, entidad='ABC')
    assert 'ABC' in str(error.value)


def corromper(plugin, sesion, entidad, campo):
    datos = sesion.meta(entidad)
    datos.pop(campo)
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), entidad, datos)


@pytest.mark.parametrize('tipo,campo', [('muro', 'id'), ('puerta', 'width'), ('mueble', 'height')])
def test_paleta_informa_la_fuente_danada_sin_filas_editables(plugin, tipo, campo):
    if tipo == 'mueble':
        sesion, contexto, entidad = caso(plugin)
    else:
        sesion, contexto, muro, puerta = escenario(plugin)
        entidad = muro if tipo == 'muro' else puerta
    corromper(plugin, sesion, entidad, campo)
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    secciones = modulo(plugin, 'paleta_arq').secciones(contexto, [entidad])
    assert len(secciones) == 1 and len(secciones[0][1]) == 1
    aviso = secciones[0][1][0]
    assert aviso.kind == 'ro' and aviso.apply is None
    assert campo in aviso.get(entidad) and entidad.dxf.handle in aviso.get(entidad)
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes


def test_doble_clic_no_abre_una_ficha_con_medidas_inventadas(plugin, monkeypatch):
    sesion, contexto, muro, _ = escenario(plugin)
    corromper(plugin, sesion, muro, 'height')
    ficha = modulo(plugin, 'bim_dialogs')
    monkeypatch.setattr(ficha, 'available', lambda _: True)
    monkeypatch.setattr(ficha, 'wall_properties',
                        lambda *_: pytest.fail('No debe abrir una ficha incompleta'))
    profundidad = sesion.history.depth
    assert modulo(plugin, 'double_click').on_double_click(contexto, muro)
    assert sesion.history.depth == profundidad
    assert any('height' in texto for texto in sesion.out)


def test_texto_no_ofrece_valores_por_defecto_para_reparar_fuente_incompleta(plugin):
    sesion, _, muro, _ = escenario(plugin)
    corromper(plugin, sesion, muro, 'height')
    herramienta = sesion.tool('-PROPIEDADESARQ')
    sesion.services.pick_entity = lambda *_: muro
    profundidad = sesion.history.depth
    herramienta.on_point((1, 0))
    assert herramienta._campos_texto is None
    assert sesion.history.depth == profundidad
    assert any('height' in texto for texto in sesion.out)


def test_validar_localiza_mueble_incompleto_y_no_lo_reescribe(plugin):
    sesion, _, entidad = caso(plugin)
    corromper(plugin, sesion, entidad, 'height')
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    informe = modulo(plugin, 'quality').audit_architecture(sesion.document)
    assert any('height' in p['text'] and entidad.dxf.handle in p['handles']
               for p in informe['localizables'])
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes


def test_edicion_directa_del_mueble_no_reconstruye_su_altura_ausente(plugin):
    sesion, _, entidad = caso(plugin)
    corromper(plugin, sesion, entidad, 'height')
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    with pytest.raises(ValueError, match='height'):
        modulo(plugin, 'muebles_edicion').cambio(entidad, {'width': 1.2})
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes


def test_vista_danada_tiene_aviso_localizable(plugin):
    sesion, _, _, _ = escenario(plugin)
    entidad = sesion.document.doc.modelspace().add_point((0, 0))
    registro = {'id': 'vista-incompleta', 'kind': 'arq_view',
                'q': [3, 0], 'lado': [1, 2], 'tipo': 'seccion'}
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), entidad, registro)
    informe = modulo(plugin, 'quality').audit_architecture(sesion.document)
    assert any('p:' in p['text'] and entidad.dxf.handle in p['handles']
               for p in informe['localizables'])


@pytest.mark.parametrize('tipo', CASOS)
def test_lectura_valida_conserva_los_campos_opcionales_sin_inventarlos(plugin, tipo):
    registro = {'id': 'identidad', 'kind': tipo, **deepcopy(CASOS[tipo][0])}
    antes = deepcopy(registro)
    assert modulo(plugin, 'validacion_fuentes').exigir(registro) == antes
    assert registro == antes and 'name' not in registro


def test_cubierta_con_anillo_identificado_usa_su_formato_real(plugin):
    from tests.test_r30_cubiertas_cad import crear_caso

    sesion, entidad = crear_caso(plugin, numero=1)
    registro = sesion.meta(entidad)
    assert modulo(plugin, 'validacion_fuentes').exigir(registro) == registro
    assert modulo(plugin, 'integrity').audit(sesion.document.doc) == []


@pytest.mark.parametrize('nulo', [False, True])
def test_muro_incompleto_no_convierte_su_carpinteria_en_huerfana(plugin, nulo):
    sesion, _, muro, puerta = escenario(plugin)
    corromper(plugin, sesion, muro, 'height')
    if nulo:
        registro = sesion.meta(muro)
        registro['height'] = None
        modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), muro, registro)
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    problemas = modulo(plugin, 'integrity').audit(sesion.document.doc)
    dependientes = [p for p in problemas if p['handles'][0] == puerta.dxf.handle]
    assert dependientes and all(p['code'] == 'anfitrion' for p in dependientes)
    assert all('no existe' not in p['text'] and 'bórrela' not in p['text'] for p in dependientes)
    assert muro.dxf.handle in dependientes[0]['handles']
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes
