# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta los supuestos fallos de perspectiva, paleta y capas sin asumirlos ciertos.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session


@pytest.mark.parametrize('texto', ['1e-300', '-1', 'nan', 'inf', 'texto'])
def test_perspectiva_invalida_no_acepta_la_insercion(plugin, texto):
    sesion = Session(plugin)
    herramienta = sesion.tool('PERSPECTIVAARQ')
    herramienta.on_point((-10, -10))
    herramienta.on_point((0, 0))
    herramienta.on_option('Marco')
    herramienta.on_option(texto)
    assert herramienta.esperando == 'Marco'
    puntos = deepcopy(herramienta.puntos)
    herramienta.on_point((20, 0))
    assert herramienta.puntos == puntos
    assert any('pregunta pendiente' in mensaje for mensaje in sesion.out)
    herramienta.on_option('10')
    assert herramienta.esperando is None
    assert herramienta.datos is not None


def test_paleta_no_divide_un_muro_con_extremos_coincidentes(plugin):
    from tests.test_usabilidad1_agarres import escenario
    sesion, contexto, muro, _ = escenario(plugin)
    registro = sesion.meta(muro)
    registro['b'] = list(registro['a'])
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), muro, registro)
    profundidad = sesion.history.depth
    assert modulo(plugin, 'paleta_arq').aplicar(contexto, [muro], 'longitud', 5) is False
    assert sesion.history.depth == profundidad
    assert sesion.meta(muro) == registro
    assert any('sin modificar' in mensaje for mensaje in sesion.out)


def test_capa_ausente_lanza_el_valueerror_que_ya_se_captura():
    import ezdxf
    dibujo = ezdxf.new()
    with pytest.raises(ValueError):
        dibujo.layers.get('ARQ-CAPA-QUE-NO-EXISTE')


plugin = integracion.plugin
