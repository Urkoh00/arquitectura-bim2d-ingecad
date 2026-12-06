# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: editar una pieza conserva el INSERT y deriva planta y sólidos de la misma definición.
from copy import deepcopy

import pytest
from core.actions import rotate_entities, scale_entities
from tests import test_ingecad_integration as integracion
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo
from tests.verificacion_r27 import estado


plugin = integracion.plugin


def caso(plugin, tipo='modulo_bajo'):
    sesion = Session(plugin)
    contexto = sesion.tool('MURO').ctx
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    catalogo['levels'].append({'id': 'alta', 'name': 'Planta alta', 'elevation': 3})
    sesion.history.execute(niveles.StoreCatalog(catalogo))
    datos = modulo(plugin, 'muebles_catalogo').definicion(tipo)
    orden = modulo(plugin, 'muebles').insertar(contexto, (2, 2), datos)
    return sesion, contexto, orden.entity


def cambiar(plugin, contexto, entidad, valores):
    cambio = modulo(plugin, 'muebles_edicion').cambio(entidad, valores)
    modulo(plugin, 'transactions').apply_architectural_change(contexto, cambio, kind='furniture')


@pytest.mark.parametrize('clave,valor', [('width', 1.2), ('depth', .75), ('height', 1.1),
                                        ('rotation', 35), ('level_offset', .8),
                                        ('level_id', 'alta')])
def test_edicion_conserva_fuente_y_se_deshace_en_un_paso(plugin, clave, valor):
    sesion, contexto, entidad = caso(plugin)
    antes = estado(plugin, sesion.document)
    identidad, manejador = sesion.meta(entidad)['id'], entidad.dxf.handle
    profundidad = sesion.history.depth
    cambiar(plugin, contexto, entidad, {clave: valor})
    datos = sesion.meta(entidad)
    assert datos[clave] == valor
    assert datos['id'] == identidad and entidad.dxf.handle == manejador
    assert sesion.history.depth == profundidad + 1
    assert len([e for e in sesion.document.doc.modelspace()
                if (sesion.meta(e) or {}).get('kind') == 'furniture']) == 1
    assert datos['base'] == (3 if clave == 'level_id' else valor if clave == 'level_offset' else 0)
    despues = estado(plugin, sesion.document)
    sesion.history.undo()
    assert estado(plugin, sesion.document) == antes
    sesion.history.redo()
    assert estado(plugin, sesion.document) == despues


@pytest.mark.parametrize('valores', [{'width': 0}, {'depth': -1}, {'height': -1},
                                    {'rotation': float('nan')}, {'level_offset': float('inf')},
                                    {'level_id': 'ausente'}])
def test_rechazo_no_deja_cambios_ni_historial(plugin, valores):
    sesion, contexto, entidad = caso(plugin)
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth
    with pytest.raises(ValueError):
        cambiar(plugin, contexto, entidad, valores)
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes
    assert sesion.history.depth == profundidad


def test_cambio_no_altera_otras_referencias_del_bloque_compartido(plugin, tmp_path):
    from core.document import Document

    sesion, contexto, entidad = caso(plugin)
    muebles = modulo(plugin, 'muebles')
    segundo = muebles.insertar(contexto, (5, 2), sesion.meta(entidad)).entity
    original = deepcopy(sesion.meta(segundo))
    assert segundo.dxf.name == entidad.dxf.name
    cambiar(plugin, contexto, entidad, {'width': 1.2, 'level_id': 'alta', 'level_offset': .4})
    assert sesion.meta(segundo) == original
    assert segundo.dxf.name != entidad.dxf.name
    contorno = modulo(plugin, 'muebles_catalogo').contorno(sesion.meta(entidad))
    perfil = muebles.puntos_planta(sesion.meta(entidad), contorno)
    assert max(x for x, _ in perfil) - min(x for x, _ in perfil) == pytest.approx(1.2)
    contrato = modulo(plugin, 'exchange').build(sesion.document.doc)
    elemento = next(e for e in contrato['elements'] if e['id'] == sesion.meta(entidad)['id'])
    z = [p[2] for cara in elemento['faces'] for p in cara['outer']]
    assert min(z) == pytest.approx(3.4)
    ruta = tmp_path / 'mueble_editado.dxf'
    sesion.document.save_as(ruta)
    recuperado = Document.load(ruta)
    assert modulo(plugin, 'exchange').build(recuperado.doc) == contrato


def test_editar_despues_de_transformar_no_aplica_la_escala_dos_veces(plugin):
    sesion, contexto, entidad = caso(plugin)
    transacciones = modulo(plugin, 'transactions')
    transacciones.apply_architectural_change(contexto, scale_entities([entidad], (2, 2), 2))
    transacciones.apply_architectural_change(contexto, rotate_entities([entidad], (2, 2), 30))
    originales = deepcopy(sesion.meta(entidad))
    cambiar(plugin, contexto, entidad, {'height': 1.1})
    datos = sesion.meta(entidad)
    for clave in ('width', 'depth', 'rotation', 'position', 'mirrored', 'detalle_escala'):
        assert datos[clave] == originales[clave]
    assert entidad.dxf.xscale == entidad.dxf.yscale == 1
    assert entidad.dxf.rotation == pytest.approx(30)


def test_fallo_al_dibujar_recupera_entidad_recursos_y_datos(plugin, monkeypatch):
    sesion, contexto, entidad = caso(plugin)
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth

    def fallar(*_):
        raise ValueError('Fallo inducido de recurso')

    monkeypatch.setattr(modulo(plugin, 'muebles'), 'dibujar_bloque', fallar)
    with pytest.raises(ValueError, match='Fallo inducido'):
        cambiar(plugin, contexto, entidad, {'width': 1.3})
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes
    assert sesion.history.depth == profundidad


def test_edicion_reflejada_coincide_con_el_bloque_nativo(plugin):
    from core.actions import mirror_entities

    sesion, contexto, entidad = caso(plugin, 'encimera_l')
    modulo(plugin, 'transactions').apply_architectural_change(
        contexto, mirror_entities([entidad], (0, 0), (1, 0), False))
    antes = estado(plugin, sesion.document)
    cambiar(plugin, contexto, entidad, {'width': 2.8})
    assert sesion.meta(entidad)['mirrored'] and entidad.dxf.yscale == -1
    actuales = modulo(plugin, 'muebles_edicion').datos_actuales(entidad)
    assert actuales['width'] == 2.8 and actuales['mirrored']
    sesion.history.undo()
    assert estado(plugin, sesion.document) == antes
