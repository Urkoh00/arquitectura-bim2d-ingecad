# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: nombre y pendiente de cada faldón conservan bandas de texto legibles en planta.
import math

import pytest
from ezdxf import bbox

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


@pytest.mark.parametrize('angulo', [0, 30])
def test_nombre_y_pendiente_del_mismo_faldon_no_se_superponen(plugin, angulo):
    sesion = Session(plugin)
    cubiertas = modulo(plugin, 'cubiertas')
    representacion = modulo(plugin, 'cubiertas_representacion_cad')
    radianes = math.radians(angulo)
    coseno, seno = math.cos(radianes), math.sin(radianes)
    contorno = [(x * coseno - y * seno, x * seno + y * coseno)
                for x, y in [(0, 0), (10, 0), (10, 8), (0, 8)]]
    modelo = cubiertas.resolver(cubiertas.crear_fuente(contorno, nivel_id='nivel', pendiente=0.32))
    modelo['representation'] = {**representacion.opciones_por_defecto(), 'enabled': True}
    espacio = sesion.document.doc.modelspace()
    fuente = espacio.add_lwpolyline(contorno, close=True)
    creadas = representacion.dibujar(espacio, fuente, modelo, 0)
    textos = [e for e in creadas if e.dxftype() == 'TEXT']
    nombres = [e for e in textos if sesion.meta(e)['kind'] == representacion.NOMBRE]
    pendientes = [e for e in textos if sesion.meta(e).get('role') == 'rotulo']
    assert len(nombres) == len(pendientes) == 4
    for nombre in nombres:
        pendiente = next(e for e in pendientes
                         if sesion.meta(e)['faldon_id'] == sesion.meta(nombre)['faldon_id'])
        caja_nombre = bbox.extents([nombre])
        caja_pendiente = bbox.extents([pendiente])
        separacion_vertical = max(caja_nombre.extmin.y - caja_pendiente.extmax.y,
                                 caja_pendiente.extmin.y - caja_nombre.extmax.y)
        assert separacion_vertical >= 0.1, (nombre.dxf.insert, pendiente.dxf.insert)
