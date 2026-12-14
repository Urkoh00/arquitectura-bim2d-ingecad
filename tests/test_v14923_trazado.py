# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: una vista con trazos cambiados avisa, conserva notas y se reconstruye desde el modelo.
from copy import deepcopy

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin
from tests.test_v14919_guias import escenario
from tests.test_vistas_arq import _detalles


def diagnostico(sesion, ancla):
    return modulo(sesion.plugin, 'vistas_estado').estado(sesion.document.doc, sesion.meta(ancla))


def test_editar_linea_generada_invalida_vista_y_actualizar_recupera_el_modelo(plugin):
    sesion, contexto, ancla, datos = escenario(plugin)
    anterior = modulo(plugin, 'exchange').build(sesion.document.doc)
    linea = next(e for e in _detalles(sesion, datos['id'], 'visto') if e.dxftype() == 'LINE')
    original = tuple(linea.dxf.end)
    linea.dxf.end = (original[0] + .2, original[1], original[2])
    estado = diagnostico(sesion, ancla)
    assert estado['estado'] == 'obsoleta' and 'trazado' in estado['motivo']
    modulo(plugin, 'vistas_arq').actualizar(contexto)
    assert diagnostico(sesion, ancla)['estado'] == 'al día'
    assert modulo(plugin, 'exchange').build(sesion.document.doc) == anterior
    sesion.history.undo()
    assert diagnostico(sesion, ancla)['estado'] == 'obsoleta'
    sesion.history.redo()
    assert diagnostico(sesion, ancla)['estado'] == 'al día'


def test_borrado_de_un_trazo_se_detecta_pero_notas_independientes_no(plugin):
    sesion, _contexto, ancla, datos = escenario(plugin)
    nota = sesion.document.doc.modelspace().add_text('Nota independiente')
    assert diagnostico(sesion, ancla)['estado'] == 'al día'
    linea = next(e for e in _detalles(sesion, datos['id'], 'visto') if e.dxftype() == 'LINE')
    sesion.document.doc.modelspace().unlink_entity(linea)
    assert diagnostico(sesion, ancla)['estado'] == 'obsoleta' and nota.is_alive


def test_mover_grupo_de_papel_conserva_estado_y_guia_inmovil(plugin):
    from core.actions import TransformCommand
    from ezdxf.math import Matrix44

    sesion, _contexto, ancla, datos = escenario(plugin)
    guia = deepcopy(list(_detalles(sesion, datos['id'], 'guia')[0].get_points('xy')))
    grupo = list(sesion.document.doc.groups.get('ARQVISTA_' + datos['id']))
    sesion.history.execute(TransformCommand('MOVE', grupo, Matrix44.translate(12.345, -6.789, 0)))
    assert diagnostico(sesion, ancla)['estado'] == 'al día'
    assert list(_detalles(sesion, datos['id'], 'guia')[0].get_points('xy')) == guia
    sesion.history.undo()
    assert diagnostico(sesion, ancla)['estado'] == 'al día'


def test_color_no_modifica_geometria_y_reapertura_conserva_comprobacion(plugin, tmp_path):
    from core.document import Document

    sesion, _contexto, ancla, datos = escenario(plugin)
    linea = next(e for e in _detalles(sesion, datos['id'], 'visto') if e.dxftype() == 'LINE')
    linea.dxf.color = 3
    assert diagnostico(sesion, ancla)['estado'] == 'al día'
    archivo = tmp_path / 'vista_verificada.dxf'
    sesion.document.save_as(archivo)
    reabierto = Document.load(archivo)
    ancla, datos = modulo(plugin, 'vistas_arq').vistas(reabierto.doc)[0]
    assert modulo(plugin, 'vistas_estado').estado(reabierto.doc, datos)['estado'] == 'al día'


@pytest.mark.parametrize('papel', ['corte', 'relleno', 'titulo'])
def test_contorno_relleno_y_texto_modificados_se_detectan_y_se_deshacen(plugin, papel):
    from core.actions import TransformCommand
    from ezdxf.math import Matrix44

    sesion, _contexto, ancla, datos = escenario(plugin)
    pieza = _detalles(sesion, datos['id'], papel)[0]
    sesion.history.execute(TransformCommand('MOVE', [pieza], Matrix44.translate(.2, 0, 0)))
    assert diagnostico(sesion, ancla)['estado'] == 'obsoleta'
    sesion.history.undo()
    assert diagnostico(sesion, ancla)['estado'] == 'al día'
    sesion.history.redo()
    assert diagnostico(sesion, ancla)['estado'] == 'obsoleta'


def test_trazo_alterado_no_permite_editar_la_fuente_desde_su_proyeccion(plugin):
    from tests.test_v14921_origenes import escenario as alzado
    from tests.test_v14921_modelo import pieza

    sesion, contexto, ancla, puerta = alzado(plugin)
    detalle = pieza(sesion, ancla, puerta)
    extremo = detalle.dxf.end
    detalle.dxf.end = (extremo.x + .5, extremo.y, extremo.z)
    historial = sesion.history.depth
    with pytest.raises(ValueError, match='Actualice'):
        modulo(plugin, 'vistas_modelo').contexto_para(contexto, detalle)
    assert sesion.history.depth == historial
