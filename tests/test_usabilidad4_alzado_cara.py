# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: alzado por cara real, acotado y vinculado sin duplicar la geometría del modelo.
from copy import deepcopy
import math

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session
from tests.test_vistas_arq import _anclas, _detalles

plugin = integracion.plugin


def caso(plugin, referencia='eje', giro=0):
    sesion = Session(plugin)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document.doc)
    catalogo['levels'].append({'id': 'alta', 'name': 'Alta', 'elevation': 3.0})
    sesion.history.execute(niveles.StoreCatalog(catalogo))
    t = sesion.tool('MURO')
    t.reference = referencia
    t.thickness = 0.3
    t.height = 6
    angulo = math.radians(giro)
    t.on_point((0, 0))
    t.on_point((6 * math.cos(angulo), 6 * math.sin(angulo)))
    t.on_enter()
    muro, = sesion.walls().values()
    registro = sesion.meta(muro)
    spec, = modulo(plugin, 'geom.junctions').walls_from_records([(registro['id'], registro)])
    return sesion, muro, spec


def cara(sesion, spec, lado='hi'):
    for entidad in sesion.document.doc.modelspace():
        datos = sesion.meta(entidad) or {}
        if entidad.dxftype() != 'LINE' or datos.get('kind') != 'junction_edge':
            continue
        puntos = (spec.local(entidad.dxf.start), spec.local(entidad.dxf.end))
        if all(abs(p[1] - getattr(spec, lado)) < 1e-6 for p in puntos):
            return entidad
    raise AssertionError('No se encuentra la cara longitudinal del modelo')


def propuesta(sesion, spec, lado='hi'):
    api = modulo(sesion.plugin, 'vistas_cara')
    return api.desde_cara(sesion.document.doc, cara(sesion, spec, lado), spec.point(3, spec.hi))


@pytest.mark.parametrize('referencia', ['eje', 'izquierda', 'derecha'])
@pytest.mark.parametrize('lado', ['lo', 'hi'])
@pytest.mark.parametrize('giro', [0, 30])
def test_cara_real_define_camara_y_planta_sin_medir_desde_el_eje(plugin, referencia, lado, giro):
    s, muro, spec = caso(plugin, referencia, giro)
    antes = modulo(plugin, 'exchange').build(s.document.doc)
    datos = propuesta(s, spec, lado)
    cam = modulo(plugin, 'vistas_estado').camara(datos)
    assert datos['guia_cara']['wall_id'] == s.meta(muro)['id']
    assert datos['guia_cara']['side'] == lado
    assert datos['cota_minima'] == 0 and datos['cota_maxima'] == 3
    assert cam.largo == pytest.approx(6)
    assert cam.local((*spec.point(3, getattr(spec, lado)), 1))[2] == pytest.approx(2)
    assert cam.profundidad == pytest.approx(2.3)
    assert datos['recorte_cercano'] == 0
    assert modulo(plugin, 'exchange').build(s.document.doc) == antes


def crear(s, spec, nombre='cara'):
    datos = dict(propuesta(s, spec), tipo='alzado', nombre=nombre, insert=[20, 0])
    return modulo(s.plugin, 'vistas_arq').generar(s.tool('ALZADOARQ').ctx, datos).ancla


def test_alzado_no_muestra_otra_planta_y_deshace_completo(plugin):
    s, muro, spec = caso(plugin)
    historial = s.history.depth
    ancla = crear(s, spec)
    datos = s.meta(ancla)
    assert datos['guia_cara']['wall_id'] == s.meta(muro)['id']
    assert s.history.depth == historial + 1
    puntos = [p for e in _detalles(s, datos['id'], 'visto') for p in (e.dxf.start, e.dxf.end)]
    assert puntos and max(p.y for p in puntos) == pytest.approx(3)
    assert modulo(plugin, 'vistas_estado').estado(s.document.doc, datos)['estado'] == 'al día'
    s.history.undo()
    assert not _anclas(s) and not _detalles(s)
    s.history.redo()
    assert s.meta(ancla) == datos


def test_cambio_de_nivel_actualiza_la_misma_vista_y_conserva_anotaciones(plugin):
    s, muro, spec = caso(plugin)
    ancla = crear(s, spec)
    antes = deepcopy(s.meta(ancla))
    manual = s.document.doc.modelspace().add_text('Nota manual', dxfattribs={'insert': (21, -1)})
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(s.document.doc)
    catalogo['levels'][1]['elevation'] = 3.5
    s.history.execute(niveles.StoreCatalog(catalogo))
    assert modulo(plugin, 'vistas_estado').estado(s.document.doc, antes)['estado'] == 'obsoleta'
    profundidad = s.history.depth
    modulo(plugin, 'vistas_arq').actualizar(s.tool('ALZADOARQ').ctx)
    despues = s.meta(ancla)
    assert despues['cota_maxima'] == 3.5 and despues['id'] == antes['id']
    assert s.history.depth == profundidad + 1
    assert manual.is_alive and manual in s.document.doc.modelspace()
    s.history.undo()
    assert s.meta(ancla) == antes
    s.history.redo()
    assert s.meta(ancla) == despues


def test_muro_borrado_no_reasigna_y_actualizacion_es_atomica(plugin):
    s, muro, spec = caso(plugin)
    ancla = crear(s, spec)
    antes = deepcopy(s.meta(ancla))
    detalles = [e.dxf.handle for e in _detalles(s)]
    s.document.doc.modelspace().unlink_entity(muro)
    diagnostico = modulo(plugin, 'vistas_estado').estado(s.document.doc, antes)
    assert diagnostico['estado'] == 'obsoleta' and 'muro' in diagnostico['motivo'].lower()
    with pytest.raises(ValueError, match='[Mm]uro'):
        modulo(plugin, 'vistas_arq').actualizar(s.tool('ALZADOARQ').ctx)
    assert s.meta(ancla) == antes
    assert [e.dxf.handle for e in _detalles(s)] == detalles


def test_camara_recorta_delante_detras_y_cotas_sin_cambiar_alzado_libre(plugin):
    G = modulo(plugin, 'geom.vistas')
    lib = G.Camara((0, 0), (6, 0), (0, 1), seccion=False, profundidad=3)
    assert lib.planos() == [(0, 0.0, 1), (0, 6.0, -1), (2, 3.0, -1)]
    acotada = G.Camara((0, 0), (6, 0), (0, 1), seccion=False, profundidad=3,
                      cercano=0, cota_minima=3, cota_maxima=6)
    assert set(acotada.planos()) == set(lib.planos() + [(2, 0, 1), (1, 3, 1), (1, 6, -1)])
    for opciones in ({'cercano': float('nan')}, {'cota_minima': 6, 'cota_maxima': 3},
                     {'cercano': 4, 'profundidad': 3}):
        with pytest.raises(ValueError):
            G.Camara((0, 0), (6, 0), (0, 1), **opciones)


def test_rechaza_eje_testa_cara_ambigua_y_otro_nivel(plugin):
    s, muro, spec = caso(plugin)
    api = modulo(plugin, 'vistas_cara')
    with pytest.raises(ValueError):
        api.desde_cara(s.document.doc, muro, (3, 0))
    testa = s.document.doc.modelspace().add_line(spec.point(0, spec.lo), spec.point(0, spec.hi))
    arch = modulo(plugin, 'architectural')
    arch._xdata(s.document.doc.modelspace(), testa,
                {'kind': 'junction_edge', 'wall_ids': [s.meta(muro)['id']]})
    with pytest.raises(ValueError, match='longitudinal'):
        api.desde_cara(s.document.doc, testa, (0, 0))
    elegida = cara(s, spec)
    arch._xdata(s.document.doc.modelspace(), elegida,
                {'kind': 'junction_edge', 'wall_ids': [s.meta(muro)['id'], 'otro']})
    with pytest.raises(ValueError, match='único'):
        api.desde_cara(s.document.doc, elegida, (3, spec.hi))
    datos = propuesta(s, spec, 'lo')
    catalogo = modulo(plugin, 'levels').load(s.document.doc)
    catalogo['levels'].append({'id': 'azotea', 'name': 'Azotea', 'elevation': 8})
    catalogo['active'] = 'azotea'
    s.history.execute(modulo(plugin, 'levels').StoreCatalog(catalogo))
    with pytest.raises(ValueError, match='planta'):
        api.desde_cara(s.document.doc, cara(s, spec, 'lo'), (3, spec.lo))
    assert datos['guia_cara']['level_id'] != 'azotea'


@pytest.mark.parametrize('orden', ['ALZADOARQ', '-ALZADOARQ'])
def test_orden_cara_previsualiza_sin_entidades_y_cancela_o_inserta(plugin, orden):
    s, muro, spec = caso(plugin)
    elegida = cara(s, spec)
    s.services.pick_entity = lambda _punto: elegida
    t = s.tool(orden)
    assert t.on_option('Cara')
    assert t.on_option('Alcance')
    assert t.on_option('1,5')
    cantidad = len(list(s.document.doc.modelspace()))
    profundidad = s.history.depth
    t.on_point(spec.point(3, spec.hi))
    segmentos = t.preview_segments((20, 0))
    assert segmentos
    assert len(list(s.document.doc.modelspace())) == cantidad and s.history.depth == profundidad
    # El ratón solo desplaza la proyección ya calculada, no reconstruye el contrato.
    movidos = t.preview_segments((21, 2))
    assert movidos[0][0] == pytest.approx((segmentos[0][0][0] + 1, segmentos[0][0][1] + 2))
    t.on_enter()
    assert not _anclas(s)
    t = s.tool(orden)
    t.on_option('Cara')
    t.on_point(spec.point(3, spec.hi))
    t.on_point((20, 0))
    assert len(_anclas(s)) == 1


def test_alcance_incluye_mueble_real_y_excluye_lo_que_hay_delante_y_detras(plugin):
    s, muro, spec = caso(plugin)
    muebles = modulo(plugin, 'muebles')
    definicion = modulo(plugin, 'muebles_catalogo').definicion('modulo_bajo')
    visibles = muebles.insertar(s.tool('ALZADOARQ').ctx, (1, .2), definicion).entity
    delante = muebles.insertar(s.tool('ALZADOARQ').ctx, (3, 4), definicion).entity
    detras = muebles.insertar(s.tool('ALZADOARQ').ctx, (4, -2), definicion).entity
    ancla = crear(s, spec)
    ids = s.meta(ancla)['scope']['element_ids']
    assert s.meta(visibles)['id'] in ids
    assert s.meta(delante)['id'] not in ids and s.meta(detras)['id'] not in ids
    assert _detalles(s, s.meta(ancla)['id'], 'visto')


def test_camara_sigue_mismo_muro_y_planta_aunque_cambie_la_activa(plugin):
    s, muro, spec = caso(plugin)
    ancla = crear(s, spec)
    antes = deepcopy(s.meta(ancla))
    arch = modulo(plugin, 'architectural')
    nuevo = dict(s.meta(muro), a=[1, 1], b=[7, 1])
    arch._xdata(s.document.doc.modelspace(), muro, nuevo)
    # La vista consume la fuente y el contrato actuales; no las líneas antiguas.
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(s.document.doc)
    catalogo['active'] = 'alta'
    s.history.execute(niveles.StoreCatalog(catalogo))
    modulo(plugin, 'vistas_arq').actualizar(s.tool('ALZADOARQ').ctx)
    actual = s.meta(ancla)
    assert actual['guia_cara'] == antes['guia_cara']
    assert actual['p'] == pytest.approx([antes['p'][0] + 1, antes['p'][1] + 1])
    assert actual['cota_minima'] == 0


def test_previsualizar_no_reconstruye_y_alcance_invalido_no_modifica(plugin, monkeypatch):
    s, muro, spec = caso(plugin)
    elegida = cara(s, spec)
    s.services.pick_entity = lambda _punto: elegida
    t = s.tool('ALZADOARQ')
    t.on_option('Cara')
    t.on_point(spec.point(3, spec.hi))
    assert t.overlay((20, 0))['chosen']
    ex = modulo(plugin, 'exchange')
    def prohibido(_dibujo):
        raise AssertionError('No se debe construir el contrato al mover el ratón')
    monkeypatch.setattr(ex, 'build', prohibido)
    for i in range(10):
        assert t.preview_segments((20 + i, 0)) and t.overlay((20 + i, 0))
    t.on_option('Alcance')
    assert t.on_option('nan') and t.esperando == 'alcance_cara'
    t.on_enter()
    assert not _anclas(s)


def test_ficha_informa_guia_sin_otra_logica_de_edicion(plugin):
    s, muro, spec = caso(plugin)
    ancla = crear(s, spec)
    campos, valores, informacion = modulo(plugin, 'vistas_ficha').campos(
        s.tool('ALZADOARQ').ctx, ancla)
    assert informacion['modo'] == 'Por cara de muro'
    assert informacion['muro'] == s.meta(muro)['id']
    assert informacion['planta'] == 'Planta baja' and informacion['alcance'] == '2 m'
    assert valores['accion'] == 'conservar'
    assert campos[0].clave == 'accion'
    assert any(campo.clave == 'distancia' for campo in campos)


def test_planta_borrada_rechaza_guia_sin_cambiar_el_modelo(plugin):
    s, muro, spec = caso(plugin)
    datos = propuesta(s, spec)
    datos['guia_cara']['level_id'] = 'nivel-borrado'
    antes = modulo(plugin, 'exchange').build(s.document.doc)
    with pytest.raises(ValueError, match='planta'):
        modulo(plugin, 'vistas_cara').resolver(s.document.doc, datos)
    assert modulo(plugin, 'exchange').build(s.document.doc) == antes


@pytest.mark.parametrize('danado', ['sin-guia', {'distancia': None}])
def test_ficha_guia_danada_muestra_aviso_sin_interpretar_sus_campos(plugin, danado):
    s, muro, spec = caso(plugin)
    ancla = crear(s, spec)
    datos = s.meta(ancla)
    if isinstance(danado, dict):
        datos['guia_cara'].update(danado)
    else:
        datos['guia_cara'] = danado
    modulo(plugin, 'architectural')._xdata(s.document.doc.modelspace(), ancla, datos)
    profundidad = s.history.depth
    _campos, valores, informacion = modulo(plugin, 'vistas_ficha').campos(
        s.tool('ALZADOARQ').ctx, ancla)
    assert informacion['estado'] == 'obsoleta' and informacion['motivo']
    assert 'alcance' not in informacion
    assert valores == {'accion': 'conservar'} and s.history.depth == profundidad
    assert s.meta(ancla) == datos


@pytest.mark.parametrize('clave, valor', [('distancia', None), ('distancia', True),
                                        ('distancia', {}), ('distancia', 'dato'),
                                        ('wall_id', [])])
def test_actualizar_guia_danada_rechaza_con_valor_y_sin_perder_detalles(plugin, clave, valor):
    s, muro, spec = caso(plugin)
    ancla = crear(s, spec)
    datos = s.meta(ancla)
    datos['guia_cara'][clave] = valor
    modulo(plugin, 'architectural')._xdata(s.document.doc.modelspace(), ancla, datos)
    detalles = [e.dxf.handle for e in _detalles(s)]
    profundidad = s.history.depth
    with pytest.raises(ValueError):
        modulo(plugin, 'vistas_arq').actualizar(s.tool('ALZADOARQ').ctx)
    assert s.history.depth == profundidad
    assert [e.dxf.handle for e in _detalles(s)] == detalles
    assert s.meta(ancla) == datos


@pytest.mark.parametrize('nombre', ['Cara', 'Linea', 'Alcance'])
def test_respuesta_del_nombre_no_se_interpreta_como_otra_opcion(plugin, nombre):
    s, muro, spec = caso(plugin)
    t = s.tool('ALZADOARQ')
    assert t.on_option('Cara')
    assert t.on_option('Nombre')
    assert t.on_option(nombre)
    assert t.nombre == nombre and t.esperando is None
    assert t.por_cara and t.guia is None
    assert not _anclas(s)
