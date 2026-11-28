# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fallos parciales al generar estructura, pluviales y sus cuadros sintéticos.
import pytest

from tests import test_r30_cubiertas_cad as techos
from tests import test_r34_estructura_fichas as fichas
from tests.aceptacion_planos2d import estado
from tests.test_r44_atomicidad import FalloInyectado, inyectar

plugin = techos.plugin
qapp = fichas.qapp


@pytest.mark.parametrize('orden', ('ESTRUCTURACUBIERTA', 'PLUVIALCUBIERTA'))
@pytest.mark.parametrize('accion', ('generar', 'cuadro'))
@pytest.mark.parametrize('posicion', (1, 3))
def test_derivados_y_cuadros_revierten_piezas_no_devueltas(
    plugin, qapp, monkeypatch, orden, accion, posicion
):
    monkeypatch.setenv('ARQ_PERFIL', 'bim')
    sesion, techo = techos.crear_caso(plugin, numero=1)
    if accion == 'cuadro':
        inicial = sesion.tool('-' + orden)
        inicial.on_selection([techo])
        fichas.responder(inicial)
    sesion.salida = sesion.out
    antes = estado(sesion)
    profundidad = sesion.history.depth
    contador = inyectar(monkeypatch, sesion, posicion)
    try:
        herramienta = sesion.tool('-' + orden)
        herramienta.on_selection([techo])
        fichas.responder(herramienta, {
            'action': 'Cuadro en planta' if accion == 'cuadro' else 'Generar / actualizar',
        })
        if accion == 'cuadro':
            herramienta.on_point((12, 5))
    except FalloInyectado:
        pass
    assert contador[0] >= posicion
    assert sesion.history.depth == profundidad
    assert estado(sesion) == antes
