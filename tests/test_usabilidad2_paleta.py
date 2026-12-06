# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: paleta por familia y edición atómica de la selección.
from copy import deepcopy

import pytest
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_usabilidad1_agarres import escenario
from tests.test_usabilidad2_muebles import caso
from tests.test_usabilidad1_paleta import filas

plugin = integracion.plugin


def niveles(plugin, sesion):
    api = modulo(plugin, 'levels')
    catalogo = api.load(sesion.document)
    catalogo['levels'].append({'id': 'alta', 'name': 'Planta alta', 'elevation': 3})
    sesion.history.execute(api.StoreCatalog(catalogo))
    return catalogo


def test_planta_del_muro_sube_fuente_y_carpinteria_en_un_paso(plugin):
    sesion, contexto, muro, puerta = escenario(plugin)
    niveles(plugin, sesion)
    tabla = filas(plugin, contexto, [muro])
    assert tabla['Planta'].kind == 'combo'
    identificador = sesion.meta(muro)['id']
    profundidad = sesion.history.depth
    assert tabla['Planta'].apply('alta')
    assert sesion.meta(muro)['base'] == 3 and sesion.meta(muro)['level_id'] == 'alta'
    assert sesion.meta(puerta)['wall_id'] == identificador
    planta = modulo(plugin, 'level_layers').opening_level(
        sesion.document.doc, sesion.meta(puerta), sesion.meta(muro))
    assert planta['id'] == 'alta'
    assert sesion.history.depth == profundidad + 1
    sesion.history.undo()
    assert sesion.meta(muro)['base'] == 0
    sesion.history.redo()
    assert sesion.meta(muro)['base'] == 3


def test_tipo_catalogado_y_generico_con_las_reglas_de_la_ficha(plugin):
    sesion, contexto, muro, _ = escenario(plugin)
    parametros = modulo(plugin, 'parameters_arq')
    tipos = parametros.load_defaults(sesion.document)['wall_types']
    tipo = tipos[0]
    tabla = filas(plugin, contexto, [muro])
    assert tabla['Tipo'].kind == 'combo'
    assert tabla['Tipo'].apply(tipo['name'])
    datos = sesion.meta(muro)
    assert datos['layers'] == tipo['layers']
    assert datos['thickness'] == tipo['thickness']
    assert filas(plugin, contexto, [muro])['Espesor (m)'].kind == 'ro'
    assert filas(plugin, contexto, [muro])['Tipo'].apply('')
    assert not sesion.meta(muro).get('layers')
    assert filas(plugin, contexto, [muro])['Espesor (m)'].apply(.18)
    assert sesion.meta(muro)['thickness'] == .18


@pytest.mark.parametrize('hojas', [1, 2])
def test_ancho_de_hoja_no_es_ancho_de_hueco(plugin, hojas):
    sesion, contexto, _, puerta = escenario(plugin)
    arquitectura = modulo(plugin, 'architectural_v10')
    modulo(plugin, 'transactions').apply_architectural_change(
        contexto, arquitectura.edit_opening(puerta, width=1.5 if hojas == 2 else .9,
                                           leaves=hojas, leaf=.8))
    antes = deepcopy(sesion.meta(puerta))
    tabla = filas(plugin, contexto, [puerta])
    assert tabla['Ancho de hoja (m)'].get(puerta) == antes['leaf']
    assert tabla['Ancho de hoja (m)'].apply(.95)
    datos = sesion.meta(puerta)
    secundario = antes['leaf2'] if hojas == 2 else 0
    assert datos['width'] == pytest.approx(.95 + secundario + 2 * antes['frame_width'])
    assert datos['leaf'] == pytest.approx(.95)
    assert datos['offset'] == antes['offset'] and datos['id'] == antes['id']


def test_mano_y_sentido_se_refieren_al_eje_dirigido(plugin):
    sesion, contexto, _, puerta = escenario(plugin)
    tabla = filas(plugin, contexto, [puerta])
    assert tabla['Mano'].apply(1)
    assert tabla['Apertura hacia'].apply(-1)
    assert sesion.meta(puerta)['hinge'] == 1 and sesion.meta(puerta)['side'] == -1
    assert any('Dentro' in n and v == 1 for n, v in tabla['Apertura hacia'].items)


def test_ventana_ofrece_ancho_altura_y_antepecho_sin_campos_de_puerta(plugin):
    sesion, contexto, muro, _ = escenario(plugin)
    arquitectura = modulo(plugin, 'architectural_v10')
    orden = arquitectura.create_opening(muro, 4, 1.2, .8, 1.2, kind='window')
    modulo(plugin, 'transactions').apply_architectural_change(contexto, orden, kind='opening')
    tabla = filas(plugin, contexto, [orden.entity])
    assert not {'Mano', 'Ancho de hoja (m)'} & set(tabla)
    for etiqueta, valor in [('Ancho (m)', 1.4), ('Altura (m)', 1.1), ('Antepecho (m)', 1.3)]:
        assert tabla[etiqueta].apply(valor)
    assert sesion.meta(orden.entity)['width'] == pytest.approx(1.4)
    assert sesion.meta(orden.entity)['sill'] == 1.3


@pytest.mark.parametrize('etiqueta,clave,valor', [
    ('Ancho (m)', 'width', 1.2), ('Fondo (m)', 'depth', .75), ('Alto (m)', 'height', 1.1),
    ('Giro (°)', 'rotation', 35), ('Planta', 'level_id', 'alta'),
    ('Altura sobre suelo (m)', 'level_offset', .8),
])
def test_mueble_se_edita_desde_la_paleta(plugin, etiqueta, clave, valor):
    sesion, contexto, entidad = caso(plugin)
    tabla = filas(plugin, contexto, [entidad])
    assert tabla[etiqueta].apply(valor)
    assert sesion.meta(entidad)[clave] == valor


def test_seleccion_mixta_puerta_ventana_no_ofrece_una_hoja_falsa(plugin):
    sesion, contexto, muro, puerta = escenario(plugin)
    orden = modulo(plugin, 'architectural_v10').create_opening(muro, 4, 1.2, .8, 1.2, kind='window')
    modulo(plugin, 'transactions').apply_architectural_change(contexto, orden)
    assert plugin.properties_sections(contexto, [puerta, orden.entity]) == []


def test_fila_capturada_no_modifica_fuente_retirada(plugin):
    sesion, contexto, muro, _ = escenario(plugin)
    tabla = filas(plugin, contexto, [muro])
    sesion.document.doc.modelspace().unlink_entity(muro)
    profundidad = sesion.history.depth
    assert tabla['Nombre'].apply('Ya no existe') is False
    assert sesion.history.depth == profundidad


def test_planta_no_existente_rechaza_toda_la_seleccion(plugin):
    sesion, contexto, muro, _ = escenario(plugin)
    tabla = filas(plugin, contexto, [muro])
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    assert tabla['Planta'].apply('no existe') is False
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes


def test_dos_posiciones_que_colisionan_rechazan_la_operacion_completa(plugin):
    sesion, contexto, muro, puerta = escenario(plugin)
    orden = modulo(plugin, 'architectural_v10').create_opening(muro, 4, .9, 0, 2.1, kind='door')
    modulo(plugin, 'transactions').apply_architectural_change(contexto, orden)
    tabla = filas(plugin, contexto, [puerta, orden.entity])
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth
    assert tabla['Posición en muro (m)'].apply(3) is False
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes
    assert sesion.history.depth == profundidad


def test_geometria_multiple_es_lectura_y_los_datos_comunes_siguen_editables(plugin):
    sesion, contexto, muro, _ = escenario(plugin)
    orden = modulo(plugin, 'architectural_v10').create_wall((6, 0), (6, 5), .2, 3)
    modulo(plugin, 'transactions').apply_architectural_change(contexto, orden)
    tabla = filas(plugin, contexto, [muro, orden.entity])
    for etiqueta in ('Longitud (m)', 'Centro X (m)', 'Centro Y (m)'):
        assert tabla[etiqueta].kind == 'ro' and tabla[etiqueta].apply is None
    assert tabla['Nombre'].apply('Selección revisada')
    assert sesion.meta(muro)['name'] == sesion.meta(orden.entity)['name']


def test_no_se_edita_un_mueble_bloqueado(plugin):
    sesion, contexto, entidad = caso(plugin)
    sesion.document.doc.layers.get(entidad.dxf.layer).lock()
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    tabla = filas(plugin, contexto, [entidad])
    assert tabla['Ancho (m)'].apply(1.3) is False
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes


def test_aceptar_un_valor_sin_cambios_no_anade_historial(plugin):
    sesion, contexto, muro, _ = escenario(plugin)
    tabla = filas(plugin, contexto, [muro])
    profundidad = sesion.history.depth
    assert tabla['Longitud (m)'].apply(6)
    assert sesion.history.depth == profundidad
