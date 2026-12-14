# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ESCALA mantiene iguales la planta, las dimensiones y el sólido de la escalera.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_v14924_escaleras_cad import crear

plugin = integracion.plugin
reactor_on = integracion.reactor_on

@pytest.mark.parametrize('forma', ['recta', 'l', 'u'])
def test_escala_uniforme_coherente_y_deshecha_en_un_paso(plugin, reactor_on, forma):
    from core import actions
    sesion, entidad = crear(plugin)
    modulo(plugin, 'escaleras_edicion').EditarEscalera(entidad, {'stair_type': forma}).do(sesion.document)
    modelo = modulo(plugin, 'escaleras')
    antes = deepcopy(sesion.meta(entidad))
    volumen = modelo.elementos(sesion.document.doc)[0]['volume']
    sesion.history.execute(actions.scale_entities([entidad], (0, 0), 2))
    despues = sesion.meta(entidad)
    for campo in ('width', 'going', 'landing', 'gap', 'rise', 'waist'):
        assert despues[campo] == pytest.approx(antes[campo] * 2)
    assert despues['risers'] == antes['risers']
    assert despues['id'] == antes['id']
    assert despues['position'] == pytest.approx((4, 6))
    assert modelo.elementos(sesion.document.doc)[0]['volume'] == pytest.approx(volumen * 8)
    sesion.history.undo()
    assert sesion.meta(entidad) == antes
    sesion.history.redo()
    assert sesion.meta(entidad) == despues
    # La ficha normaliza el INSERT sin deshacer la escala física ya incorporada.
    puntos_antes = sorted(tuple(p) for c in modelo.elementos(sesion.document.doc)[0]['faces'] for p in c['outer'])
    sesion.history.execute(modulo(plugin, 'escaleras_edicion').EditarEscalera(entidad, {'name': 'Revisada'}))
    puntos_despues = sorted(tuple(p) for c in modelo.elementos(sesion.document.doc)[0]['faces'] for p in c['outer'])
    for a, b in zip(puntos_antes, puntos_despues, strict=True):
        assert a == pytest.approx(b, abs=1e-8)


def test_desfase_vertical_de_la_escalera_se_escala(plugin):
    from ezdxf.math import Matrix44
    sesion, entidad = crear(plugin)
    registro = sesion.meta(entidad)
    registro.update(base=4.5, level_offset=.5)
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), entidad, registro)
    entidad.transform(Matrix44.scale(2, 2, 2))
    leido = modulo(plugin, 'escaleras').leer(entidad)
    assert leido['level_offset'] == pytest.approx(1)
    assert leido['base'] == pytest.approx(5)


def test_validador_diagnostica_escalera_con_datos_invalidos(plugin):
    sesion, entidad = crear(plugin)
    registro = sesion.meta(entidad)
    registro['width'] = True
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), entidad, registro)
    avisos = modulo(plugin, 'integrity').audit(sesion.document.doc)
    assert any(p['code'] == 'datos' and entidad.dxf.handle in p['handles'] for p in avisos)


def test_escala_no_representable_se_informa_sin_exportar_un_solido_inventado(plugin):
    from ezdxf.math import Matrix44
    sesion, entidad = crear(plugin)
    sesion.history.execute(modulo(plugin, 'escaleras_edicion').EditarEscalera(entidad, {'rotation': 0}))
    entidad.transform(Matrix44.scale(2, 1, 1))
    with pytest.raises(ValueError, match='no uniforme'):
        modulo(plugin, 'escaleras').leer(entidad)
    avisos = modulo(plugin, 'integrity').audit(sesion.document.doc)
    assert any('no uniforme' in p['text'] and entidad.dxf.handle in p['handles'] for p in avisos)


@pytest.mark.parametrize('operacion,desfase', [('desplazar', 1.5), ('escalar', 1.0)])
def test_transformacion_z_con_nivel_y_desfase_es_un_solo_deshacer(
    plugin, reactor_on, operacion, desfase
):
    from core import actions
    from ezdxf.math import Matrix44
    sesion, entidad = crear(plugin)
    contexto = sesion.tool('MURO').ctx
    niveles = modulo(plugin, 'levels')
    niveles.apply(contexto, niveles.load(sesion.document))
    registro = sesion.meta(entidad)
    registro.update(base=.5, level_offset=.5)
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), entidad, registro)
    antes = deepcopy(sesion.meta(entidad))
    campos = ('insert', 'rotation', 'xscale', 'yscale', 'zscale', 'extrusion')
    atributos = {campo: deepcopy(getattr(entidad.dxf, campo)) for campo in campos}
    matriz = Matrix44.translate(0, 0, 1) if operacion == 'desplazar' else Matrix44.scale(2, 2, 2)
    sesion.history.execute(actions.TransformCommand('Transformación Z', [entidad], matriz))
    despues = deepcopy(sesion.meta(entidad))
    assert despues['level_offset'] == pytest.approx(desfase)
    assert despues['base'] == pytest.approx(desfase)
    assert entidad.dxf.insert.z == pytest.approx(0)
    sesion.history.undo()
    assert sesion.meta(entidad) == antes
    # DXF puede materializar un valor por defecto al aplicar la matriz inversa.
    # Se compara la geometría, no la ausencia/presencia de ese atributo opcional.
    for campo, valor in atributos.items():
        actual = getattr(entidad.dxf, campo)
        if not isinstance(valor, (int, float)):
            actual, valor = tuple(actual), tuple(valor)
        assert actual == pytest.approx(valor, abs=1e-9)
    sesion.history.redo()
    assert sesion.meta(entidad) == despues
    assert entidad.dxf.insert.z == pytest.approx(0)
