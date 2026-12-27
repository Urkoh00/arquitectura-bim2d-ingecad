# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: impide imports de anfitriones al cargar arq_shared y comprueba la edición pura de IngeTrazo.
import ast
import builtins
from pathlib import Path

import pytest

from scripts.bundle_roundtrip import FILES, SOURCE
from tests.test_ingecad_integration import plugin
from tests.test_r12_conversion import module
from tests.test_r21_roundtrip import fixture

PROHIBIDOS = {'PySide6', 'core', 'tools', 'views'}


def imports_del_bundle():
    """Examina también try, if y cuerpos de clase; solo un cuerpo de función es diferido."""
    salida = []

    class Analizar(ast.NodeVisitor):
        def __init__(self, fichero):
            self.fichero = fichero
            self.funciones = []

        def visit_FunctionDef(self, nodo):
            for decorador in nodo.decorator_list:
                self.visit(decorador)
            self.funciones.append(nodo.name)
            for hijo in nodo.body:
                self.visit(hijo)
            self.funciones.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_Import(self, nodo):
            for nombre in nodo.names:
                self.registrar(nodo, nombre.name)

        def visit_ImportFrom(self, nodo):
            if not nodo.level:
                self.registrar(nodo, nodo.module or '')

        def registrar(self, nodo, nombre):
            if nombre.split('.')[0] in PROHIBIDOS:
                salida.append({'fichero': self.fichero, 'linea': nodo.lineno,
                               'funcion': '.'.join(self.funciones), 'import': nombre})

    ficheros = FILES + [str(p.relative_to(SOURCE)) for p in (SOURCE / 'geom').glob('*.py')]
    for fichero in sorted(ficheros):
        Analizar(fichero).visit(ast.parse((SOURCE / fichero).read_text()))
    return salida


def test_imports_al_cargar_prohibidos_sin_importar_el_bundle():
    assert [dato for dato in imports_del_bundle() if not dato['funcion']] == []


@pytest.mark.parametrize('clase,extras', (
    ('window', {}), ('door', {}),
    ('door', {'cabinet': True, 'cabinet_mode': 'nicho', 'niche_depth': 0.2,
              'operation': 'SLIDING', 'leaves': 2}),
))
def test_propuesta_y_geometria_de_ingetrazo_no_ejecutan_imports_del_editor(plugin, monkeypatch, clase, extras):
    from arquitectura_ingetrazo import _arq_edit

    sesion, _contexto, _muro, hueco = fixture(plugin, clase, **extras)
    contrato = module(sesion, 'exchange').build(sesion.document.doc)
    importar = builtins.__import__

    def solo_geometria(nombre, globals=None, locals=None, fromlist=(), level=0):
        paquete = (globals or {}).get('__name__', '')
        if paquete.startswith('_arquitectura_shared.') and nombre.split('.')[0] in PROHIBIDOS:
            raise AssertionError(f'La edición compartida intenta cargar {nombre} desde {paquete}')
        return importar(nombre, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, '__import__', solo_geometria)
    modelo = _arq_edit.shared()
    identificador = sesion.meta(hueco)['id']
    propuesta, pendientes = modelo.propose(contrato['roundtrip'], identificador, {'handle_height': 1.5})
    assert not pendientes
    vista = modelo.preview_contract(contrato, propuesta, identificador)
    assert vista['elements']
    assert modelo.changes(contrato['roundtrip'], propuesta)['changes']
