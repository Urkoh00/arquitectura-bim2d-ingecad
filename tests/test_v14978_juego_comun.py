# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: regenera los datos comunes y los contrasta con lectores y validadores independientes.
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import ifcopenshell
import ifcopenshell.util.element
import ifcopenshell.validate
import pytest

from arquitectura_ingecad import expediente, lectura_acotada

RAIZ = Path(__file__).resolve().parents[1]
JUEGO = RAIZ / 'docs/juego_comun'
CASOS = (
    '01_vivienda', '02_edificio_dbhr', '03_unidades_m', '04_unidades_mm',
    '05_ausencias_y_cero', '06_sin_funcion', '07_estados_no_cumplidos',
    '08_claves_repetidas', '09_nan', '10_truncado', '11_tamano_excedido',
)


def esperado(nombre):
    return lectura_acotada.leer_json(JUEGO / nombre / 'ESPERADO.json', lectura_acotada.MIB)


def fichero(nombre, dato):
    ruta = (JUEGO / nombre / dato['fichero']).resolve()
    assert ruta.is_relative_to(JUEGO.resolve())
    assert hashlib.sha256(ruta.read_bytes()).hexdigest() == dato['sha256']
    return ruta


def valor_en(datos, ruta):
    for campo in ruta.strip('/').split('/'):
        datos = datos[int(campo)] if isinstance(datos, list) else datos[campo]
    return datos


def test_juego_completo_pequeno_y_con_lectura_documentada():
    assert JUEGO.is_dir()
    assert (JUEGO / 'LEEME.md').is_file()
    assert {p.parent.name for p in JUEGO.glob('*/ESPERADO.json')} == set(CASOS)
    assert sum(p.stat().st_size for p in JUEGO.rglob('*') if p.is_file()) < lectura_acotada.MIB


@pytest.mark.parametrize('nombre', CASOS)
def test_cada_caso_pasa_por_los_lectores_y_validadores_propios(nombre):
    datos = esperado(nombre)
    if datos['resultado'] == 'rechazar':
        ruta = fichero(nombre, datos)
        with pytest.raises(ValueError, match=datos['error']['contiene']):
            entrada = lectura_acotada.leer_fichero(ruta, lectura_acotada.MIB)
            if datos['formato'] == 'arqexp+gzip':
                entrada = lectura_acotada.descomprimir_gzip(entrada, datos['maximo_descomprimido'])
            lectura_acotada.json_acotado(entrada.decode('utf-8'))
        return
    ruta = fichero(nombre, datos['arqexp'])
    contrato = lectura_acotada.leer_json(ruta, lectura_acotada.MIB)
    assert expediente.validar(contrato) == []
    if 'huella_modelo' in datos:
        assert contrato['huella_modelo'] == datos['huella_modelo']
        assert contrato['huella_contenido'] == datos['huella_contenido']
    if 'superficies' in datos:
        assert contrato['superficies'] == datos['superficies']
    if 'estados' in datos:
        assert {f['clave']: f['estado'] for f in contrato['comprobaciones']} == datos['estados']
    for ausencia in datos.get('ausencias', []):
        assert valor_en(contrato, ausencia['ruta']) is None
        assert valor_en(contrato, ausencia['ruta_motivo']) == ausencia['motivo']
        assert ausencia['motivo']
    for cero in datos.get('ceros_declarados', []):
        assert valor_en(contrato, cero['ruta']) == 0
        assert valor_en(contrato, cero['ruta']) is not None
    if nombre == '07_estados_no_cumplidos':
        assert {'PENDIENTE', 'NO COMPROBADO'} <= set(datos['estados'].values())
        assert datos['puede_declararse_cumple'] is False
    if 'ifc' not in datos:
        return
    modelo = ifcopenshell.open(str(fichero(nombre, datos['ifc'])))
    registro = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(modelo, registro, express_rules=True)
    assert registro.statements == []
    proyecto, = modelo.by_type('IfcProject')
    procedencia = ifcopenshell.util.element.get_psets(proyecto)['ARQ_Origen']
    assert procedencia['HuellaModelo'] == contrato['huella_modelo']
    assert procedencia['EsquemaExpediente'] == expediente.ESQUEMA
    for guid, elemento in datos['elementos'].items():
        entidad = modelo.by_guid(guid)
        assert entidad.is_a() == elemento['clase']
        grupos = ifcopenshell.util.element.get_psets(entidad, qtos_only=True)
        cantidades = {k: v for g in grupos.values() for k, v in g.items() if k != 'id'}
        assert cantidades == elemento['cantidades']
        propiedades = ifcopenshell.util.element.get_psets(entidad).get('ARQ_Partidas', {})
        for partida in elemento['partidas']:
            prefijo = partida['prefijo']
            assert propiedades[prefijo + '_Codigo'] == partida['codigo']
            assert propiedades[prefijo + '_Unidad'] == partida['unidad']
            assert propiedades.get(prefijo + '_Funcion') == partida['funcion']
            if partida['funcion'] is None:
                assert partida['medible'] is False and partida['motivo']


def test_m_y_mm_conservan_identidades_cantidades_y_superficies():
    metros = esperado('03_unidades_m')
    milimetros = esperado('04_unidades_mm')
    assert metros['unidades_origen'] == 'm'
    assert milimetros['unidades_origen'] == 'mm'
    assert metros['elementos'] == milimetros['elementos']
    assert metros['superficies'] == milimetros['superficies']
    assert metros['superficies']['totales']['useful_interior'] == 21.5625
    assert metros['superficies']['totales']['construida'] == 26.5625


def test_si_falta_la_funcion_no_se_sustituye_por_suelo_ni_por_cero():
    datos = esperado('06_sin_funcion')
    sin_funcion = [p for e in datos['elementos'].values()
                   for p in e['partidas'] if p['funcion'] is None]
    assert len(sin_funcion) == 1
    assert sin_funcion[0]['medible'] is False
    assert sin_funcion[0]['motivo']


@pytest.mark.lenta
def test_regenerar_coincide_byte_a_byte_sin_tocar_los_publicados(tmp_path):
    salida = tmp_path / 'juego'
    proceso = subprocess.run(
        [sys.executable, '-X', 'utf8', str(RAIZ / 'scripts/generar_juego_comun.py'),
         '--ingecad', os.environ['INGECAD_SRC'], '--salida', str(salida)],
        capture_output=True, text=True, encoding='utf-8', timeout=240, check=False,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    publicados = {p.relative_to(JUEGO) for p in JUEGO.rglob('*') if p.is_file()}
    regenerados = {p.relative_to(salida) for p in salida.rglob('*') if p.is_file()}
    assert publicados == regenerados
    for nombre in sorted(publicados):
        assert (JUEGO / nombre).read_bytes() == (salida / nombre).read_bytes(), nombre
