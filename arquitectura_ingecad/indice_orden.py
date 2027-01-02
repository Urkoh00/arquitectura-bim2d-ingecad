# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: índice de lectura que vive solo durante un cálculo y se descarta al terminar la orden.
"""No se utiliza durante escrituras: cada fase de cálculo lee su propio estado.

El contexto permite que los lectores que reciben ``entidad.doc`` compartan el
mismo índice sin sustituir el documento del anfitrión ni sus métodos públicos.
Fuera de ``lectura`` no queda ningún dibujo retenido y se consulta el original.
"""

from collections import defaultdict
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from functools import cached_property, wraps
from inspect import signature
import json

_EN_LECTURA = ContextVar("arq_indice_lectura", default=None)


class IndiceOrden:
    def __init__(self, dibujo):
        self.dibujo = dibujo
        self.entidades = tuple(dibujo.modelspace())
        self.consultas = {}

    @cached_property
    def registros(self):
        from .architectural import metadata

        return tuple((entidad, metadata(entidad) or {}) for entidad in self.entidades)

    @cached_property
    def por_clase(self):
        grupos = defaultdict(list)
        for entidad, datos in self.registros:
            clase = datos.get("kind")
            if isinstance(clase, str):
                grupos[clase].append(entidad)
        return {clase: tuple(entidades) for clase, entidades in grupos.items()}

    @cached_property
    def por_nivel(self):
        grupos = defaultdict(list)
        for entidad, datos in self.registros:
            nivel = datos.get("level_id") or datos.get("level")
            if isinstance(nivel, str):
                grupos[nivel].append(entidad)
        return {nivel: tuple(entidades) for nivel, entidades in grupos.items()}

    @cached_property
    def frentes(self):
        # Se conserva el predicado histórico, incluso en registros de otra clase.
        return tuple(
            datos for _entidad, datos in self.registros if datos.get("cabinet_mode") == "tabique"
        )


def actual(dibujo):
    indice = _EN_LECTURA.get()
    return indice if indice is not None and indice.dibujo is dibujo else None


def entidades(dibujo):
    indice = actual(dibujo)
    return indice.entidades if indice is not None else dibujo.modelspace()


def memoria_lectura(funcion):
    """Reutiliza consultas puras dentro de una orden; cada lector recibe su copia."""
    @wraps(funcion)
    def consultar(documento, *argumentos, **opciones):
        dibujo = getattr(documento, 'doc', documento)
        indice = actual(dibujo)
        if indice is None:
            return funcion(documento, *argumentos, **opciones)
        try:
            # Los registros son JSON. Un argumento ajeno a ese contrato conserva
            # el camino original, sin introducir una identidad basada en repr/id.
            detalle = json.dumps([argumentos, opciones], sort_keys=True, allow_nan=False)
        except (TypeError, ValueError, RecursionError):
            return funcion(documento, *argumentos, **opciones)
        clave = (funcion, detalle)
        if clave in indice.consultas:
            return deepcopy(indice.consultas[clave])
        resultado = funcion(documento, *argumentos, **opciones)
        # No se guardan excepciones ni el objeto mutable entregado al llamante.
        indice.consultas[clave] = deepcopy(resultado)
        return resultado
    return consultar


@contextmanager
def lectura(dibujo):
    existente = actual(dibujo)
    if existente is not None:
        yield existente
        return
    indice = IndiceOrden(dibujo)
    testigo = _EN_LECTURA.set(indice)
    try:
        yield indice
    finally:
        _EN_LECTURA.reset(testigo)


def con_indice(funcion):
    """Para funciones de solo lectura cuyo primer argumento es dibujo o documento."""
    parametro = next(iter(signature(funcion).parameters), None)
    if parametro is None:
        raise TypeError('El cálculo indexado necesita un argumento de dibujo')

    @wraps(funcion)
    def calcular(*argumentos, **opciones):
        if argumentos:
            documento = argumentos[0]
        elif parametro in opciones:
            documento = opciones[parametro]
        else:
            # La función conserva su propio TypeError si falta el argumento obligatorio.
            return funcion(*argumentos, **opciones)
        if documento is None:
            return funcion(*argumentos, **opciones)
        with lectura(getattr(documento, "doc", documento)):
            return funcion(*argumentos, **opciones)

    return calcular
