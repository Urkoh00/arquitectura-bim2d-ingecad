# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los lectores rechazan entradas ambiguas y la escritura conserva el destino ante fallos.
import json
import os
import zipfile
from pathlib import Path

import pytest

from tests.test_ingecad_integration import plugin


@pytest.mark.parametrize('nombre', ['biblioteca_termica', 'catalogo_constructivo'])
@pytest.mark.parametrize('caso', ['duplicado', 'lista', 'grande'])
def test_catalogos_rechazan_entrada_ambigua_o_sin_tope(plugin, tmp_path, nombre, caso):
    import importlib

    modulo = importlib.import_module('arquitectura_ingecad.' + nombre)
    ruta = tmp_path / 'catalogo.json'
    contenido = '{"formato":"incorrecto","formato":' + json.dumps(modulo.FORMATO) + '}'
    if caso == 'lista':
        contenido = '[]'
    if caso == 'grande':
        contenido = json.dumps({'formato': modulo.FORMATO}) + ' ' * (64 * 1024 * 1024)
    ruta.write_text(contenido, encoding='utf-8')
    with pytest.raises(ValueError):
        modulo.cargar(ruta)


@pytest.mark.parametrize('nombre,variable,clave,defecto', [
    ('bim_export', 'ARQ_CONFIG_EXPORTACION', 'salida', 'arqbim'),
    ('clima_referencia', 'ARQ_CONFIG_CLIMAS', 'carpeta', ''),
    ('mediciones', 'ARQ_CONFIG_MEDICIONES', 'base', ''),
])
@pytest.mark.parametrize('contenido', ['duplicado', 'lista', 'objeto', 'numero'])
def test_preferencias_duplicadas_no_eligen_el_ultimo_valor(
        plugin, tmp_path, monkeypatch, nombre, variable, clave, defecto, contenido):
    import importlib

    modulo = importlib.import_module('arquitectura_ingecad.' + nombre)
    ruta = tmp_path / 'preferencias.json'
    texto = '{"' + clave + '":"uno","' + clave + '":"ifc"}'
    if contenido != 'duplicado':
        valor = {'lista': [], 'objeto': {}, 'numero': 12}[contenido]
        texto = json.dumps({clave: valor})
    ruta.write_text(texto, encoding='utf-8')
    monkeypatch.setenv(variable, str(ruta))
    funcion = {'bim_export': 'salida_preferida', 'clima_referencia': 'carpeta',
               'mediciones': 'ruta_base'}[nombre]
    assert getattr(modulo, funcion)() == defecto


def test_bc3_comprueba_los_bytes_aunque_el_fichero_crezca(plugin, tmp_path, monkeypatch):
    from arquitectura_ingecad import bc3

    ruta = tmp_path / 'base.bc3'
    ruta.write_bytes(b'~C|UNO|m|Partida|1|0|0|\r\n' + b' ' * 128)
    stat_original = Path.stat

    def tamano_anterior(archivo, *args, **kwargs):
        datos = stat_original(archivo, *args, **kwargs)
        if archivo == ruta:
            campos = list(datos)
            campos[6] = 1
            return os.stat_result(campos)
        return datos

    monkeypatch.setattr(bc3, 'MAXIMO', 64)
    monkeypatch.setattr(Path, 'stat', tamano_anterior)
    with pytest.raises(ValueError, match='tope'):
        bc3.leer(ruta)


def test_zip_del_catalogo_se_abre_desde_disco(plugin, tmp_path, monkeypatch):
    from arquitectura_ingecad import catalogo_constructivo as catalogo
    from arquitectura_ingecad import lectura_acotada

    ruta = tmp_path / 'catalogo.zip'
    with zipfile.ZipFile(ruta, 'w') as archivo:
        archivo.writestr('solucion.ifc', b'ISO-10303-21;')
    original = lectura_acotada.leer_fichero

    def solo_miembros(archivo, *args, **kwargs):
        assert Path(archivo) != ruta, 'No debe cargar todo el ZIP en memoria'
        return original(archivo, *args, **kwargs)

    monkeypatch.setattr(lectura_acotada, 'leer_fichero', solo_miembros)
    assert list(catalogo._ficheros(ruta)) == [('catalogo.zip/solucion.ifc', b'ISO-10303-21;')]


def test_contrato_ingetrazo_rechaza_claves_duplicadas_antes_de_validar(tmp_path, monkeypatch):
    from arquitectura_ingetrazo import arquitectura_bim as extension

    ruta = tmp_path / 'modelo.arqbim'
    ruta.write_text('{"elements":[],"elements":[]}', encoding='utf-8')
    monkeypatch.setattr(extension, 'validate_contract', lambda datos: datos)
    with pytest.raises(ValueError, match='duplicada'):
        extension.read_contract(ruta)


@pytest.mark.parametrize('texto', ['NaN', 'Infinity', '-Infinity', '1e999'])
def test_json_no_admite_desbordamiento_a_infinito(plugin, texto):
    from arquitectura_ingecad.lectura_acotada import json_acotado

    with pytest.raises(ValueError, match='finito'):
        json_acotado('{"valor":' + texto + '}')


@pytest.mark.parametrize('fallo', [False, True])
def test_sincronizar_temporal_antes_de_sustituir(plugin, tmp_path, monkeypatch, fallo):
    from arquitectura_ingecad import escritura

    destino = tmp_path / 'resultado.json'
    destino.write_bytes(b'anterior')
    operaciones = []
    sustituir = os.replace

    def sincronizar(descriptor):
        assert os.fstat(descriptor).st_size == 5
        temporal = next(tmp_path.glob('.resultado.json.*.tmp'))
        assert temporal.read_bytes() == b'nuevo'
        operaciones.append('fsync')
        if fallo:
            raise OSError('Disco no disponible')

    def reemplazar(origen, ruta):
        assert operaciones == ['fsync']
        operaciones.append('replace')
        sustituir(origen, ruta)

    monkeypatch.setattr(escritura.os, 'fsync', sincronizar)
    monkeypatch.setattr(escritura.os, 'replace', reemplazar)
    if fallo:
        with pytest.raises(OSError, match='Disco'):
            with escritura.abrir_atomico(destino, binario=True) as archivo:
                archivo.write(b'nuevo')
        assert destino.read_bytes() == b'anterior'
        assert operaciones == ['fsync']
    else:
        with escritura.abrir_atomico(destino, binario=True) as archivo:
            archivo.write(b'nuevo')
        assert destino.read_bytes() == b'nuevo'
        assert operaciones == ['fsync', 'replace']
    assert sorted(p.name for p in tmp_path.iterdir()) == ['resultado.json']


def test_diagnostico_guarda_solo_el_nombre_del_fichero(plugin):
    from arquitectura_ingecad import incidencias_ejecucion as incidencias

    incidencias.limpiar()
    try:
        raise ValueError('Entrada inválida')
    except ValueError as error:
        incidencias.registrar('prueba', error)
    dato = incidencias.consultar()[-1]
    assert dato['fichero'] == Path(__file__).name
    incidencias.registrar('sin traza', ValueError('Sin lanzar'))
    assert incidencias.consultar()[-1]['fichero'] is None
    incidencias.limpiar()


def test_importar_tipos_limita_el_csv_antes_de_cambiar_el_dibujo(plugin, tmp_path, monkeypatch):
    from types import SimpleNamespace
    from tests.test_wall_tools import Session
    from tests.escenarios_r27 import modulo

    sesion = Session(plugin)
    parametros = modulo(plugin, 'parameters_arq')
    lectura_acotada = modulo(plugin, 'lectura_acotada')
    antes = parametros.load_defaults(sesion.document)
    ruta = tmp_path / 'tipos.csv'
    ruta.write_text('Nombre;Espesor;Material\nNuevo;0.2;Material\n', encoding='utf-8')
    llamadas = []

    def rechazar(archivo, maximo):
        llamadas.append((archivo, maximo))
        raise ValueError('Archivo demasiado grande')

    monkeypatch.setattr(lectura_acotada, 'leer_fichero', rechazar)
    contexto = SimpleNamespace(document=sesion.document, execute=sesion.history.execute,
                               echo=sesion.out.append, sin_dialogos=True)
    parametros.tipos_muro(contexto, 'importar', str(ruta))
    assert llamadas == [(str(ruta), 8 * 1024 * 1024)], sesion.out
    assert parametros.load_defaults(sesion.document) == antes
    assert any('demasiado grande' in linea for linea in sesion.out)


def test_importar_gml_acotado_no_cambia_la_ficha_ante_un_rechazo(
        plugin, tmp_path, monkeypatch):
    from types import SimpleNamespace
    from tests.test_v14927_enclaves import Sesion, PARCELA
    from arquitectura_ingecad import lectura_acotada
    from arquitectura_ingecad.parcelario_ficha import formulario
    from PySide6.QtWidgets import QApplication

    aplicacion = QApplication.instance() or QApplication([])
    llamadas = []

    def rechazar(archivo, maximo):
        llamadas.append((archivo, maximo))
        raise ValueError('GML demasiado grande')

    monkeypatch.setattr(lectura_acotada, 'leer_fichero', rechazar)
    with Sesion() as sesion:
        parcela = sesion.d.doc.modelspace().add_lwpolyline(PARCELA, close=True)
        contexto = SimpleNamespace(document=sesion.d, services=None, window=None, echo=print)
        ficha, leer = formulario(contexto, [(parcela, PARCELA)])
        antes = leer()
        ruta = str(tmp_path / 'parcela.gml')
        ficha._arq['importar'](nombre=ruta)
        assert llamadas == [(ruta, 32 * 1024 * 1024)]
        assert 'demasiado grande' in ficha._arq['mensaje'].text()
        assert leer() == antes
        ficha.deleteLater()
