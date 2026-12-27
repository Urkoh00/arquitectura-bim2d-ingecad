# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: caracteriza la recuperación de recursos y demuestra que la ida y vuelta libera su clon.
import gc
import weakref

import pytest

from tests import recorridos_planos2d as recorridos
from tests.aceptacion_planos2d import (
    Sesion, cargar_perfil, comprobar_deshacer, estado, modulo,
)
from tests.test_ingecad_integration import plugin
from tests.test_r21_roundtrip import fixture
from tests.test_r12_conversion import module


@pytest.mark.parametrize('nombre', ('MURO', 'CARPINTERIA', 'RECINTO', 'BLOQUE', 'CAPASARQ'))
def test_creacion_conserva_un_deshacer_y_un_rehacer(nombre, monkeypatch):
    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    spec = cargar_perfil()
    sesion = Sesion(spec) if nombre == 'CAPASARQ' else recorridos.preparar(spec, nombre)
    comprobar_deshacer(sesion, lambda: recorridos.ejecutar(sesion, nombre, monkeypatch))


def test_fabrica_fallida_puede_tocar_tablas_anteriores_sin_declararlas():
    """Una lista de recursos nuevos no basta: la fábrica puede editar una capa anterior."""
    sesion = Sesion(cargar_perfil())
    dibujo = sesion.document.doc
    capa = dibujo.layers.new('Anterior', dxfattribs={'color': 2})
    estilo = dibujo.styles.get('Standard')
    atributos_estilo = estilo.dxf.all_existing_dxf_attribs().copy()
    antes = estado(sesion)
    manejadores = set(dibujo.entitydb)
    bloques = set(dibujo.blocks.block_names())

    class FabricaFallida:
        name = 'Creación de prueba'

        def do(self, documento):
            capa.dxf.color = 6
            estilo.dxf.font = 'otro.shx'
            dibujo.layers.new('Nueva')
            bloque = dibujo.blocks.new('Nuevo')
            bloque.add_line((0, 0), (1, 0))
            dibujo.modelspace().add_blockref('Nuevo', (0, 0))
            raise ValueError('Fallo después de cambiar recursos anteriores')

    orden = modulo('transactions').SafeArchitecturalCommand('Prueba', [FabricaFallida()])
    profundidad = sesion.history.depth
    with pytest.raises(ValueError, match='recursos anteriores'):
        sesion.ctx.execute(orden)
    assert sesion.history.depth == profundidad
    assert estado(sesion) == antes
    assert estilo.dxf.all_existing_dxf_attribs() == atributos_estilo
    assert set(dibujo.entitydb) == manejadores
    assert set(dibujo.blocks.block_names()) == bloques


def test_las_ediciones_y_el_historial_no_retienen_el_clon(plugin, monkeypatch):
    sesion, contexto, muro, hueco = fixture(plugin)
    motor = module(sesion, 'roundtrip')
    modelo = module(sesion, 'roundtrip_model')
    origen = motor.snapshot(sesion.document.doc)
    propuesta, _pendientes = modelo.propose(origen, sesion.meta(hueco)['id'], {'operation': 'SLIDING'})
    propuesta, _pendientes = modelo.propose(propuesta, sesion.meta(muro)['id'], {'thickness': 0.4})
    propuesta['catalog']['wall'].append({
        **propuesta['catalog']['wall'][0], 'name': 'Tipo adicional de ensayo',
    })
    pasos = motor._steps
    referencias = []

    def observar_clon(documento, datos, decisiones):
        referencias.extend((weakref.ref(documento), weakref.ref(documento.doc)))
        referencias.extend(weakref.ref(entidad) for entidad in documento.doc.modelspace())
        return pasos(documento, datos, decisiones)

    monkeypatch.setattr(motor, '_steps', observar_clon)
    orden = motor.accept(contexto, modelo.changes(origen, propuesta))
    assert any(type(cambio).__name__ == 'SetArchitecturalDefaults' for cambio in orden.commands)
    for cambio in orden.commands:
        entidad = getattr(cambio, 'entity', None)
        if entidad is not None:
            assert entidad.doc is sesion.document.doc
    sesion.history.undo()
    sesion.history.redo()
    gc.collect()
    assert referencias and all(referencia() is None for referencia in referencias)
