# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: inventario dimensional explícito, colisiones y unidades físicas propias.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo

plugin = integracion.plugin


def test_un_campo_numerico_nuevo_exige_clasificacion_expresa(plugin):
    magnitudes = modulo(plugin, 'magnitudes_modelo')
    datos = {'kind': 'wall', 'a': [0, 0], 'b': [2, 0], 'thickness': 0.2,
             'height': 3, 'dato_nuevo': 17, 'booleano_nuevo': True}
    assert magnitudes.campos_sin_clasificar(datos) == ['dato_nuevo']


def test_esquemas_declaran_todos_los_tipos_persistidos_y_parametros(plugin):
    magnitudes = modulo(plugin, 'magnitudes_modelo')
    assert {'wall', 'column', 'opening', 'space', 'slab', 'roof',
            'arq_view', 'furniture', 'parameters_arq'} <= set(magnitudes.ESQUEMAS)
    parametros = modulo(plugin, 'parameters_arq').DEFAULTS
    assert magnitudes.campos_sin_clasificar(parametros, 'parameters_arq') == []
    catalogo = modulo(plugin, 'muebles_catalogo')
    for tipo in catalogo.tipos():
        assert magnitudes.campos_sin_clasificar(catalogo.definicion(tipo), 'furniture') == []


def test_vectores_y_datos_fisicos_no_cambian_como_coordenadas(plugin):
    unidades = modulo(plugin, 'unidades_exportacion')
    datos = {'kind': 'roof', 'origin_xy': [1000, 2000], 'edges': [
        {'slope': 0.5, 'overhang': 300, 'start_offset': 100}],
        'drainage': {'schema': 'arq.pluviales-cubierta/v1', 'wall': 0.002,
                     'max_run': 16, 'ground_offset': -3000, 'intensity': 100},
        'normal': [0, 0, 1], 'gradient': [0.5, 0], 'density': 500,
        'dn_mm': 100, 'grosor_corte': 0.5}
    original = deepcopy(datos)
    convertido = unidades.escalar_datos(datos)
    assert convertido['origin_xy'] == [1, 2]
    assert convertido['edges'][0]['overhang'] == 0.3
    assert convertido['drainage']['ground_offset'] == -3
    assert convertido['drainage']['wall'] == 0.002
    assert convertido['drainage']['max_run'] == 16
    for clave in ('normal', 'gradient', 'density', 'dn_mm', 'grosor_corte'):
        assert convertido[clave] == datos[clave]
    assert datos == original


def test_las_configuraciones_numericas_tambien_tienen_inventario(plugin):
    magnitudes = modulo(plugin, 'magnitudes_modelo')
    configuraciones = [modulo(plugin, 'cubiertas_estructura').configuracion(),
                      modulo(plugin, 'cubiertas_pluviales').configuracion(),
                      modulo(plugin, 'cubiertas_representacion_cad').opciones_por_defecto()]
    for datos in configuraciones:
        assert magnitudes.campos_sin_clasificar(datos, 'roof') == []


@pytest.mark.parametrize('tipo', ['door', 'window', 'gap'])
def test_precision_de_carpinteria_declara_metros_y_no_rompe_la_validacion(plugin, tipo):
    aperturas = modulo(plugin, 'openings')
    datos = aperturas.normalise({'kind': 'opening', 'type': tipo, 'width': 1000,
                                'height': 2100, 'sill': 0, 'offset': 200})
    convertido = modulo(plugin, 'unidades_exportacion').escalar_datos(datos)
    assert aperturas.normalise(convertido)['facet_sagitta'] == datos['facet_sagitta']
    assert modulo(plugin, 'magnitudes_modelo').campos_sin_clasificar(datos) == []


@pytest.mark.parametrize('clave', ['he_voladizo_vuelo', 'he_voladizo_separacion'])
def test_medidas_de_voladizo_declaradas_no_se_quedan_en_milimetros(plugin, clave):
    datos = {'kind': 'opening', clave: 500, 'he_uh': 1.4, 'he_g_vidrio': 0.6}
    assert modulo(plugin, 'magnitudes_modelo').campos_sin_clasificar(datos) == []
    convertido = modulo(plugin, 'unidades_exportacion').escalar_datos(datos)
    assert convertido[clave] == 0.5
    assert convertido['he_uh'] == 1.4 and convertido['he_g_vidrio'] == 0.6
