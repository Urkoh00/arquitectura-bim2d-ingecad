# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la ruta escrita y la ficha usan el mismo importador, fuera del perfil publicado.
import importlib
import importlib.util
import json
import sys
from types import SimpleNamespace

import pytest
from core.plugins import PluginContext
from PySide6.QtWidgets import QFileDialog

from tests import test_fichas as fichas
from tests import test_ingecad_integration as integracion
from tests.aceptacion_planos2d import RAIZ, Sesion, comprobar_deshacer, estado
from tests.escenarios_r27 import modulo
from tests.test_r45_lectura import minimo

qt = fichas.qt
plugin = integracion.plugin

@pytest.fixture
def contexto(plugin):
    sesion = Sesion(plugin)
    host = SimpleNamespace(document=sesion.document, history=sesion.history,
                           tools=SimpleNamespace(_execute=sesion.history.execute))
    return sesion, PluginContext(host=host, echo=sesion.salida.append)


def test_variante_con_guion_recibe_ruta_con_espacios_sin_selectores(
    plugin, qt, contexto, monkeypatch, tmp_path
):
    sesion, _ctx = contexto
    ruta = tmp_path / 'una planta con espacios.json'
    ruta.write_text(json.dumps(minimo()))

    def prohibido(*_args, **_kwargs):
        pytest.fail('La variante textual abrió un selector')

    monkeypatch.setattr(QFileDialog, 'getOpenFileName', prohibido)
    herramienta = sesion.herramienta('-ARQIMPORTAPLANTAGEN')
    comprobar_deshacer(sesion, lambda: herramienta.on_option(str(ruta)))
    assert len(sesion.entidades('wall')) == 5
    assert len(sesion.entidades('space')) == 3


def test_orden_con_ruta_no_abre_dialogo_y_comparte_motor(plugin, contexto, monkeypatch, tmp_path):
    sesion, ctx = contexto
    ruta = tmp_path / 'planta.json'
    ruta.write_text(json.dumps(minimo()))

    def prohibido(*_args, **_kwargs):
        pytest.fail('La ruta explícita abrió un selector')

    monkeypatch.setattr(QFileDialog, 'getOpenFileName', prohibido)
    informes = []
    comprobar_deshacer(sesion, lambda: informes.append(
        plugin.commands['ARQIMPORTAPLANTAGEN'](ctx, str(ruta))))
    assert informes[0].aplicado
    assert any('5 muros' in texto for texto in sesion.salida)


def test_selector_normal_usa_el_mismo_importador(plugin, qt, contexto, monkeypatch, tmp_path):
    sesion, ctx = contexto
    ruta = tmp_path / 'planta.json'
    ruta.write_text(json.dumps(minimo()))
    dialogos = modulo(plugin, 'bim_dialogs')
    monkeypatch.setattr(dialogos, 'available', lambda _ctx: True)
    llamadas = []

    def elegir(*args, **kwargs):
        llamadas.append(True)
        return str(ruta), ''

    monkeypatch.setattr(QFileDialog, 'getOpenFileName', elegir)
    comprobar_deshacer(sesion, lambda: plugin.commands['ARQIMPORTAPLANTAGEN'](ctx))
    assert llamadas == [True]
    assert len(sesion.entidades('space')) == 3


def test_json_invalido_informa_y_no_ocupa_historial(plugin, contexto, tmp_path):
    sesion, ctx = contexto
    antes = estado(sesion)
    profundidad = sesion.history.depth
    ruta = tmp_path / 'roto.json'
    ruta.write_text('{')
    resultado = plugin.commands['ARQIMPORTAPLANTAGEN'](ctx, str(ruta))
    assert not resultado.aplicado
    assert estado(sesion) == antes
    assert sesion.history.depth == profundidad
    assert any('JSON' in linea for linea in sesion.salida)


def test_planos_no_ofrece_ni_ejecuta_la_orden(monkeypatch):
    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    nombre = 'r45_perfil_planos'
    descripcion = importlib.util.spec_from_file_location(
        nombre, RAIZ / 'arquitectura_ingecad/__init__.py',
        submodule_search_locations=[str(RAIZ / 'arquitectura_ingecad')])
    paquete = importlib.util.module_from_spec(descripcion)
    sys.modules[nombre] = paquete
    descripcion.loader.exec_module(paquete)
    spec = paquete.PLUGIN
    perfiles = sys.modules[nombre + '.perfiles']
    assert perfiles.PUBLICADOS == perfiles.ORDEN
    assert perfiles.minimo_de('ARQIMPORTAPLANTAGEN') == perfiles.BIM
    assert not perfiles.disponible('-ARQIMPORTAPLANTAGEN')
    assert '-ARQIMPORTAPLANTAGEN' not in spec.tools
    sesion = Sesion(spec)
    antes = estado(sesion)
    spec.commands['ARQIMPORTAPLANTAGEN'](sesion.ctx, 'no_leer.json')
    assert estado(sesion) == antes
    assert any('perfil activo' in linea for linea in sesion.salida)

    def ordenes(entradas):
        for entrada in entradas:
            if hasattr(entrada, 'items'):
                yield from ordenes(entrada.items)
            elif getattr(entrada, 'command', None):
                yield entrada.command
    assert 'ARQIMPORTAPLANTAGEN' not in set(ordenes(spec.menu))
    ayuda = importlib.import_module(nombre + '.ayuda')
    assert not any('ARQIMPORTAPLANTAGEN' in linea for linea in ayuda.texto(spec.version))


def test_cancelar_selector_conserva_el_dibujo(plugin, qt, contexto, monkeypatch):
    sesion, ctx = contexto
    monkeypatch.setattr(modulo(plugin, 'bim_dialogs'), 'available', lambda _ctx: True)
    monkeypatch.setattr(QFileDialog, 'getOpenFileName', lambda *_a, **_k: ('', ''))
    antes = estado(sesion)
    profundidad = sesion.history.depth
    assert plugin.commands['ARQIMPORTAPLANTAGEN'](ctx) is None
    assert estado(sesion) == antes
    assert sesion.history.depth == profundidad
