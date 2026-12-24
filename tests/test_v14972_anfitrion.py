# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: accesos del adaptador presentes, ausentes y aislados por AST del resto del plugin.
import ast
import builtins
from pathlib import Path
from types import SimpleNamespace

import pytest

from arquitectura_ingecad import anfitrion as A
from tests.test_fichas import qt


def test_cursor_y_decorador_con_y_sin_controlador():
    class Controlador:
        current_prompt = 'Texto completo'

        def mostrar(self, texto):
            self.current_prompt = texto

    controlador = Controlador()
    contexto = SimpleNamespace(prompt=controlador.mostrar)
    assert A.acortar_cursor(contexto, lambda texto: texto[:5])
    assert controlador.current_prompt == 'Texto'
    assert not A.acortar_cursor(SimpleNamespace(prompt=lambda texto: None), str)
    assert not A.acortar_cursor(None, str)

    class Herramienta:
        ctx = contexto

        def prompt(self):
            self.ctx.prompt('Una pregunta completa')

    assert A.adaptar_prompt(Herramienta, lambda texto: texto[:3]) is Herramienta
    adaptado = Herramienta.prompt
    A.adaptar_prompt(Herramienta, str)
    assert Herramienta.prompt is adaptado
    Herramienta().prompt()
    assert controlador.current_prompt == 'Una'
    assert A.adaptar_prompt(object, str) is object


def test_texto_escrito_sin_autocompletado_y_degradaciones():
    assert A.texto_tecleado(SimpleNamespace(_typed_text=lambda: 'tipo', text=lambda: 'TIPOLOGIAS')) == 'tipo'
    assert A.texto_tecleado(SimpleNamespace(text=lambda: 'texto')) == 'texto'
    assert A.texto_tecleado(None) == ''

    def destruido():
        raise RuntimeError('Control destruido')

    assert A.texto_tecleado(SimpleNamespace(_typed_text=destruido)) == ''


def test_historial_con_y_sin_metodo_enlazado():
    from core.commands import History
    from core.document import Document

    historial = History(Document.new())
    assert A.historial_del_contexto(SimpleNamespace(execute=historial.execute)) is historial
    contexto = SimpleNamespace(services=SimpleNamespace(window=SimpleNamespace(history=historial)))
    assert A.historial_del_contexto(contexto) is historial
    assert A.historial_del_contexto(SimpleNamespace(execute=lambda orden: None)) is None
    assert A.historial_del_contexto(None) is None


def test_filtros_reales_y_ausencia_de_aplicacion(qt, monkeypatch):
    from PySide6.QtCore import QObject

    filtro = QObject()
    assert A.instalar_filtro_global(filtro, '_arq_prueba_72')
    assert A.filtro_global('_arq_prueba_72') is filtro
    assert A.retirar_filtro_global(filtro, '_arq_prueba_72')
    assert A.filtro_global('_arq_prueba_72') is None
    assert not A.instalar_filtro(None, filtro)
    assert not A.retirar_filtro(None, filtro)
    monkeypatch.setattr(A, 'aplicacion_qt', lambda: None)
    assert not A.instalar_filtro_global(filtro)
    assert not A.retirar_filtro_global(filtro)
    assert A.filtro_global('_arq_prueba_72') is None


def test_identificacion_de_menu_con_y_sin_estructura_esperada(qt):
    from PySide6.QtWidgets import QMenu, QWidget

    ventana = QWidget()
    menu = QMenu(ventana)
    assert A.es_menu(menu)
    assert not A.es_menu_contextual(menu, ventana)
    menu.addMenu('Submenú')
    assert A.es_menu_contextual(menu, ventana)
    assert not A.es_menu_contextual(menu, None)
    assert not A.es_menu_contextual(ventana, ventana)
    assert not A.es_menu_contextual(menu, QWidget())


def test_impresion_presente_y_modulo_ausente(qt, monkeypatch):
    from PySide6.QtWidgets import QDialog, QWidget
    import views.print_dialog

    ventana = QWidget()
    dialogo = QDialog(ventana)
    # Se controla solo el tipo importado; no se sustituye el anfitrión de las pruebas de integración.
    monkeypatch.setattr(views.print_dialog, 'PrintDialog', QDialog)
    assert A.es_dialogo_impresion(dialogo, ventana)
    assert not A.es_dialogo_impresion(dialogo, None)
    assert not A.es_dialogo_impresion(ventana, ventana)
    importar = builtins.__import__

    def sin_impresion(nombre, *argumentos, **opciones):
        if nombre == 'views.print_dialog':
            raise ImportError('API ausente')
        return importar(nombre, *argumentos, **opciones)

    monkeypatch.setattr(builtins, '__import__', sin_impresion)
    assert not A.es_dialogo_impresion(dialogo, ventana)


def test_tabulador_y_refresco_opcionales(monkeypatch):
    from tools.base import Tool

    monkeypatch.setattr(Tool, 'on_tab', lambda self: None, raising=False)
    assert A.ofrece_tabulador()
    monkeypatch.delattr(Tool, 'on_tab')
    assert not A.ofrece_tabulador()
    llamadas = []
    assert A.refrescar_previsualizacion(SimpleNamespace(_preview_now=lambda: llamadas.append(True)))
    assert llamadas == [True]
    assert not A.refrescar_previsualizacion(None)


def test_internos_del_anfitrion_solo_en_el_adaptador():
    raiz = Path(__file__).resolve().parents[1] / 'arquitectura_ingecad'
    internos = {'__self__', '_typed_text', 'current_prompt', '_preview_now'}
    filtros = {'impresion_arq.py', 'menu_contextual.py', 'tabulador.py'}
    infracciones = []
    for ruta in raiz.rglob('*.py'):
        if ruta.name == 'anfitrion.py':
            continue
        for nodo in ast.walk(ast.parse(ruta.read_text())):
            if isinstance(nodo, ast.Attribute) and nodo.attr in internos:
                infracciones.append((ruta.name, nodo.lineno, nodo.attr))
            if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name) and nodo.func.id == 'getattr':
                if len(nodo.args) > 1 and isinstance(nodo.args[1], ast.Constant) and nodo.args[1].value in internos:
                    infracciones.append((ruta.name, nodo.lineno, nodo.args[1].value))
            if isinstance(nodo, ast.ImportFrom) and nodo.module == 'views.print_dialog':
                infracciones.append((ruta.name, nodo.lineno, nodo.module))
            if (ruta.name in filtros and isinstance(nodo, ast.Attribute)
                    and nodo.attr in {'installEventFilter', 'removeEventFilter'}):
                infracciones.append((ruta.name, nodo.lineno, nodo.attr))
    assert infracciones == []
