# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los datos añadidos reutilizan el cálculo existente y declaran lo que no se conoce.
from unittest.mock import patch

import json
from pathlib import Path

from arquitectura_ingecad import acs_he4, architectural, expediente, incendio_si
from arquitectura_ingecad.exchange import read_spaces
from tests.test_v14905_cumplimiento import caja


def test_acs_exporta_la_serie_que_calcula_y_no_infiere_perdidas_mensuales():
    recinto = {'interior': True, 'grupos': {'dormitorio'}, 'handle': 'A'}
    modelo = {'recintos': [recinto]}
    unidades = {'Vivienda': {'tipo': 'vivienda', 'recintos': [recinto]}}
    general = {'he_global': {}, 'emplazamiento': {'provincia': 'Badajoz', 'altitud': 186.0}}
    datos = {**acs_he4.DEFECTOS, 'perdidas': 10, 'centralizada': 'no'}
    recogidos = {}
    anterior = acs_he4.filas(modelo, unidades, general, datos, True)
    with patch.object(acs_he4, 'energia_mensual', wraps=acs_he4.energia_mensual) as calcular:
        nuevo = acs_he4.filas(modelo, unidades, general, datos, True, datos_calculo=recogidos)
    assert nuevo == anterior
    assert calcular.call_count == 1
    salida = recogidos['demanda_acs']
    assert salida['litros_dia_60C'] == 42
    assert salida['energia_mensual_kWh'] == acs_he4.energia_mensual(46.2, acs_he4.agua_fria('Badajoz', 186.0))
    assert salida['perdidas_mensual_kWh'] is None
    assert '10 %' in salida['motivo_perdidas']


def test_acs_incompleta_no_se_publica_como_demanda_nula():
    recinto = {'interior': True, 'grupos': {'dormitorio'}, 'handle': 'A'}
    recogidos = {}
    acs_he4.filas({'recintos': [recinto]}, {'': {'tipo': '', 'recintos': [recinto]}},
                 {'he_global': {}, 'emplazamiento': {}}, dict(acs_he4.DEFECTOS), True,
                 datos_calculo=recogidos)
    datos = recogidos['demanda_acs']
    assert datos['litros_dia_60C'] is None and datos['motivo']
    assert datos['energia_mensual_kWh'] is None and datos['motivo_energia']


def test_uso_deducido_no_sustituye_al_declarado_ni_inventa_identidad_de_unidad():
    dibujo, _ids = caja()
    identidad, registro, entidad = next(iter(read_spaces(dibujo)))
    architectural.guardar_datos_bim(dibujo.modelspace(), entidad, {**registro, 'name': 'Dormitorio', 'use': ''})
    superficies = expediente._superficies(dibujo)
    fila = superficies['recintos'][0]
    assert fila['id'] == identidad
    assert fila['use'] == '' and fila['use_deducido'] == 'dormitorio'
    assert fila['unidad_uso'] is None
    assert superficies['totales']['por_unidad_uso']['']['computable'] == superficies['totales']['computable']


def test_alturas_compartidas_distinguen_evacuacion_ascendente_y_descendente():
    assert incendio_si.alturas_evacuacion([-2.0, 0.0, 3.0], 0.0) == (3.0, 2.0)


def test_fragmento_relleno_de_tipologias_usa_claves_existentes_y_valores_validos():
    from arquitectura_ingecad import tipologias

    fragmento = json.loads((Path(__file__).resolve().parents[1] / 'docs/ejemplo_tipologias_MEMORIAS.json').read_text(encoding='utf-8'))
    hueco = fragmento['soluciones']['huecos'][0]['definicion']
    muro = fragmento['soluciones']['muros'][0]['definicion']
    assert tipologias.normalizar('hueco', hueco)['values'] == hueco['values']
    assert tipologias.normalizar('muro', muro) == muro
    assert {clave: hueco['values'][clave] for clave in ('he_uh', 'he_clase_aire', 'he_fraccion_vidrio', 'he_g_vidrio')} == {
        'he_uh': 1.4, 'he_clase_aire': 4, 'he_fraccion_vidrio': 0.75, 'he_g_vidrio': 0.55,
    }
    assert all(muro[c] for c in ('resistencia_fuego', 'reaccion_fuego', 'reaccion_camara'))
