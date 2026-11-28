# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: piezas únicas, deshacer íntegro, recursos y persistencia del amueblado.
from copy import deepcopy

import ezdxf
import pytest

from tests.aceptacion_planos2d import Sesion, cargar_perfil, comprobar_deshacer, modulo
from tests.test_r46_catalogo import TIPOS

SPEC = cargar_perfil()


def insertar(sesion, tipo='sofa_2', punto=(2, 3), **valores):
    biblioteca = modulo('muebles_catalogo')
    datos = {**biblioteca.definicion(tipo), **valores}
    return modulo('muebles').insertar(sesion.ctx, punto, datos)


@pytest.mark.parametrize('tipo', TIPOS)
def test_cada_pieza_es_un_insert_con_datos_y_dibujo_sin_texto(tipo):
    sesion = Sesion(SPEC)
    orden = insertar(sesion, tipo, rotation=37)
    entidad = orden.entity
    assert entidad.dxftype() == 'INSERT'
    assert entidad.dxf.layer == 'ARQ-MOBILIARIO'
    assert tuple(entidad.dxf.insert) == (2, 3, 0)
    datos = sesion.datos(entidad)
    assert datos['kind'] == 'furniture' and datos['id']
    for clave in ('width', 'depth', 'height', 'rotation', 'ifc_class', 'is_wet_fixture'):
        assert datos[clave] == {**modulo('muebles_catalogo').definicion(tipo), 'rotation': 37}[clave]
    bloque = sesion.document.doc.blocks[entidad.dxf.name]
    assert len(bloque) >= 3
    assert all(e.dxftype() == 'LWPOLYLINE' for e in bloque)
    assert all(e.dxf.layer == '0' for e in bloque)
    assert len(list(sesion.document.doc.modelspace())) == 1


def test_insertar_deshacer_rehacer_restaura_bloques_y_capas():
    sesion = Sesion(SPEC)
    bloques = {b.name for b in sesion.document.doc.blocks}
    ordenes = []
    comprobar_deshacer(sesion, lambda: ordenes.append(insertar(sesion)))
    orden = ordenes[0]
    identificador = sesion.datos(orden.entity)['id']
    nombre = orden.entity.dxf.name
    for _ in range(3):
        sesion.history.undo()
        assert {b.name for b in sesion.document.doc.blocks} == bloques
        sesion.history.redo()
        assert sesion.datos(orden.entity)['id'] == identificador
        assert len(sesion.document.doc.blocks[nombre]) >= 3
    assert not sesion.document.doc.audit().has_errors


def test_dxf_recarga_simbolo_y_parametros_sin_recrear_identidad(tmp_path):
    sesion = Sesion(SPEC)
    orden = insertar(sesion, 'encimera_l', width=3.1, depth=2.2, base=3.0, rotation=28)
    antes = deepcopy(sesion.datos(orden.entity))
    ruta = tmp_path / 'muebles.dxf'
    sesion.document.doc.saveas(ruta)
    dibujo = ezdxf.readfile(ruta)
    entidad = next(e for e in dibujo.modelspace() if e.dxftype() == 'INSERT')
    assert modulo('architectural').metadata(entidad) == antes
    assert len(dibujo.blocks[entidad.dxf.name]) == len(sesion.document.doc.blocks[orden.entity.dxf.name])
    assert not dibujo.audit().has_errors


@pytest.mark.parametrize('posicion', (1, 3))
def test_fallo_en_trazo_del_bloque_no_deja_recursos(monkeypatch, posicion):
    from ezdxf.layouts import BlockLayout

    sesion = Sesion(SPEC)
    bloques = {b.name for b in sesion.document.doc.blocks}
    manejadores = set(sesion.document.doc.entitydb)
    capas = {c.dxf.name for c in sesion.document.doc.layers}
    original = BlockLayout.add_lwpolyline
    llamadas = []

    def fallar(layout, *args, **kwargs):
        entidad = original(layout, *args, **kwargs)
        llamadas.append(entidad)
        if len(llamadas) == posicion:
            raise RuntimeError('Fallo de prueba tras crear un trazo')
        return entidad

    monkeypatch.setattr(BlockLayout, 'add_lwpolyline', fallar)
    with pytest.raises(RuntimeError):
        insertar(sesion)
    assert len(llamadas) == posicion
    assert sesion.history.depth == 0
    assert not list(sesion.document.doc.modelspace())
    assert {b.name for b in sesion.document.doc.blocks} == bloques
    assert {c.dxf.name for c in sesion.document.doc.layers} == capas
    assert set(sesion.document.doc.entitydb) == manejadores


def test_cien_inserciones_iguales_comparten_definicion_con_ids_independientes():
    sesion = Sesion(SPEC)
    entidades = [insertar(sesion, 'inodoro', punto=(i, 0)).entity for i in range(100)]
    nombres = {e.dxf.name for e in entidades}
    assert len(nombres) == 1
    assert len({sesion.datos(e)['id'] for e in entidades}) == 100
    assert len(sesion.document.doc.blocks[next(iter(nombres))]) == 4
    segundo_tipo = insertar(sesion, 'inodoro', width=0.5).entity
    assert segundo_tipo.dxf.name not in nombres
    assert len([b for b in sesion.document.doc.blocks if b.name.startswith('ARQ_MOB_')]) == 2
    for _ in range(101):
        sesion.history.undo()
    assert not list(sesion.document.doc.modelspace())
    assert not [b for b in sesion.document.doc.blocks if b.name.startswith('ARQ_MOB_')]
    for _ in range(101):
        sesion.history.redo()
    assert len({e.dxf.name for e in entidades}) == 1
    assert len({sesion.datos(e)['id'] for e in entidades}) == 100
    assert not sesion.document.doc.audit().has_errors


def test_compartir_bloque_no_comparte_parametros_y_undo_respeta_sus_usuarios():
    sesion = Sesion(SPEC)
    primera = insertar(sesion, 'sofa_2').entity
    segunda = insertar(sesion, 'sofa_2', rotation=30, base=3).entity
    assert primera.dxf.name == segunda.dxf.name
    assert sesion.datos(primera)['rotation'] == 0
    assert sesion.datos(segunda)['rotation'] == 30
    sesion.history.undo()
    assert primera.is_alive and primera.dxf.name in sesion.document.doc.blocks
    assert len(list(primera.virtual_entities())) > 0
    sesion.history.undo()
    assert primera.dxf.name not in sesion.document.doc.blocks
