# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: nombres de catálogo y anclajes con espacios se aceptan al cambiar una pieza.
import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


@pytest.mark.parametrize('orden', ['BLOQUE', '-BLOQUE'])
def test_punto_admite_nombre_completo_y_se_guarda_en_la_pieza(plugin, orden):
    sesion = Session(plugin)
    herramienta = sesion.tool(orden)
    herramienta.on_option('silla')
    herramienta.valores['punto_insercion'] = 'inferior_derecha'
    herramienta.on_option('Punto')
    assert herramienta.wants_raw_text()
    herramienta.on_option('posterior izquierda')
    assert herramienta.pendiente is None
    assert herramienta.valores['punto_insercion'] == 'superior_izquierda'
    profundidad = sesion.history.depth
    herramienta.on_point((4, 5))
    datos = next(sesion.meta(e) for e in sesion.document.doc.modelspace()
                 if (sesion.meta(e) or {}).get('kind') == 'furniture')
    assert datos['punto_insercion'] == 'superior_izquierda'
    assert sesion.history.depth == profundidad + 1
    sesion.history.undo()
    assert not any((sesion.meta(e) or {}).get('kind') == 'furniture'
                   for e in sesion.document.doc.modelspace())
    sesion.history.redo()
    assert any((sesion.meta(e) or {}).get('id') == datos['id']
               for e in sesion.document.doc.modelspace())


@pytest.mark.parametrize('orden', ['BLOQUE', '-BLOQUE'])
@pytest.mark.parametrize('entrada', ['identificador', 'nombre'])
def test_cambiar_tipo_despues_de_elegir_acepta_mayusculas_y_nombre_visible(plugin, orden, entrada):
    sesion = Session(plugin)
    herramienta = sesion.tool(orden)
    herramienta.on_option('silla')
    nombre = modulo(plugin, 'muebles_catalogo').definicion('mesa_comedor')['name']
    respuesta = 'CAMA_DOBLE' if entrada == 'identificador' else nombre
    esperado = 'cama_doble' if entrada == 'identificador' else 'mesa_comedor'
    assert herramienta.on_option(respuesta)
    assert herramienta.valores['furniture_type'] == esperado
