# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la selección, las referencias y los grupos de dibujo conservan la geometría BIM al editar.
import copy

import pytest
from core import actions
from core.draworder import DrawOrderCommand, order_groups
from core.layers import RenameLayerCommand
from core.select import GeometryIndex
from core.snap import SnapEngine
from ezdxf import bbox
from render.backend import build_scene

from arquitectura_ingecad import architectural, architectural_v10, slabs
from arquitectura_ingecad.geom.soldadura import TOLERANCIA
from arquitectura_ingecad.wall_network import RegenerateContoursCommand
from tests import test_ingecad_integration
from tests.test_wall_tools import Session, draw

plugin = test_ingecad_integration.plugin
reactor_on = test_ingecad_integration.reactor_on


def _insertar_mueble(plugin):
    sesion = Session(plugin)
    herramienta = sesion.tool('BLOQUE')
    assert herramienta.on_option('1')
    herramienta.on_point((30.0, 40.0))
    entidad, = sesion.document.doc.modelspace().query('INSERT')
    return sesion, entidad


def _comprobar_limites(documento, entidad):
    limites = bbox.extents([entidad], fast=False)
    indice = GeometryIndex(documento)
    encontrados = indice.window((
        limites.extmin.x - 1, limites.extmin.y - 1,
        limites.extmax.x + 1, limites.extmax.y + 1,
    ))
    assert entidad.dxf.handle in encontrados
    assert indice.bounds_of([entidad.dxf.handle]) == pytest.approx((
        limites.extmin.x, limites.extmin.y, limites.extmax.x, limites.extmax.y,
    ), abs=TOLERANCIA, rel=0)


def _limites_geometria(documento, identidad, campo):
    entidades = []
    for entidad in documento.doc.modelspace():
        registro = architectural.metadata(entidad) or {}
        if registro.get(campo) == identidad or identidad in registro.get(campo, []):
            entidades.append(entidad)
    assert entidades
    caja = bbox.extents(entidades, fast=False)
    assert caja.has_data
    return caja.extmin.x, caja.extmin.y, caja.extmax.x, caja.extmax.y


def test_indice_y_grupo_del_bloque_tras_mover_y_deshacer(plugin, reactor_on):
    sesion, entidad = _insertar_mueble(plugin)
    antes = copy.deepcopy(architectural.metadata(entidad))
    sesion.history.execute(DrawOrderCommand([entidad], 'front'))
    _comprobar_limites(sesion.document, entidad)
    assert order_groups(sesion.document.doc.modelspace())[entidad.dxf.handle] == 1
    assert build_scene(sesion.document).lines.group_runs(1)
    pasos = sesion.history.depth
    sesion.history.execute(actions.move_entities([entidad], 2.5, 1.5))
    despues = architectural.metadata(entidad)
    assert despues['id'] == antes['id']
    assert despues['position'] == [32.5, 41.5]
    assert sesion.history.depth == pasos + 1
    _comprobar_limites(sesion.document, entidad)
    assert order_groups(sesion.document.doc.modelspace())[entidad.dxf.handle] == 1
    assert build_scene(sesion.document).lines.group_runs(1)
    sesion.history.undo()
    assert architectural.metadata(entidad) == antes
    _comprobar_limites(sesion.document, entidad)
    assert build_scene(sesion.document).lines.group_runs(1)


def test_referencias_del_bloque_omiten_capas_ocultas_y_renombradas(plugin):
    sesion, entidad = _insertar_mueble(plugin)
    motor = SnapEngine(sesion.document)
    punto = (30.0, 40.0)
    clases = frozenset({'INS'})
    assert motor.find(punto, 0.001, clases) is not None
    capa = sesion.document.doc.layers.get(entidad.dxf.layer)
    capa.off()
    assert motor.find(punto, 0.001, clases) is None
    capa.on()
    capa.freeze()
    assert motor.find(punto, 0.001, clases) is None
    capa.thaw()
    assert motor.find(punto, 0.001, clases) is not None
    nombre = entidad.dxf.layer
    sesion.history.execute(RenameLayerCommand(nombre, 'ARQ-OBJETOS-PRUEBA'))
    nueva = sesion.document.doc.layers.get('ARQ-OBJETOS-PRUEBA')
    nueva.off()
    assert motor.find(punto, 0.001, clases) is None
    nueva.on()
    assert motor.find(punto, 0.001, clases) is not None


def test_muro_y_carpinteria_conservan_contornos_y_sombreado_tras_editar(plugin, reactor_on):
    sesion = Session(plugin)
    draw(sesion.tool('MURO'), (0.0, 0.0), (6.0, 0.0))
    muro = next(entidad for entidad in sesion.document.doc.modelspace()
                if (architectural.metadata(entidad) or {}).get('kind') == 'wall')
    puerta = architectural_v10.create_opening(muro, 1.0, 0.9, 0.0, 2.1, kind='door')
    sesion.history.execute(puerta)
    sesion.history.execute(RegenerateContoursCommand())
    # El forjado es un HATCH real; los muros y la carpintería usan contornos.
    forjado = slabs.create(
        [(-1, -1), (7, -1), (7, 4), (-1, 4)], thickness=0.3, top=0.0,
        level=architectural.metadata(muro)['level'], name='Forjado de prueba',
    )
    sesion.history.execute(forjado)
    sesion.history.execute(DrawOrderCommand([forjado.entity], 'back'))
    identidad_muro = architectural.metadata(muro)['id']
    identidad_puerta = architectural.metadata(puerta.entity)['id']
    antes = copy.deepcopy(architectural.metadata(muro))
    contorno_antes = _limites_geometria(sesion.document, identidad_muro, 'wall_ids')
    simbolo_antes = _limites_geometria(sesion.document, identidad_puerta, 'opening_id')
    for editar in (False, True):
        if editar:
            sesion.history.execute(actions.move_entities([muro], 0.0, 2.0))
        espacio = sesion.document.doc.modelspace()
        assert list(espacio.query('HATCH'))
        assert list(espacio.query('LWPOLYLINE'))
        escena = build_scene(sesion.document)
        assert escena.triangles.group_runs(-1)
        assert escena.lines.group_runs(0)
        assert order_groups(espacio)[forjado.entity.dxf.handle] == -1
        assert architectural.metadata(muro)['id'] == identidad_muro
        assert architectural.metadata(puerta.entity)['id'] == identidad_puerta
        for identidad, campo, limites in (
                (identidad_muro, 'wall_ids', contorno_antes),
                (identidad_puerta, 'opening_id', simbolo_antes)):
            desplazamiento = 2.0 if editar else 0.0
            esperado = (limites[0], limites[1] + desplazamiento,
                        limites[2], limites[3] + desplazamiento)
            assert _limites_geometria(sesion.document, identidad, campo) == pytest.approx(
                esperado, abs=TOLERANCIA, rel=0,
            )
    assert architectural.metadata(muro)['a'][1] == pytest.approx(antes['a'][1] + 2.0)
    sesion.history.undo()
    assert architectural.metadata(muro) == antes
    assert _limites_geometria(sesion.document, identidad_muro, 'wall_ids') == pytest.approx(
        contorno_antes, abs=TOLERANCIA, rel=0,
    )
    assert _limites_geometria(sesion.document, identidad_puerta, 'opening_id') == pytest.approx(
        simbolo_antes, abs=TOLERANCIA, rel=0,
    )
    assert build_scene(sesion.document).triangles.group_runs(-1)
