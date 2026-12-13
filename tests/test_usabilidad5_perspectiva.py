# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: perspectiva central analítica, ocultación, cámara persistente y una sola transacción.
from copy import deepcopy
import math

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_vistas_arq import casa, _anclas, _detalles
from tests.test_vistas_geometria import caja, muro_con_ventana

plugin = integracion.plugin


def camara(plugin, **opciones):
    api = modulo(plugin, 'geom.perspectiva')
    return api.Camara((0, 0, 1), (0, 10, 1), **opciones)


def test_proyeccion_central_analitica_reduce_a_la_mitad_con_doble_distancia(plugin):
    cam = camara(plugin)
    a = cam.proyectar((1, 5, 2))
    b = cam.proyectar((1, 10, 2))
    focal = 5 / math.tan(math.radians(30))
    assert a[:2] == pytest.approx((5 + focal / 5, 3.75 + focal / 5))
    assert b[0] - 5 == pytest.approx((a[0] - 5) / 2)
    assert b[1] - 3.75 == pytest.approx((a[1] - 3.75) / 2)
    assert a[2] < b[2]


def test_camara_inclinada_centra_objetivo_y_conserva_orientacion(plugin):
    C = modulo(plugin, 'geom.perspectiva').Camara
    cam = C((-8, -8, 6), (0, 0, 1))
    assert cam.proyectar((0, 0, 1))[:2] == pytest.approx((5, 3.75))
    assert cam.proyectar((0, 0, 2))[1] > 3.75
    resultado = cam.vista([caja('cubo', -1, -1, 0, 1, 1, 2)])
    assert resultado['vistos'] and not resultado['cortes']
    # Tres caras visibles: nueve aristas de un cubo aislado.
    assert len(resultado['vistos']) == 9


def test_oculta_caja_posterior_sin_mutar_caras_ni_identidades(plugin):
    cam = camara(plugin)
    delante = caja('delante', -1, 4, 0, 1, 5, 2)
    detras = caja('detras', -.5, 7, .5, .5, 8, 1.5)
    antes = deepcopy([delante, detras])
    resultado = cam.vista([delante, detras])
    assert resultado['vistos'] and {i for _a, _b, i in resultado['vistos']} == {'delante'}
    assert [delante, detras] == antes


def test_ventana_real_deja_ver_el_objeto_detras(plugin):
    cam = camara(plugin)
    muro = muro_con_ventana('muro', -3, 3, 4, 4.3, 3, -1, 1, .5, 2.5)
    tras = caja('mueble', -.4, 6, .8, .4, 6.3, 1.5, 'IfcBuildingElementProxy')
    resultado = cam.vista([muro, tras])
    assert 'mueble' in {i for _a, _b, i in resultado['vistos']}


def test_recorta_antes_de_dividir_y_descarta_detras_fuera_y_lejos(plugin):
    cam = camara(plugin, alcance=20)
    elementos = [caja('cruza', -.01, -.2, .99, .01, .2, 1.01),
                 caja('detras', -1, -5, 0, 1, -4, 2),
                 caja('lejos', -1, 25, 0, 1, 26, 2),
                 caja('lateral', 50, 5, 0, 51, 6, 2)]
    resultado = cam.vista(elementos)
    assert {i for _a, _b, i in resultado['vistos']} <= {'cruza'}
    assert cam.contiene(elementos[0]) and not any(cam.contiene(e) for e in elementos[1:])
    for a, b, _i in resultado['vistos']:
        for x, y in (a, b):
            assert math.isfinite(x) and math.isfinite(y)
            assert -1e-6 <= x <= 10 + 1e-6 and -1e-6 <= y <= 7.5 + 1e-6


@pytest.mark.parametrize('parametros', [
    {'ojo': (0, 0, 0), 'objetivo': (0, 0, 0)},
    {'ojo': (0, 0, 0), 'objetivo': (0, 0, 1)},
    {'ojo': (float('nan'), 0, 0), 'objetivo': (0, 1, 0)},
    {'angulo': 0}, {'angulo': 180}, {'angulo': True},
    {'ancho': 0}, {'alto': float('inf')}, {'cercano': 0}, {'alcance': .01},
])
def test_camara_invalida_se_rechaza_expresamente(plugin, parametros):
    C = modulo(plugin, 'geom.perspectiva').Camara
    datos = dict(ojo=(0, 0, 1), objetivo=(0, 10, 1))
    datos.update(parametros)
    with pytest.raises(ValueError):
        C(**datos)


def definir(s, **opciones):
    return modulo(s.plugin, 'perspectiva_modelo').definir(
        s.document.doc, (-8, -8), (3, 2), **opciones)


def crear(s):
    datos = dict(definir(s), nombre='Casa', insert=[20, 0])
    return modulo(s.plugin, 'vistas_arq').generar(s.tool('ALZADOARQ').ctx, datos).ancla


def test_crea_vista_sin_escala_ni_cotas_con_contrato_identico_y_deshace(plugin):
    s = casa(plugin)
    modelo = modulo(plugin, 'exchange').build(s.document.doc)
    profundidad = s.history.depth
    ancla = crear(s)
    datos = s.meta(ancla)
    assert datos['tipo'] == 'perspectiva'
    assert s.history.depth == profundidad + 1
    assert _detalles(s, datos['id'], 'visto') and _detalles(s, datos['id'], 'marco')
    assert not _detalles(s, datos['id'], 'nivel') and not _detalles(s, datos['id'], 'tierra')
    assert 'SIN ESCALA' in _detalles(s, datos['id'], 'titulo')[0].dxf.text
    assert modulo(plugin, 'exchange').build(s.document.doc) == modelo
    assert modulo(plugin, 'vistas_estado').estado(s.document.doc, datos)['estado'] == 'al día'
    s.history.undo()
    assert not _anclas(s)
    s.history.redo()
    assert s.meta(ancla) == datos


def test_actualizar_perspectiva_conserva_nota_identidad_y_un_deshacer(plugin):
    s = casa(plugin)
    ancla = crear(s)
    antes = deepcopy(s.meta(ancla))
    nota = s.document.doc.modelspace().add_text('Nota independiente')
    muro = next(iter(s.walls().values()))
    s.history.execute(modulo(plugin, 'architectural_v10').edit_wall(muro, height=4))
    assert modulo(plugin, 'vistas_estado').estado(s.document.doc, antes)['estado'] == 'obsoleta'
    profundidad = s.history.depth
    modulo(plugin, 'vistas_arq').actualizar(s.tool('ALZADOARQ').ctx)
    despues = deepcopy(s.meta(ancla))
    assert despues['id'] == antes['id']
    assert despues['input_fingerprint'] != antes['input_fingerprint']
    assert nota.is_alive and s.history.depth == profundidad + 1
    s.history.undo()
    assert s.meta(ancla) == antes and nota.is_alive
    s.history.redo()
    assert s.meta(ancla) == despues


def test_nivel_fija_alturas_camara_y_borrado_rechaza_sin_perder_vista(plugin):
    s = casa(plugin)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(s.document.doc)
    s.history.execute(niveles.StoreCatalog(catalogo))
    ancla = crear(s)
    antes = deepcopy(s.meta(ancla))
    catalogo['levels'][0]['elevation'] = 1
    s.history.execute(niveles.StoreCatalog(catalogo))
    assert modulo(plugin, 'vistas_estado').estado(s.document.doc, antes)['estado'] == 'obsoleta'
    modulo(plugin, 'vistas_arq').actualizar(s.tool('ALZADOARQ').ctx)
    assert s.meta(ancla)['perspectiva']['base'] == 1
    danado = deepcopy(s.meta(ancla))
    danado['perspectiva']['level_id'] = 'borrado'
    modulo(plugin, 'architectural')._xdata(s.document.doc.modelspace(), ancla, danado)
    profundidad = s.history.depth
    detalles = [e.dxf.handle for e in _detalles(s)]
    with pytest.raises(ValueError, match='planta'):
        modulo(plugin, 'vistas_arq').actualizar(s.tool('ALZADOARQ').ctx)
    assert [e.dxf.handle for e in _detalles(s)] == detalles and s.history.depth == profundidad
    informacion = modulo(plugin, 'vistas_ficha').campos(s.tool('ALZADOARQ').ctx, ancla)[2]
    assert informacion['motivo']


@pytest.mark.parametrize('orden', ['PERSPECTIVAARQ', '-PERSPECTIVAARQ'])
def test_herramienta_comparte_motor_previsualiza_sin_reconstruir_y_cancela(
        plugin, monkeypatch, orden):
    s = casa(plugin)
    t = s.tool(orden)
    t.on_option('Nombre')
    t.on_option('Alcance')
    assert t.nombre == 'Alcance'
    t.on_option('Ojo')
    t.on_option('6')
    t.on_point((-8, -8))
    cantidad = len(list(s.document.doc.modelspace()))
    profundidad = s.history.depth
    t.on_point((3, 2))
    assert t.preview_segments((20, 0)) and t.overlay((20, 0))['chosen']
    assert len(list(s.document.doc.modelspace())) == cantidad and s.history.depth == profundidad
    def prohibido(_dibujo):
        raise AssertionError('No reconstruir durante el movimiento del ratón')
    monkeypatch.setattr(modulo(plugin, 'exchange'), 'build', prohibido)
    assert t.preview_segments((21, 1))
    t.on_enter()
    assert not _anclas(s)


@pytest.mark.parametrize('orden', ['PERSPECTIVAARQ', '-PERSPECTIVAARQ'])
def test_tres_puntos_crean_perspectiva_y_rechazo_de_parametros_sin_historial(plugin, orden):
    s = casa(plugin)
    t = s.tool(orden)
    antes = s.history.depth
    t.on_option('Angulo')
    t.on_option('nan')
    assert t.esperando == 'Angulo' and s.history.depth == antes
    t.on_option('60')
    for punto in ((-8, -8), (3, 2), (20, 0)):
        t.on_point(punto)
    assert _anclas(s)[0][1]['tipo'] == 'perspectiva'
    assert s.history.depth == antes + 1


def test_lectura_repetida_no_deriva_encuadre_y_excluye_elementos_fuera(plugin):
    s = casa(plugin)
    ancla = crear(s)
    datos = deepcopy(s.meta(ancla))
    estado = modulo(plugin, 'vistas_estado')
    for _i in range(10):
        assert estado.estado(s.document.doc, datos)['estado'] == 'al día'
        assert s.meta(ancla) == datos
    cambio = modulo(plugin, 'architectural_v10').create_wall((-100, -100), (-101, -100), .2)
    s.history.execute(cambio)
    assert estado.estado(s.document.doc, datos)['estado'] == 'al día'


@pytest.mark.parametrize('danado', [None, {'angulo': True}, {'objetivo_xy': ['x', 2]},
                                   {'altura_ojo': None}, {'level_id': []}])
def test_camara_danada_muestra_aviso_y_rechaza_sin_perder_lineas(plugin, danado):
    s = casa(plugin)
    ancla = crear(s)
    datos = s.meta(ancla)
    if danado is None:
        datos['perspectiva'] = None
    else:
        datos['perspectiva'].update(danado)
    modulo(plugin, 'architectural')._xdata(s.document.doc.modelspace(), ancla, datos)
    detalles = [e.dxf.handle for e in _detalles(s)]
    profundidad = s.history.depth
    with pytest.raises(ValueError):
        modulo(plugin, 'vistas_arq').actualizar(s.tool('ALZADOARQ').ctx)
    assert s.history.depth == profundidad and [e.dxf.handle for e in _detalles(s)] == detalles
    informacion = modulo(plugin, 'vistas_ficha').campos(s.tool('ALZADOARQ').ctx, ancla)[2]
    assert informacion['motivo'] and 'ojo' not in informacion


def test_actualizar_mezcla_ortogonal_y_perspectiva_en_un_deshacer(plugin):
    from tests.test_r32_vistas_estado import crear_vista
    s = casa(plugin)
    perspectiva = crear(s)
    seccion = crear_vista(s)
    antiguas = [deepcopy(s.meta(e)) for e in (perspectiva, seccion)]
    muro = next(iter(s.walls().values()))
    s.history.execute(modulo(plugin, 'architectural_v10').edit_wall(muro, height=4))
    profundidad = s.history.depth
    modulo(plugin, 'vistas_arq').actualizar(s.tool('ALZADOARQ').ctx)
    nuevas = [deepcopy(s.meta(e)) for e in (perspectiva, seccion)]
    assert nuevas != antiguas and s.history.depth == profundidad + 1
    s.history.undo()
    assert [s.meta(e) for e in (perspectiva, seccion)] == antiguas
    s.history.redo()
    assert [s.meta(e) for e in (perspectiva, seccion)] == nuevas


def test_fallo_al_dibujar_marco_restaura_modelo_capas_e_historial(plugin, monkeypatch):
    s = casa(plugin)
    antes = [(e.dxf.handle, deepcopy(s.meta(e))) for e in s.document.doc.modelspace()]
    capas = [(c.dxf.name, c.dxf.color) for c in s.document.doc.layers]
    profundidad = s.history.depth
    def fallar(*_args):
        raise ValueError('fallo sintético en marco')
    monkeypatch.setattr(modulo(plugin, 'vistas_arq').VistaArq, '_encuadre', fallar)
    with pytest.raises(ValueError, match='sintético'):
        crear(s)
    assert [(e.dxf.handle, s.meta(e)) for e in s.document.doc.modelspace()] == antes
    assert [(c.dxf.name, c.dxf.color) for c in s.document.doc.layers] == capas
    assert s.history.depth == profundidad


def test_rechaza_dos_definiciones_de_camara_y_puntos_no_finitos(plugin):
    s = casa(plugin)
    api = modulo(plugin, 'perspectiva_modelo')
    datos = definir(s)
    datos['guia_cara'] = None
    with pytest.raises(ValueError, match='guía'):
        api.resolver(s.document.doc, datos)
    with pytest.raises(ValueError):
        api.definir(s.document.doc, (-1e308, 0), (1e308, 2))


def test_ficha_informa_camara_sin_escala_y_medidas_desde_planta(plugin):
    s = casa(plugin)
    ancla = crear(s)
    campos, valores, informacion = modulo(plugin, 'vistas_ficha').campos(
        s.tool('ALZADOARQ').ctx, ancla)
    assert 'sin escala' in informacion['modo']
    assert informacion['ojo'] == '1.6 m sobre el suelo' and informacion['angulo'] == '60°'
    assert campos[0].clave == 'accion' and valores['accion'] == 'conservar'
    assert any(campo.clave == 'altura_ojo' for campo in campos)
