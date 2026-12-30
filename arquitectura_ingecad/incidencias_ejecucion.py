# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: conserva diagnósticos acotados de sesión sin escribirlos en el modelo.
import logging
import traceback
import weakref
from collections import deque
from copy import deepcopy
from pathlib import Path

try:
    from ezdxf.lldxf.const import DXFError
except ImportError:  # copia arq_shared en IngeTrazo: sin ezdxf no hay errores DXF
    class DXFError(Exception):
        """Marcador: en IngeTrazo nunca se lanza."""

MAX_INCIDENCIAS = 64
ERRORES_DATOS = (
    ValueError,
    TypeError,
    KeyError,
    IndexError,
    AttributeError,
    ArithmeticError,
    DXFError,
)
#: Lo que una orden captura en su frontera con el anfitrión (un clic, una opción,
#: la vista previa, un cuadro de Qt) para avisar en la línea de órdenes en lugar
#: de perder la orden: errores de datos, de la transacción o de un objeto de Qt
#: ya destruido (RuntimeError), de ficheros (OSError) y de un módulo ausente
#: (ImportError, p. ej. sin Qt). Un error de programación de otra clase
#: (NameError, AssertionError…) no se oculta: llega al anfitrión con su traza.
ERRORES_ORDEN = ERRORES_DATOS + (RuntimeError, OSError, ImportError)


def primero(iterable, mensaje="no se encuentra el dato buscado"):
    """El primer elemento, o ValueError con un mensaje legible.

    Sustituye a ``next()`` sin valor por defecto: un StopIteration no dice nada
    al usuario y no lo capturan las órdenes; un ValueError sí.
    """
    for elemento in iterable:
        return elemento
    raise ValueError(mensaje)
_REGISTROS = deque(maxlen=MAX_INCIDENCIAS)


def registrar(operacion, error, *, entidad=None, identificador=None):
    """Retiene texto y una referencia débil: nunca conserva excepciones ni dibujos."""
    dibujo = getattr(entidad, "doc", None)
    referencia = weakref.ref(dibujo) if dibujo is not None else None
    traza = traceback.extract_tb(error.__traceback__)
    ubicacion = f"{traza[-1].name}:{traza[-1].lineno}" if traza else "sin traza"
    registro = {
        "operacion": operacion,
        "tipo": type(error).__name__,
        "mensaje": str(error),
        "ubicacion": ubicacion,
        "fichero": Path(traza[-1].filename).name if traza else None,
        "handle": getattr(getattr(entidad, "dxf", None), "handle", None),
        "identificador": identificador,
    }
    _REGISTROS.append((referencia, registro))
    logging.getLogger(__name__).warning(
        "%s: %s: %s", operacion, type(error).__name__, error
    )


def consultar(dibujo=None):
    """Sin dibujo consulta la sesión; con dibujo no mezcla otras entidades abiertas."""
    return [
        deepcopy(registro)
        for referencia, registro in _REGISTROS
        if dibujo is None or referencia is None or referencia() is dibujo
    ]


def limpiar():
    _REGISTROS.clear()
