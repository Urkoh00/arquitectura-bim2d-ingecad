# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cada creación debe revertir incluso la entidad que su fábrica no devuelve.
import pytest

from tests import recorridos_planos2d as recorridos
from tests.aceptacion_planos2d import cargar_perfil, estado

SPEC = cargar_perfil()
CREADORES = (
    'MURO', 'MUROCURVO', 'MUROPARALELO', 'PILAR', 'CARPINTERIA', 'PUERTAARQ',
    'VENTANAARQ', 'HUECOARQ', 'ARMARIOBIM', 'FORJADO', 'CUBIERTAARQ', 'RECINTO',
    'PARTICIONVIRTUAL', 'DEFENSA', 'LINEASAMURO', 'EJES', 'REJILLA',
    'PILARESENEJES', 'MEMORIACARP', 'SUPERFICIES', 'SECCIONARQ', 'ALZADOARQ',
    'COTAMUROS', 'HUECOFORJADO',
)


class FalloInyectado(RuntimeError):
    pass


def inyectar(monkeypatch, sesion, posicion):
    espacio = sesion.document.doc.modelspace()
    contador = [0]

    def envolver(original):
        def crear(*argumentos, **opciones):
            entidad = original(*argumentos, **opciones)
            contador[0] += 1
            if contador[0] == posicion:
                # La excepción ocurre después de mutar el dibujo, antes del return.
                raise FalloInyectado('Fallo durante la creación')
            return entidad
        return crear

    for nombre in ('add_line', 'add_lwpolyline', 'add_circle', 'add_arc', 'add_hatch',
                   'add_text', 'add_mtext', 'add_point', 'add_blockref', 'add_polyline3d',
                   'add_aligned_dim', 'add_linear_dim'):
        monkeypatch.setattr(espacio, nombre, envolver(getattr(espacio, nombre)))
    return contador


@pytest.mark.parametrize('nombre', CREADORES)
@pytest.mark.parametrize('posicion', (1, 3))
def test_creador_revierte_fallo_parcial(nombre, posicion, monkeypatch):
    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    sesion = recorridos.preparar(SPEC, nombre)
    antes = estado(sesion)
    profundidad = sesion.history.depth
    contador = inyectar(monkeypatch, sesion, posicion)
    try:
        recorridos.ejecutar(sesion, nombre, monkeypatch)
    except FalloInyectado:
        pass
    assert contador[0] >= posicion, (nombre, contador, sesion.salida)
    assert sesion.history.depth in (profundidad, profundidad + 1)
    if sesion.history.depth == profundidad + 1:
        sesion.history.undo()
    assert estado(sesion) == antes
