# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: inventario de opciones anunciadas y alias de los handlers, contrastado con IngeCAD.
import ast
from dataclasses import dataclass
import inspect
from pathlib import Path

from core import osnap
from core.i18n.keywords import options


@dataclass(frozen=True)
class Opcion:
    archivo: str
    linea: int
    procedencia: str
    palabra: str


def reservadas():
    # La tabla se lee del anfitrión instalado: no se mantiene una segunda lista del plugin.
    arbol = ast.parse(inspect.getsource(osnap))
    nombres = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Assign) and any(isinstance(destino, ast.Name)
                                                and destino.id == '_FULL_NAMES'
                                                for destino in nodo.targets):
            nombres.update(ast.literal_eval(nodo.value).values())
    funcion = ast.parse(inspect.getsource(osnap.override_from_text))
    nombres.update(nodo.value for nodo in ast.walk(funcion)
                   if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str)
                   and nodo.value.isalpha() and nodo.value.isupper())
    palabras = {nombre[:longitud] for nombre in nombres
                for longitud in range(3, len(nombre) + 1)}
    palabras.update(modo.key for modo in osnap.MODES)
    return frozenset(palabra for palabra in palabras
                     if osnap.override_from_text(palabra) is not None)


def inventariar(texto, archivo='<ejemplo>'):
    arbol = ast.parse(texto)
    resultado = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
            # También recoge las preguntas guardadas en diccionarios y las partes de f-strings.
            if '[' in nodo.value and ']' in nodo.value and '\n' not in nodo.value:
                for opcion in options(nodo.value, nodo.value):
                    for palabra in opcion.accepts:
                        resultado.add(Opcion(archivo, nodo.lineno, 'pregunta', palabra))
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and nodo.name in (
                'on_option', '_set'):
            # Los alias aceptados pueden no anunciarse en el prompt. Los nombres de campos
            # ajenos al handler no son opciones: por ejemplo, el dato DXF «end» de una cota.
            for literal in ast.walk(nodo):
                if isinstance(literal, ast.Constant) and isinstance(literal.value, str):
                    palabra = literal.value.strip()
                    if palabra and palabra.replace('_', '').isalpha():
                        resultado.add(Opcion(archivo, literal.lineno, 'handler', palabra))
    return sorted(resultado, key=lambda dato: (dato.archivo, dato.linea, dato.palabra))


def inventario_plugin(carpeta):
    resultado = []
    # Se incluyen módulos auxiliares y órdenes de los otros perfiles, aunque no estén
    # presentes en el menú de Planos 2D. No se cargan catálogos ni dibujos del usuario.
    for archivo in sorted(Path(carpeta).glob('*.py')):
        resultado.extend(inventariar(archivo.read_text(encoding='utf-8'), archivo.name))
    return resultado


def coincidencias(opciones):
    palabras = reservadas()
    return [opcion for opcion in opciones if opcion.palabra.upper().lstrip('_') in palabras
            or osnap.override_from_text(opcion.palabra) is not None]
