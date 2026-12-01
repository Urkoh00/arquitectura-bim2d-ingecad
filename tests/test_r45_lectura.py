# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrato por ejes, unidades y rechazo defensivo antes de crear entidades.
import json
from copy import deepcopy
from pathlib import Path

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo

cargar_perfil()
DATOS = Path(__file__).parent / 'datos' / 'r45'


def minimo():
    return json.loads((DATOS / 'minimo_sintetico.json').read_text())


def lector():
    return modulo('plantagen_lectura')


def test_lector_admite_el_contrato_minimo_por_ejes():
    resultado = lector().validar(minimo())
    assert resultado.valido
    assert not resultado.avisos
    assert len(resultado.muros) == 5
    assert len(resultado.huecos) == 5
    assert len(resultado.recintos) == 3
    assert len(resultado.separaciones_virtuales) == 1
    puerta = resultado.huecos[0]
    assert puerta['offset'] == pytest.approx(1.5 - 0.9 / 2)
    assert resultado.huecos[-1]['sill'] == 0.9


@pytest.mark.parametrize('campo,valor', [('schema', 'desconocido'),
                                        ('schema_version', '2.0.0'), ('unidades', 'cm')])
def test_cabecera_desconocida_no_activa_importacion(campo, valor):
    datos = minimo()
    datos['cabecera'][campo] = valor
    resultado = lector().validar(datos)
    assert not resultado.valido
    assert resultado.avisos
    assert not resultado.muros


@pytest.mark.parametrize('seccion,campo,valor', [
    ('muros', 'espesor', 0), ('muros', 'altura', -1), ('muros', 'altura', True),
    ('muros', 'cota_base', float('nan')), ('muros', 'espesor', float('inf')),
    ('muros', 'referencia', 'desconocida'), ('muros', 'tipo', 'tipo_no_declarado'),
    ('huecos', 'ancho', 0), ('huecos', 'alto', -1), ('huecos', 'center_s', -1),
    ('huecos', 'center_s', 0.2), ('huecos', 'center_s', 11.9),
    ('huecos', 'muro_id', 'NO_EXISTE'), ('huecos', 'mano', 'desconocida'),
    ('huecos', 'sentido_apertura', 'desconocido'),
    ('recintos', 'uso', 'desconocido'),
])
def test_registro_invalido_se_omite_y_se_informa(seccion, campo, valor):
    datos = minimo()
    datos[seccion][0][campo] = valor
    resultado = lector().validar(datos)
    assert resultado.valido
    assert resultado.omitidos[seccion] >= 1
    assert resultado.avisos
    assert not any(r['id'] == datos[seccion][0]['id'] for r in getattr(resultado, seccion))


def test_eje_degenerado_y_semilla_no_finita_se_informan():
    datos = minimo()
    datos['muros'][0]['eje']['x2'] = 0
    datos['recintos'][0]['semilla']['x'] = float('nan')
    resultado = lector().validar(datos)
    assert resultado.omitidos['muros'] == 1
    assert resultado.omitidos['recintos'] == 1


def test_identificador_duplicado_no_elige_un_registro_arbitrario():
    datos = minimo()
    datos['muros'].append(deepcopy(datos['muros'][0]))
    resultado = lector().validar(datos)
    assert resultado.omitidos['muros'] == 2
    assert not any(r['id'] == 'W001' for r in resultado.muros)


def test_ejemplo_real_informa_los_ocho_anfitriones_inexistentes():
    datos = json.loads((DATOS / 'ejemplo_defensivo.json').read_text())
    ids = {m['id'] for m in datos['muros']}
    huerfanos = {h['id'] for h in datos['huecos'] if h['muro_id'] not in ids}
    assert len(huerfanos) == 8
    resultado = lector().validar(datos)
    assert resultado.valido
    assert all(any(identidad in aviso and 'muro_id' in aviso for aviso in resultado.avisos)
               for identidad in huerfanos)
    assert all(h['muro_id'] in {m['id'] for m in resultado.muros} for h in resultado.huecos)


def test_milimetros_declarados_se_convierten_una_sola_vez():
    datos = minimo()
    datos['cabecera'].update(unidades='mm', altura_muro_m=2700, cota_nivel_m=0)
    for muro in datos['muros']:
        muro['eje'] = {k: v * 1000 for k, v in muro['eje'].items()}
        for clave in ('espesor', 'altura', 'cota_base'):
            muro[clave] *= 1000
    for hueco in datos['huecos']:
        for clave in ('center_s', 'ancho', 'alto', 'alfizar'):
            if clave in hueco:
                hueco[clave] *= 1000
    for recinto in datos['recintos']:
        recinto['semilla'] = {k: v * 1000 for k, v in recinto['semilla'].items()}
        recinto['cota'] *= 1000
    for separacion in datos['separaciones_virtuales']:
        separacion['linea'] = {k: v * 1000 for k, v in separacion['linea'].items()}
    resultado = lector().validar(datos)
    esperado = lector().validar(minimo())
    assert resultado.valido
    assert resultado.muros == esperado.muros
    assert resultado.huecos == esperado.huecos
    assert resultado.recintos == esperado.recintos
    assert resultado.separaciones_virtuales == esperado.separaciones_virtuales
    assert any('mm' in a for a in resultado.avisos)


@pytest.mark.parametrize('texto', ['{', '[]', '{"cabecera":null}',
                                   '{"cabecera":{},"cabecera":{}}', '{"x":NaN}'])
def test_json_no_valido_se_informa_sin_traza(tmp_path, texto):
    ruta = tmp_path / 'entrada.json'
    ruta.write_text(texto)
    resultado = lector().leer(ruta)
    assert not resultado.valido
    assert resultado.avisos


def test_ids_que_solo_difieren_en_espacios_se_detectan_como_duplicados():
    datos = minimo()
    repetido = deepcopy(datos['muros'][0])
    repetido['id'] = ' ' + repetido['id'] + ' '
    datos['muros'].append(repetido)
    resultado = lector().validar(datos)
    assert resultado.omitidos['muros'] == 2


def test_entero_demasiado_grande_se_informa_sin_excepcion():
    datos = minimo()
    datos['muros'][0]['altura'] = 10 ** 1000
    resultado = lector().validar(datos)
    assert resultado.omitidos['muros'] == 1



def test_referencias_normalizan_espacios_igual_que_los_identificadores():
    datos = minimo()
    for seccion in ('muros', 'huecos', 'recintos', 'separaciones_virtuales'):
        for registro in datos[seccion]:
            registro['id'] = ' ' + registro['id'] + ' '
    for hueco in datos['huecos']:
        hueco['muro_id'] = ' ' + hueco['muro_id'] + ' '
    for separacion in datos['separaciones_virtuales']:
        for clave in ('recinto_a', 'recinto_b'):
            separacion[clave] = ' ' + separacion[clave] + ' '
    resultado = lector().validar(datos)
    esperado = lector().validar(minimo())
    assert not resultado.avisos
    assert resultado.muros == esperado.muros
    assert resultado.huecos == esperado.huecos
    assert resultado.recintos == esperado.recintos
    assert resultado.separaciones_virtuales == esperado.separaciones_virtuales


def test_contrato_1_1_0_admite_muro_patio_y_uso_patio():
    # Croquis2D v10.3 emite schema_version 1.1.0, muro_patio y uso patio.
    datos = minimo()
    datos['cabecera']['schema_version'] = '1.1.0'
    datos['muros'][0]['tipo'] = 'muro_patio'
    datos['recintos'][0]['uso'] = 'patio'
    resultado = lector().validar(datos)
    assert resultado.valido, resultado.avisos
    assert not resultado.avisos
    assert sum(resultado.omitidos.values()) == 0
    assert len(resultado.muros) == 5
    assert len(resultado.recintos) == 3
    assert resultado.muros[0]['tipo'] == 'muro_patio'
    assert resultado.recintos[0]['uso'] == 'patio'
