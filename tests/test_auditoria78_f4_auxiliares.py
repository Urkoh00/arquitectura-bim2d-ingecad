# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: reutiliza auxiliares sin módulos parciales ni mezclar carpetas.
import importlib.machinery
import importlib.util
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
AUXILIARES = ('_arq_edit', '_arq_virtuales', '_arq_virtuales_escena',
              '_arq_revision', '_arq_metrado', '_arq_presentacion')


def cargar(ruta, nombre):
    especificacion = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


@pytest.fixture
def extension(tmp_path):
    carpeta = tmp_path / 'extension'
    carpeta.mkdir()
    for nombre in ('arquitectura_bim', *AUXILIARES):
        shutil.copy2(RAIZ / 'arquitectura_ingetrazo' / (nombre + '.py'), carpeta)
    return cargar(carpeta / 'arquitectura_bim.py', 'extension_prueba')


@pytest.mark.parametrize('nombre', AUXILIARES)
def test_un_solo_codigo_auxiliar_registrado_por_carpeta(extension, monkeypatch, nombre):
    ejecutar = importlib.machinery.SourceFileLoader.exec_module
    ejecuciones = []

    def contar(cargador, modulo):
        if Path(cargador.path).stem == nombre:
            ejecuciones.append(modulo)
        return ejecutar(cargador, modulo)

    monkeypatch.setattr(importlib.machinery.SourceFileLoader, 'exec_module', contar)
    primero = extension._auxiliar_revision(nombre)
    assert extension._auxiliar_revision(nombre) is primero
    assert ejecuciones == [primero]
    assert sys.modules[primero.__name__] is primero


def test_edicion_y_revision_reutilizan_la_misma_carga(extension):
    assert extension.__import_edit() is extension._auxiliar_revision('_arq_edit')


@pytest.mark.parametrize('error', [SyntaxError, ImportError, RuntimeError])
def test_fallo_no_deja_modulo_parcial_y_permite_reintentar(extension, monkeypatch, error):
    ejecutar = importlib.machinery.SourceFileLoader.exec_module
    fallidos = []

    def fallar_una_vez(cargador, modulo):
        ejecutar(cargador, modulo)
        if Path(cargador.path).stem == '_arq_virtuales' and not fallidos:
            modulo.incompleto = True
            fallidos.append(modulo)
            raise error('Fallo inducido de la carga')

    monkeypatch.setattr(importlib.machinery.SourceFileLoader, 'exec_module', fallar_una_vez)
    with pytest.raises(error, match='Fallo inducido'):
        extension._auxiliar_revision('_arq_virtuales')
    assert sys.modules.get(fallidos[0].__name__) is not fallidos[0]
    correcto = extension._auxiliar_revision('_arq_virtuales')
    assert not hasattr(correcto, 'incompleto')
    assert extension._auxiliar_revision('_arq_virtuales') is correcto


def test_aliases_de_la_extension_comparten_codigo_sin_depender_de_la_instalacion(extension):
    otro = cargar(extension.__file__, 'otra_ventana')
    assert extension.__import_edit() is otro.__import_edit()


def test_carpetas_distintas_no_mezclan_sus_auxiliares(extension, tmp_path):
    carpeta = tmp_path / 'otra_extension'
    shutil.copytree(
        Path(extension.__file__).parent, carpeta,
        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'),
    )
    otro = cargar(carpeta / 'arquitectura_bim.py', 'otra_instalacion')
    primero = extension._auxiliar_revision('_arq_virtuales')
    segundo = otro._auxiliar_revision('_arq_virtuales')
    assert primero is not segundo
    assert Path(primero.__file__).parent != Path(segundo.__file__).parent


def test_caliente_no_vuelve_a_ejecutar_archivos(extension, monkeypatch):
    primero = extension.__import_edit()

    def prohibir(*_):
        raise AssertionError('No debe ejecutar de nuevo el auxiliar')

    monkeypatch.setattr(importlib.machinery.SourceFileLoader, 'exec_module', prohibir)
    assert extension.__import_edit() is primero


def test_codigo_con_anotaciones_resuelve_su_modulo(extension):
    ruta = Path(extension.__file__).with_name('_arq_virtuales.py')
    ruta.write_text('from __future__ import annotations\n'
                    'from dataclasses import dataclass\n'
                    '@dataclass\nclass Registro:\n    altura: float\n')
    modulo = extension._auxiliar_revision('_arq_virtuales')
    assert modulo.Registro(3).altura == 3
    assert sys.modules[modulo.Registro.__module__] is modulo


def test_importacion_simultanea_no_devuelve_modulos_sin_terminar(extension, monkeypatch):
    ejecutar = importlib.machinery.SourceFileLoader.exec_module
    ejecuciones = []

    def lento(cargador, modulo):
        if Path(cargador.path).stem == '_arq_virtuales':
            ejecuciones.append(modulo)
            time.sleep(0.02)
        ejecutar(cargador, modulo)
        modulo.terminado = True

    monkeypatch.setattr(importlib.machinery.SourceFileLoader, 'exec_module', lento)
    with ThreadPoolExecutor(max_workers=4) as grupo:
        modulos = list(grupo.map(
            lambda _: extension._auxiliar_revision('_arq_virtuales'), range(4)))
    assert len(ejecuciones) == 1
    assert all(m is modulos[0] and m.terminado for m in modulos)
