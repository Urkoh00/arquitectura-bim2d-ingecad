# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los alzados interiores usan las caras del recinto y conservan su vínculo e historial.
from copy import deepcopy

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin
from tests.test_vistas_arq import casa, _anclas, _detalles


def escenario(plugin):
    sesion = casa(plugin)
    herramienta = sesion.tool('RECINTO')
    herramienta.on_point((3, 2))
    recinto = next(e for e in sesion.document.doc.modelspace()
                   if (sesion.meta(e) or {}).get('kind') == 'space')
    return sesion, herramienta.ctx, recinto


def test_tramos_y_area_se_toman_de_caras_interiores(plugin):
    sesion, _contexto, recinto = escenario(plugin)
    interiores = modulo(plugin, 'vistas_recinto')
    lectura = modulo(plugin, 'vistas_estado').contexto(sesion.document.doc)
    tramos = interiores.tramos(lectura, sesion.meta(recinto)['id'])
    assert len(tramos) == 4
    assert sorted(t['longitud'] for t in tramos) == pytest.approx([3.7, 3.7, 5.7, 5.7])
    assert all(t['vinculo']['wall_id'] for t in tramos)
    assert all(t['disponible'] for t in tramos)


def test_serie_un_deshacer_rehacer_modelo_invariable_y_referencias(plugin):
    sesion, contexto, recinto = escenario(plugin)
    interiores = modulo(plugin, 'vistas_recinto')
    antes = modulo(plugin, 'exchange').build(sesion.document.doc)
    historial = sesion.history.depth
    cambios = interiores.generar(contexto, recinto, (12, 0), distancia=1.5)
    assert len(cambios) == 4 and len(_anclas(sesion)) == 4
    assert sesion.history.depth == historial + 1
    assert modulo(plugin, 'exchange').build(sesion.document.doc) == antes
    assert all(datos['guia_recinto']['space_id'] == sesion.meta(recinto)['id']
               for _ancla, datos in _anclas(sesion))
    sesion.history.undo()
    assert not _anclas(sesion)
    sesion.history.redo()
    assert len(_anclas(sesion)) == 4


def test_actualizar_sigue_cara_interior_sin_cambiar_identidad_ni_notas(plugin):
    sesion, contexto, recinto = escenario(plugin)
    cambios = modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))
    sur = next(e for e in sesion.walls().values() if sesion.meta(e)['a'] == [0, 0])
    vista = next(c.ancla for c in cambios
                 if sesion.meta(c.ancla)['guia_recinto']['wall_id'] == sesion.meta(sur)['id'])
    anterior = deepcopy(sesion.meta(vista))
    nota = sesion.document.doc.modelspace().add_text('Nota independiente')
    cambio = modulo(plugin, 'architectural_v10').edit_wall(sur, thickness=.4)
    modulo(plugin, 'transactions').apply_architectural_change(contexto, cambio)
    estado = modulo(plugin, 'vistas_estado').estado
    assert estado(sesion.document.doc, sesion.meta(vista))['estado'] == 'obsoleta'
    modulo(plugin, 'vistas_arq').actualizar(contexto)
    actual = sesion.meta(vista)
    assert actual['id'] == anterior['id'] and nota.is_alive
    assert actual['p'][1] == pytest.approx(.2 + actual['guia_recinto']['distancia'])
    assert estado(sesion.document.doc, actual)['estado'] == 'al día'
    sesion.history.undo()
    assert sesion.meta(vista) == anterior


def test_recinto_ausente_rechaza_actualizar_sin_reasignar(plugin):
    sesion, contexto, recinto = escenario(plugin)
    cambio = modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))[0]
    sesion.document.doc.modelspace().unlink_entity(recinto)
    with pytest.raises(ValueError, match='Recinto'):
        modulo(plugin, 'vistas_arq').actualizar(contexto)
    assert cambio.ancla.is_alive


def test_recinto_con_identidad_duplicada_no_se_elige_por_orden_de_dibujo(plugin):
    sesion, contexto, recinto = escenario(plugin)
    sesion.document.doc.modelspace().add_entity(recinto.copy())
    historial = sesion.history.depth
    with pytest.raises(ValueError, match='Recinto'):
        modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))
    assert not _anclas(sesion) and sesion.history.depth == historial


def test_recinto_en_l_conserva_sus_seis_lados_y_no_mide_una_caja(plugin):
    from tests.test_r16_space_envelope import poly
    from tests.test_wall_tools import Session

    sesion = Session(plugin)
    recinto = poly(sesion, [(0, 0), (6, 0), (6, 2), (3, 2), (3, 4), (0, 4)])
    contexto = sesion.tool('MURO').ctx
    interiores = modulo(plugin, 'vistas_recinto')
    tramos = interiores.tramos(modulo(plugin, 'vistas_estado').contexto(sesion.document.doc),
                              sesion.meta(recinto)['id'])
    assert len(tramos) == 6 and sum(t['longitud'] for t in tramos) == pytest.approx(20)
    cambios = interiores.generar(contexto, recinto, (12, 0))
    assert len(cambios) == 6
    assert all(c.resumen['lineas'] == 0 for c in cambios)  # No se inventan paredes en un recinto por polilínea.


def test_puertas_del_paramento_son_visibles_desde_el_interior(plugin):
    sesion, contexto, recinto = escenario(plugin)
    cambios = modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))
    puerta = next(e for e in sesion.document.doc.modelspace()
                  if (m := sesion.meta(e) or {}).get('kind') == 'opening' and m['type'] == 'door')
    sur = next(c.ancla for c in cambios
               if sesion.meta(c.ancla)['guia_recinto'].get('wall_id') == sesion.meta(puerta)['wall_id'])
    assert any(sesion.meta(puerta)['id'] in sesion.meta(e).get('source_ids', [])
               for e in _detalles(sesion, sesion.meta(sur)['id'], 'visto'))


def test_bajo_cubierta_el_alzado_no_sobrepasa_el_techo_real(plugin):
    from tests.test_vistas_cubierta import _edificio
    from shapely.geometry import LineString

    sesion = _edificio(plugin)
    lectura = modulo(plugin, 'vistas_estado').contexto(sesion.document.doc)
    techo = next(e for e in lectura['elementos'] if e['ifc_class'] == 'IfcRoof')
    puntos = [p for c in techo['faces'] for p in c['outer']]
    centro = [(min(p[i] for p in puntos) + max(p[i] for p in puntos)) / 2 for i in (0, 1)]
    herramienta = sesion.tool('RECINTO')
    herramienta.on_point(centro)
    recinto = next(e for e in sesion.document.doc.modelspace()
                   if (sesion.meta(e) or {}).get('kind') == 'space')
    cambios = modulo(plugin, 'vistas_recinto').generar(herramienta.ctx, recinto, (15, 0))
    assert cambios and any(c.resumen['lineas'] for c in cambios)
    for cambio in cambios:
        datos, camara, resultado, _huella = modulo(plugin, 'vistas_arq').calcular(
            sesion.document.doc, sesion.meta(cambio.ancla))
        espacio = next(e for e in modulo(plugin, 'exchange').build(sesion.document.doc)['elements']
                       if e['id'] == sesion.meta(recinto)['id'])
        vertices = [camara.local(p) for c in espacio['faces'] for p in c['outer']]
        assert all(min(p[1] for p in vertices) - 1e-5 <= p[1] <= max(p[1] for p in vertices) + 1e-5
                   for a, b, _id in resultado['vistos'] for p in (a, b))
        assert all(LineString([a, b]).length > 0 for a, b, _id in resultado['vistos'])


def test_fallo_en_segundo_alzado_revierte_serie_entera(plugin, monkeypatch):
    sesion, contexto, recinto = escenario(plugin)
    vistas = modulo(plugin, 'vistas_arq')
    original = vistas.VistaArq._dibujar
    llamadas = []

    def fallar(cambio, documento):
        llamadas.append(cambio)
        if len(llamadas) == 2:
            raise RuntimeError('Fallo simulado de la segunda vista')
        return original(cambio, documento)

    monkeypatch.setattr(vistas.VistaArq, '_dibujar', fallar)
    capas = {c.dxf.name for c in sesion.document.doc.layers}
    historial = sesion.history.depth
    with pytest.raises(RuntimeError, match='simulado'):
        modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))
    assert not _anclas(sesion) and not _detalles(sesion)
    assert sesion.history.depth == historial
    assert {c.dxf.name for c in sesion.document.doc.layers} == capas


def test_editar_y_desvincular_recinto_requiere_eleccion_explicita(plugin):
    sesion, contexto, recinto = escenario(plugin)
    cambio = modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))[0]
    edicion = modulo(plugin, 'vistas_edicion')
    with pytest.raises(ValueError, match='Por línea'):
        edicion.aplicar(contexto, cambio.ancla, {'p_x': 20})
    edicion.aplicar(contexto, cambio.ancla, {'distancia': 2})
    assert sesion.meta(cambio.ancla)['guia_recinto']['distancia'] == 2
    edicion.aplicar(contexto, cambio.ancla, {'modo': 'linea', 'p_x': 20})
    assert 'guia_recinto' not in sesion.meta(cambio.ancla)
    sesion.history.undo()
    assert sesion.meta(cambio.ancla)['guia_recinto']['distancia'] == 2


def test_recorte_analitico_con_techo_inclinado_no_usa_la_altura_maxima(plugin):
    from .test_vistas_geometria import V
    from arquitectura_ingecad.geom.solids import prism_solid

    def solido(identidad, clase, poligono, altura):
        caras, _volumen = prism_solid(poligono, 0, altura)
        return {'id': identidad, 'ifc_class': clase,
                'faces': [{'outer': list(exterior), 'holes': list(huecos)} for exterior, huecos in caras]}

    recinto = solido('aire', 'IfcSpace', [(0, 0), (6, 0), (6, 4), (0, 4)], 3)
    for cara in recinto['faces']:
        cara['outer'] = [[x, y, (2 + x / 6) if z == 3 else z] for x, y, z in cara['outer']]
    pared = solido('pared', 'IfcWall', [(0, -.3), (6, -.3), (6, 0), (0, 0)], 5)
    camara = V.Camara((6, 1.5), (0, 1.5), (3, 0), seccion=False,
                      cercano=0, profundidad=1.8, cota_minima=0, cota_maxima=3)
    camara.recinto = {'space_id': 'aire', 'wall_id': 'pared', 'distancia': 1.5}
    resultado = modulo(plugin, 'vistas_recinto').proyectar([recinto, pared], camara)
    puntos = [p for a, b, _id in resultado['vistos'] for p in (a, b)]
    assert puntos and all(z <= 3 - s / 6 + 1e-5 for s, z in puntos)
    assert any(abs(a[1] - (3 - a[0] / 6)) < 1e-5 and abs(b[1] - (3 - b[0] / 6)) < 1e-5
               and abs(a[0] - b[0]) > 1 for a, b, _id in resultado['vistos'])


def test_cambio_de_altura_solo_del_recinto_invalida_el_alzado(plugin):
    sesion, contexto, recinto = escenario(plugin)
    cambio = modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))[0]
    editar = modulo(plugin, 'arq_properties').space_change(recinto, {'height_mode': 'manual', 'height': 2.4})
    modulo(plugin, 'transactions').apply_architectural_change(contexto, editar, kind='space')
    assert modulo(plugin, 'vistas_estado').estado(sesion.document.doc, sesion.meta(cambio.ancla))['estado'] == 'obsoleta'
    modulo(plugin, 'vistas_arq').actualizar(contexto)
    assert sesion.meta(cambio.ancla)['cota_maxima'] == pytest.approx(2.4)


def test_objeto_fuera_de_la_l_no_se_incluye_por_su_caja(plugin):
    from .test_vistas_geometria import caja

    recinto = {'id': 'aire', 'ifc_class': 'IfcSpace',
               'footprint': [[[(0, 0), (6, 0), (6, 2), (3, 2), (3, 4), (0, 4)], []]]}
    fuera = caja('fuera', 4, 3, 0, 5, 3.5, 1, clase='IfcFurniture')
    dentro = caja('dentro', 1, 1, 0, 2, 1.5, 1, clase='IfcFurniture')
    elegidos = modulo(plugin, 'vistas_recinto').seleccionar([recinto, fuera, dentro], {'space_id': 'aire'})
    assert {e['id'] for e in elegidos} == {'aire', 'dentro'}


def test_cara_curva_no_se_ofrece_como_decenas_de_alzados_rectos(plugin):
    from tests.test_wall_tools import Session

    sesion = Session(plugin)
    api = modulo(plugin, 'architectural_v10')
    contexto = sesion.tool('MURO').ctx
    transaccion = modulo(plugin, 'transactions').apply_architectural_change
    transaccion(contexto, api.create_wall((-3, 0), (3, 0), .2, bulge=1))
    transaccion(contexto, api.create_wall((3, 0), (-3, 0), .2))
    sesion.tool('RECINTO').on_point((0, -1))
    recinto = next(e for e in sesion.document.doc.modelspace()
                   if (sesion.meta(e) or {}).get('kind') == 'space')
    interiores = modulo(plugin, 'vistas_recinto')
    lista = interiores.tramos(modulo(plugin, 'vistas_estado').contexto(sesion.document.doc),
                             sesion.meta(recinto)['id'])
    assert sum(t['disponible'] for t in lista) == 1
    with pytest.raises(ValueError, match='curva'):
        interiores.generar(contexto, recinto, (12, 0))


def test_unidades_y_descriptores_del_recinto_no_se_desincronizan(plugin):
    sesion, contexto, recinto = escenario(plugin)
    sesion.document.doc.header['$INSUNITS'] = 4
    with pytest.raises(ValueError, match='exige metros'):
        modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))
    datos = {'guia_recinto': {'space_id': 'id', 'borde': [[1000, 0], [2000, 0]],
                             'distancia': 1500, 'parte': 1, 'partes': 2}}
    convertidos = modulo(plugin, 'unidades_exportacion').escalar_datos(datos)
    assert convertidos == {'guia_recinto': {'space_id': 'id', 'borde': [[1, 0], [2, 0]],
                                          'distancia': 1.5, 'parte': 1, 'partes': 2}}


def test_encuentro_entrante_de_muros_en_l_conserva_propietarios(plugin):
    from tests.test_wall_tools import Session

    sesion = Session(plugin)
    herramienta = sesion.tool('MURO')
    herramienta.reference = 'eje'
    herramienta.thickness = .3
    for punto in [(0, 0), (6, 0), (6, 2), (3, 2), (3, 4), (0, 4), (0, 0)]:
        herramienta.on_point(punto)
    herramienta.on_enter()
    sesion.tool('RECINTO').on_point((1, 1))
    recinto = next(e for e in sesion.document.doc.modelspace()
                   if (sesion.meta(e) or {}).get('kind') == 'space')
    interiores = modulo(plugin, 'vistas_recinto')
    lista = interiores.tramos(modulo(plugin, 'vistas_estado').contexto(sesion.document.doc),
                             sesion.meta(recinto)['id'])
    assert len(lista) == 6 and all(t['vinculo'].get('wall_id') for t in lista)
    cambios = interiores.generar(herramienta.ctx, recinto, (12, 0))
    assert len(cambios) == 6 and all(c.resumen['lineas'] > 0 for c in cambios)


def test_paramento_colineal_compartido_incluye_sus_dos_muros(plugin):
    from tests.test_wall_tools import Session

    sesion = Session(plugin)
    herramienta = sesion.tool('MURO')
    herramienta.reference = 'eje'
    herramienta.thickness = .3
    for punto in [(0, 0), (3, 0), (6, 0), (6, 4), (0, 4), (0, 0)]:
        herramienta.on_point(punto)
    herramienta.on_enter()
    sesion.tool('RECINTO').on_point((3, 2))
    recinto = next(e for e in sesion.document.doc.modelspace()
                   if (sesion.meta(e) or {}).get('kind') == 'space')
    cambios = modulo(plugin, 'vistas_recinto').generar(herramienta.ctx, recinto, (12, 0))
    compartida = next(c for c in cambios if len(c.datos['guia_recinto'].get('wall_ids', [])) == 2)
    assert compartida.resumen['lineas'] > 0
    assert set(compartida.datos['guia_recinto']['wall_ids']) <= set(sesion.walls())
