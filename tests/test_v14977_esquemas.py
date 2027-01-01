# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los productores declaran sus campos y la conversión conserva su significado dimensional.
import ast

import pytest

from tests import guardas_arquitectura as G
from tests.test_ingecad_integration import plugin


def test_longitudes_y_puntos_son_disjuntos_y_el_tramo_del_armario_es_texto(plugin):
    from arquitectura_ingecad import esquemas_modelo as E

    assert not E.LONGITUDES & E.PUNTOS
    assert 'tramo_armario' not in E.PUNTOS


def test_los_productores_y_las_fichas_solo_escriben_campos_declarados(plugin):
    from arquitectura_ingecad import esquemas_modelo as E
    from arquitectura_ingecad import openings as O

    escritos = {tipo: set() for tipo in E.ESQUEMAS}
    for arbol in G.fuentes().values():
        for tipo, claves in G.registros_tipados(arbol, E.ESQUEMAS).items():
            escritos[tipo].update(claves)
    escritos['opening'].update(O.V3_KEYS)
    from arquitectura_ingecad import ascensores, bajantes, escaleras, rampas

    for modulo in (ascensores, bajantes, escaleras, rampas):
        escritos[modulo.KIND].update(modulo.POR_DEFECTO)
    fichas = (
        ('fichas_carpinteria_lectura.py', 'leer_carpinteria', 'opening', {'values'}, False),
        ('fichas_recintos.py', 'read', 'space', set(), True),
        ('cubiertas_ficha.py', 'aplicar_campos', 'roof', {'nuevo'}, False),
        ('cubiertas_ficha.py', 'aplicar_manuales', 'roof', {'nuevo'}, False),
    )
    for archivo, funcion, tipo, variables, devolver in fichas:
        arbol = G.fuentes()['arquitectura_ingecad/' + archivo]
        funcion = next(n for n in ast.walk(arbol)
                       if isinstance(n, ast.FunctionDef) and n.name == funcion)
        escritos[tipo].update(G.claves_escritas(
            funcion, variables, devolver_diccionarios=devolver))
    escritos['space'].update(('ceiling_type', 'ceiling_material', 'boundary_mode'))
    escritos['roof'].update(('parapet', 'formation', 'raised_finish', 'manual_facets'))
    faltan = {tipo: sorted(claves - E.ESQUEMAS[tipo].obligatorios - E.ESQUEMAS[tipo].opcionales)
              for tipo, claves in escritos.items()}
    assert not {tipo: claves for tipo, claves in faltan.items() if claves}, faltan


def test_la_guarda_ve_las_claves_nuevas_sin_confundir_las_anidadas():
    arbol = ast.parse('''
def crear():
    datos = {"kind": "wall", "id": "uno", "cte": {"solo_anidada": 1}}
    datos["campo_nuevo"] = 2
    datos.update(otro=3)
    return datos
''')
    assert G.registros_tipados(arbol, {'wall'})['wall'] == {
        'kind', 'id', 'cte', 'campo_nuevo', 'otro'}


def test_la_guarda_ve_tambien_los_registros_creados_con_dict():
    arbol = ast.parse('def crear():\n dato = dict(kind="space", height=2500)\n return dato')
    assert G.registros_tipados(arbol, {'space'})['space'] == {'kind', 'height'}


def test_la_guarda_distingue_bucles_que_reutilizan_la_variable_clave():
    arbol = ast.parse('''
def crear():
    datos = {"kind": "roof"}
    for clave in ("name", "mode"):
        datos[clave] = "valor"
    for arista in []:
        for clave in ("role", "overhang"):
            arista[clave] = "otro"
    return datos
''')
    assert G.registros_tipados(arbol, {'roof'})['roof'] == {'kind', 'name', 'mode'}


@pytest.mark.parametrize('tipo', (
    'wall', 'column', 'opening', 'space', 'slab', 'roof', 'arq_view',
    'furniture', 'stair', 'ramp', 'elevator', 'drain', 'parameters_arq',
))
def test_cada_campo_dimensional_de_cada_tipo_se_convierte_de_mm_a_m(plugin, tipo):
    from arquitectura_ingecad import esquemas_modelo as E
    from arquitectura_ingecad import unidades_exportacion as U

    esquema = E.ESQUEMAS[tipo]
    propias = dict(esquema.unidades_propias)
    for clave in esquema.obligatorios | esquema.opcionales:
        if clave in E.LONGITUDES:
            original = {'kind': tipo, clave: 1250.0}
            esperado = 1250.0 if clave in propias else 1.25
            assert U.escalar_datos(original)[clave] == esperado, (tipo, clave)
        elif clave in E.PUNTOS:
            original = {'kind': tipo, clave: [1250.0, 2500.0]}
            assert U.escalar_datos(original)[clave] == [1.25, 2.5], (tipo, clave)
        elif clave in E.AREAS:
            original = {'kind': tipo, clave: 1250000.0}
            assert U.escalar_datos(original)[clave] == 1.25, (tipo, clave)


@pytest.mark.parametrize('clave', (
    'fijo_inicio', 'fijo_final', 'fijo_superior', 'lamas_ancho', 'lamas_paso',
    'lamas_separacion', 'aleta_inicio', 'aleta_final', 'aletas_espesor',
    'toldo_salida', 'doble_frame_width', 'doble_frame_depth', 'handrail_height',
    'handrail_extend', 'kerb_height', 'cabin_height', 'core', 'perimeter',
    'start_landing', 'end_landing', 'diameter',
))
def test_medidas_fisicas_no_se_toman_por_factores_adimensionales(plugin, clave):
    from arquitectura_ingecad.unidades_exportacion import escalar_datos

    assert escalar_datos({clave: 1250.0})[clave] == 1.25


def test_peto_y_pavimento_anidados_siguen_escalando_y_los_factores_he_se_conservan(plugin):
    from arquitectura_ingecad.unidades_exportacion import escalar_datos

    original = {
        'kind': 'roof', 'parapet': {'height': 1100.0, 'thickness': 120.0},
        'raised_finish': {'thickness': 40.0, 'gap': 50.0, 'module': 600.0},
        'he_fraccion_vidrio': 0.6, 'he_g_vidrio': 0.7, 'he_g_protegido': 0.1,
        'he_fsh': 0.9, 'he_uh': 1.4,
    }
    esperado = {**original, 'parapet': {'height': 1.1, 'thickness': 0.12},
                'raised_finish': {'thickness': 0.04, 'gap': 0.05, 'module': 0.6}}
    assert escalar_datos(original) == esperado


def test_offset_es_longitud_en_huecos_y_vector_en_el_vinculo_a_ejes(plugin):
    from arquitectura_ingecad.unidades_exportacion import escalar_datos

    assert escalar_datos({'kind': 'opening', 'offset': 1250.0})['offset'] == 1.25
    dato = {'kind': 'column', 'grid_link': {'u': 'eje_u', 'v': 'eje_v',
                                          'offset': [1250.0, 2500.0]}}
    assert escalar_datos(dato)['grid_link']['offset'] == [1.25, 2.5]
    assert escalar_datos({'tramo_armario': 'maxima'}) == {'tramo_armario': 'maxima'}


def test_el_recorrido_de_una_escalera_se_convierte_sin_escalar_giros_ni_peldanos(plugin):
    from arquitectura_ingecad.unidades_exportacion import escalar_datos

    datos = {'kind': 'stair', 'path': [[0.0, 0.0], [1250.0, 2500.0]],
             'turn': 300.0, 'risers': 16, 'winders': 3.0}
    assert escalar_datos(datos) == {**datos, 'path': [[0.0, 0.0], [1.25, 2.5]]}
