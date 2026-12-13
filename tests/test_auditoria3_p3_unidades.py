# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: vistas y secciones de catálogo convierten milímetros sin alterar el origen.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_r53p03_unidades import caso
from tests.test_wall_tools import Session

plugin = integracion.plugin


@pytest.mark.parametrize('tipo', ['seccion', 'alzado'])
def test_camara_de_vista_real_se_convierte_junto_a_su_insercion(plugin, tipo):
    from ezdxf.math import Matrix44

    sesion = Session(plugin)
    sesion.history.execute(modulo(plugin, 'architectural_v10').create_wall(
        (0, 0), (4, 0), 0.2, 3))
    datos = {'tipo': tipo, 'nombre': 'Unidades', 'p': [0, -1],
             'q': [4, -1], 'lado': [2, 1],
             'profundidad': 5, 'insert': [30, 20]}
    sesion.history.execute(modulo(plugin, 'vistas_arq').VistaArq(datos))
    # La vista se dibuja a tamaño habitual y se expresa después en mm para
    # aislar la conversión de unidades del coste del renderer en mm.
    for entidad in sesion.document.doc.modelspace():
        entidad.transform(Matrix44.scale(1000))
        registro = sesion.meta(entidad)
        if registro and registro.get('kind') == 'arq_view':
            for clave in ('p', 'q', 'lado', 'insert'):
                registro[clave] = [v * 1000 for v in registro[clave]]
            registro['profundidad'] *= 1000
            modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), entidad, registro)
    sesion.document.doc.header['$INSUNITS'] = 4
    original = deepcopy(sesion.meta(next(e for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get('kind') == 'arq_view')))
    copia = modulo(plugin, 'unidades_exportacion').copia_en_metros(sesion.document.doc)
    vista = next(modulo(plugin, 'architectural').metadata(e) for e in copia.modelspace()
        if (modulo(plugin, 'architectural').metadata(e) or {}).get('kind') == 'arq_view')
    for clave, esperado in {'p': [0, -1], 'q': [4, -1], 'lado': [2, 1],
                           'insert': [30, 20]}.items():
        assert vista[clave] == pytest.approx(esperado)
    assert vista['profundidad'] == 5
    assert vista['id'] == original['id'] and vista['tipo'] == tipo
    assert sesion.meta(next(e for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get('kind') == 'arq_view')) == original


@pytest.mark.parametrize('escala_previa', [None, 1000.0])
def test_seccion_de_catalogo_mantiene_coherencia_al_convertirse(plugin, escala_previa):
    secciones = modulo(plugin, 'estructura_secciones')
    perfil = secciones.asignar('IPE-200')
    if escala_previa is not None:
        perfil.update(width=perfil['width'] * escala_previa,
                      height=perfil['height'] * escala_previa, section_scale=escala_previa)
    original = deepcopy(perfil)
    convertido = modulo(plugin, 'unidades_exportacion').escalar_datos(perfil)
    propiedades = secciones.propiedades(convertido)
    assert convertido['section_scale'] == (escala_previa or 1.0) * 0.001
    assert propiedades['b'] == pytest.approx(perfil['width'] * 0.001)
    assert propiedades['h'] == pytest.approx(perfil['height'] * 0.001)
    assert convertido['density'] == perfil['density']
    assert perfil == original


def test_copia_con_cubierta_y_catalogo_exporta_sin_incoherencia_de_seccion(plugin):
    sesion, _ctx, _muro, _forjado, entidad = caso(plugin)
    cubierta = deepcopy(sesion.meta(entidad))
    cubierta['structure'] = modulo(plugin, 'cubiertas_estructura').configuracion()
    cubierta['structure'].update(spacing_s=1000, spacing_d=1500)
    secciones = modulo(plugin, 'estructura_secciones')
    for papel in cubierta['structure']['profiles']:
        perfil = secciones.asignar('IPE-200')
        perfil.update(width=perfil['width'] * 1000, height=perfil['height'] * 1000,
                      section_scale=1000.0)
        cubierta['structure']['profiles'][papel] = perfil
    # Dibujo heredado en mm que ya tenía cubierta: editarla exige metros, así
    # que se edita con metros y se vuelve a marcar en mm (ver modelo_completo).
    cabecera = sesion.document.doc.header
    unidades, cabecera['$INSUNITS'] = cabecera.get('$INSUNITS'), 6
    try:
        modulo(plugin, 'transactions').apply_architectural_change(
            sesion.tool('MURO').ctx, modulo(plugin, 'cubiertas_cad').editar(entidad, cubierta))
    finally:
        cabecera['$INSUNITS'] = unidades
    antes = deepcopy(sesion.meta(entidad))
    copia = modulo(plugin, 'unidades_exportacion').copia_en_metros(sesion.document.doc)
    contrato = modulo(plugin, 'exchange').build(copia)
    elemento = next(e for e in contrato['elements'] if e['id'] == antes['id'])
    modelo = elemento['params']['roof_source']
    for perfil in modelo['structure']['profiles'].values():
        assert perfil['section_scale'] == 1
        assert secciones.propiedades(perfil)['h'] == pytest.approx(0.2)
    assert modelo['structure']['spacing_s'] == 1
    assert sesion.meta(entidad) == antes


def test_tolerancias_geometricas_y_paralelismo_se_convierten(plugin):
    datos = {'facet_sagitta': 5, 'general': {'lineas': {'paralelismo': 3}},
             'bulge': 0.25, 'side': -1, 'lado': 'izquierdo'}
    convertido = modulo(plugin, 'unidades_exportacion').escalar_datos(datos)
    assert convertido['facet_sagitta'] == 0.005
    assert convertido['general']['lineas']['paralelismo'] == 0.003
    assert convertido['bulge'] == 0.25 and convertido['side'] == -1
    assert convertido['lado'] == 'izquierdo'
