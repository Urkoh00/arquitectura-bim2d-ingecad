# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: modelo sintético mm con todos los tipos, contrato en metros y persistencia.
from copy import deepcopy

import ezdxf
import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_r53p03_unidades import caso

plugin = integracion.plugin


def modelo_completo(plugin):
    sesion, _contexto, muro, _forjado, cubierta = caso(plugin)
    arquitectura = modulo(plugin, 'architectural_v10')

    def aplicar(cambio, tipo='opening'):
        # Se construyen fuentes sintéticas sin regenerar las bandas en mm;
        # la prueba sí resuelve la geometría y el contrato completos en metros.
        sesion.history.execute(cambio)
        return cambio.entity

    aplicar(arquitectura.create_opening(muro, 1000, width=900, height=2100,
            kind='puerta', frame_width=40, frame_depth=70, leaf_thickness=35,
            tapajuntas_ancho=60, tapajuntas_espesor=18, handle_height=1050))
    curvo = aplicar(arquitectura.create_wall((30000, 20000), (34000, 20000),
                    200, 3000, bulge=0.25), 'wall')
    aplicar(arquitectura.create_opening(curvo, 1000, width=1000, height=1200,
            sill=1000, kind='ventana', frame_width=40, frame_depth=70, leaf_thickness=40))
    aplicar(modulo(plugin, 'columns').column_command((12000, 23000),
            {'shape': 'rect', 'width': 300, 'depth': 400, 'base': 1100, 'height': 2700}), 'column')
    mueble = modulo(plugin, 'muebles_catalogo').definicion('cama_individual')
    mueble.update(width=900, depth=2000, height=900, base=1100)
    aplicar(modulo(plugin, 'muebles').CrearMueble((15000, 23000), mueble), 'furniture')
    espacio = sesion.document.doc.modelspace()
    puntos = [(18000, 20000), (22000, 20000), (22000, 23000), (18000, 23000)]
    recinto = espacio.add_lwpolyline(puntos, close=True)
    modulo(plugin, 'architectural')._xdata(espacio, recinto, {
        'id': 'recinto_mm', 'kind': 'space', 'name': 'Recinto', 'seed': [20000, 21000],
        'height': 2800, 'base': 1000, 'boundary_mode': 'polyline',
        'height_mode': 'manual', 'boundary': puntos})
    ancla = espacio.add_point((30000, 20000, 0))
    modulo(plugin, 'architectural')._xdata(espacio, ancla, {
        'id': 'vista_mm', 'kind': 'arq_view', 'schema': 1, 'version': 2,
        'tipo': 'seccion', 'nombre': 'Unidades', 'p': [10000, 20000],
        'q': [14000, 20000], 'lado': [12000, 21000], 'profundidad': 5000,
        'insert': [30000, 20000]})
    fuente = deepcopy(sesion.meta(cubierta))
    fuente['structure'] = modulo(plugin, 'cubiertas_estructura').configuracion()
    fuente['structure'].update(spacing_s=1000, spacing_d=1500)
    for papel in fuente['structure']['profiles']:
        perfil = modulo(plugin, 'estructura_secciones').asignar('IPE-200')
        perfil.update(width=perfil['width'] * 1000, height=perfil['height'] * 1000,
                      section_scale=1000)
        fuente['structure']['profiles'][papel] = perfil
    # CUBIERTAARQ ya no admite editar en un dibujo en milímetros: el modelo se
    # monta con metros y se marca en mm después, como un dibujo heredado que sí
    # tiene cubierta y debe exportarse escalado.
    cabecera = sesion.document.doc.header
    unidades, cabecera['$INSUNITS'] = cabecera.get('$INSUNITS'), 6
    try:
        aplicar(modulo(plugin, 'cubiertas_cad').editar(cubierta, fuente), 'roof')
    finally:
        cabecera['$INSUNITS'] = unidades
    # La fuente mm conserva configuración de pluviales SI, sin intentar
    # dimensionar antes de convertir una superficie expresada en mm².
    fuente = deepcopy(sesion.meta(cubierta))
    fuente['drainage'] = modulo(plugin, 'cubiertas_pluviales').configuracion()
    fuente['solution']['input_fingerprint'] = modulo(plugin, 'cubiertas').huella_entrada(fuente)
    modulo(plugin, 'cubiertas').validar_solucion(fuente)
    modulo(plugin, 'architectural')._xdata(espacio, cubierta, fuente)
    parametros = deepcopy(modulo(plugin, 'parameters_arq').DEFAULTS)
    for clase, campos in {'wall': ('thickness', 'height', 'base'),
                          'column': ('width', 'depth', 'radius', 'height', 'base', 'cover', 'insulation_thickness'),
                          'door': ('width', 'height', 'sill'), 'window': ('width', 'height', 'sill')}.items():
        for campo in campos:
            parametros[clase][campo] *= 1000
    for tipo in parametros['wall_types']:
        for capa in tipo['layers']:
            capa[0] *= 1000
    parametros['general']['cota_minima'] = 50
    parametros['general']['lineas']['paralelismo'] = 5
    # La fixture guarda el registro completo, sin validar con límites de ficha
    # expresados en metros: el objeto de esta prueba es la exportación mm→m.
    modulo(plugin, 'parameters_arq')._store(sesion.document.doc, parametros)
    return sesion


def test_modelo_completo_deja_todas_las_magnitudes_clasificadas(plugin):
    sesion = modelo_completo(plugin)
    clasificacion = modulo(plugin, 'magnitudes_modelo')
    tipos = {'wall', 'column', 'opening', 'space', 'slab', 'roof', 'arq_view', 'furniture'}
    registros = [sesion.meta(e) for e in sesion.document.doc.modelspace()
                 if (sesion.meta(e) or {}).get('kind') in tipos]
    assert {r['kind'] for r in registros} == tipos
    desconocidos = {r['kind']: clasificacion.campos_sin_clasificar(r) for r in registros
                    if clasificacion.campos_sin_clasificar(r)}
    assert desconocidos == {}


def test_copia_contrato_y_dxf_del_modelo_completo_no_cambian_el_origen(plugin, tmp_path):
    sesion = modelo_completo(plugin)
    dibujo = sesion.document.doc
    antes = modulo(plugin, 'conversion_plan').fingerprint(dibujo)
    historial = sesion.history.depth
    copia = modulo(plugin, 'unidades_exportacion').copia_en_metros(dibujo)
    contrato = modulo(plugin, 'exchange').build(copia)
    assert contrato['units'] == 'm'
    assert contrato['issues'] == []
    assert modulo(plugin, 'conversion_plan').fingerprint(dibujo) == antes
    assert sesion.history.depth == historial and dibujo.header['$INSUNITS'] == 4
    por_tipo = {}
    origenes = {r['id']: r['kind'] for e in dibujo.modelspace()
                if (r := sesion.meta(e)) and r.get('id')}
    for elemento in contrato['elements']:
        if elemento['id'] in origenes:
            por_tipo.setdefault(origenes[elemento['id']], []).append(elemento)
    assert {'wall', 'column', 'opening', 'space', 'slab', 'roof', 'furniture'} <= set(por_tipo)
    assert next(e for e in contrato['elements'] if e['id'] == 'recinto_mm')['quantities']['NetVolume'] == pytest.approx(33.6)
    fuente = por_tipo['roof'][0]['params']['roof_source']
    assert fuente['structure']['spacing_s'] == 1
    assert fuente['drainage']['wall'] == 0.002
    assert fuente['drainage']['max_run'] == 16
    assert fuente['drainage']['intensity'] == 100
    parametros = modulo(plugin, 'parameters_arq').load_defaults(copia)
    assert parametros['wall']['height'] == 3
    assert parametros['general']['lineas']['paralelismo'] == 0.005
    assert parametros['general']['grosor_corte'] == 0.5
    vista = next(modulo(plugin, 'architectural').metadata(e) for e in copia.modelspace()
        if (modulo(plugin, 'architectural').metadata(e) or {}).get('kind') == 'arq_view')
    assert por_tipo['column'][0]['params']['width'] == 0.3
    assert por_tipo['furniture'][0]['params']['width'] == 0.9
    curvo = next(e for e in por_tipo['wall'] if e['params'].get('bulge'))
    assert curvo['params']['bulge'] == 0.25
    assert curvo['params']['thickness'] == 0.2
    for elemento in contrato['elements']:
        for cara in elemento['faces']:
            assert all(abs(c) < 100 for p in cara['outer'] for c in p)
    assert vista['profundidad'] == 5
    assert vista['q'] == [14, 20]
    ruta = tmp_path / 'completo_metros.dxf'
    copia.saveas(ruta)
    reabierto = modulo(plugin, 'exchange').build(ezdxf.readfile(ruta))
    assert reabierto['elements'] == contrato['elements']
    assert reabierto['roundtrip']['records'] == contrato['roundtrip']['records']
