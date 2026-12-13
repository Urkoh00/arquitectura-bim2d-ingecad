# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las aristas proyectadas conservan sus propietarios reales, sin elegir uno arbitrariamente.
from copy import deepcopy

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin
from tests.test_vistas_arq import casa, _anclas, _detalles


def escenario(plugin):
    sesion = casa(plugin)
    herramienta = sesion.tool('ALZADOARQ')
    for punto in ((-1, -3), (7, -3), (3, 0), (12, 0)):
        herramienta.on_point(punto)
    ancla, datos = _anclas(sesion)[0]
    puerta = next(e for e in sesion.document.doc.modelspace()
                  if (m := sesion.meta(e) or {}).get('kind') == 'opening' and m['type'] == 'door')
    return sesion, herramienta.ctx, ancla, puerta


def test_union_colineal_conserva_todos_los_propietarios(plugin):
    geometria = modulo(plugin, 'geom.vistas')
    resultado = geometria._sin_duplicados([((0, 0), (2, 0), 'muro-a'),
                                         ((1, 0), (3, 0), 'muro-b')])
    assert len(resultado) == 1
    assert resultado[0][:2] == ((0, 0), (3, 0))
    assert resultado[0][2] == ('muro-a', 'muro-b')


def test_alzado_guarda_referencias_a_puerta_original(plugin):
    sesion, _contexto, ancla, puerta = escenario(plugin)
    identidad = sesion.meta(puerta)['id']
    detalles = _detalles(sesion, sesion.meta(ancla)['id'], 'visto')
    propios = [e for e in detalles if identidad in (sesion.meta(e) or {}).get('source_ids', [])]
    assert propios
    assert all(identidad in sesion.meta(e)['projected_ids'] for e in propios)


def test_propietario_derivado_se_toma_de_relaciones_y_no_del_prefijo(plugin):
    origen = modulo(plugin, 'vistas_origen')
    modelo = {'elements': [
        {'id': 'revestimiento', 'ifc_class': 'IfcCovering', 'host': 'pilar'},
        {'id': 'techo', 'ifc_class': 'IfcCovering', 'enums': {'PredefinedType': 'CEILING'},
         'psets': {'ARQ_IngeCAD': {'Recinto': 'recinto'}}},
        {'id': 'pilar-copia-sin-referencia', 'ifc_class': 'IfcCovering'},
        {'id': 'cuerpo-armario', 'ifc_class': 'IfcFurniture', 'host': 'muro',
         'params': {'cabinet_id': 'armario'}},
    ]}
    referencias = origen.mapa(modelo, {'pilar': {}, 'recinto': {}, 'armario': {}, 'muro': {}})
    assert referencias['revestimiento'] == ('pilar',)
    assert referencias['techo'] == ('recinto',)
    assert referencias['pilar-copia-sin-referencia'] == ()
    assert referencias['cuerpo-armario'] == ('armario',)


def test_piezas_proyectadas_no_tienen_agarres_de_deformacion_2d(plugin):
    sesion, _contexto, ancla, _puerta = escenario(plugin)
    for entidad in _detalles(sesion, sesion.meta(ancla)['id']):
        if 'source_ids' in sesion.meta(entidad):
            assert sesion.plugin.grip_handlers[entidad.dxftype()].grips(entidad) == []
    hatch = sesion.document.doc.modelspace().add_hatch()
    assert sesion.plugin.grip_handlers['HATCH'].grips(hatch) is None
