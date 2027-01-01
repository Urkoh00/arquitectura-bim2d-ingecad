# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: identifica la versión del modelador sin ejecutarlo ni confundirla con la del editor.
import ast
import os
import re
from dataclasses import dataclass
from pathlib import Path

_PATRON = re.compile(
    r"v?(?P<numeros>\d+(?:\.\d+){1,3})"
    r"(?P<previa>-[0-9a-z][0-9a-z.-]*|[.-]?(?:dev|alpha|beta|preview|rc|a|b)\d*)?"
    r"(?:\+[0-9a-z][0-9a-z.-]*)?",
    re.IGNORECASE,
)
CADENA_ACTUAL = (0, 6, 4, 1)
#: Publicación que se ensaya; el umbral anterior describe capacidades ya existentes.
VERSION_ENSAYADA = "0.6.6"


@dataclass(frozen=True)
class Version:
    numeros: tuple
    previa: bool
    texto: str


def analizar(texto):
    """Compara componentes numéricos; una candidata no equivale a su publicación final."""
    if not isinstance(texto, str):
        return None
    coincidencia = _PATRON.fullmatch(texto.strip())
    if coincidencia is None:
        return None
    numeros = tuple(int(parte) for parte in coincidencia["numeros"].split("."))
    return Version(numeros + (0,) * (4 - len(numeros)), bool(coincidencia["previa"]), texto.strip())


def admite_cadena_actual(version):
    return version is not None and (
        version.numeros > CADENA_ACTUAL or (version.numeros == CADENA_ACTUAL and not version.previa)
    )


def detectar():
    """Lee únicamente el literal de INGETRAZO_SRC/core/version.py.

    Dentro de IngeCAD, ``core.version`` pertenece al editor 2D: importarlo daría
    una versión de otra aplicación. El archivo del modelador puede no existir.
    """
    from .lectura_acotada import leer_fichero

    origen = os.environ.get("INGETRAZO_SRC")
    if not origen:
        return None
    ruta = Path(origen).expanduser() / "core" / "version.py"
    try:
        if ruta.stat().st_size > 65536:
            return None
        arbol = ast.parse(leer_fichero(ruta, 65536).decode('utf-8-sig'))
    except (OSError, UnicodeError, SyntaxError, RecursionError, ValueError):
        return None
    valores = []
    for nodo in arbol.body:
        destinos = (
            nodo.targets
            if isinstance(nodo, ast.Assign)
            else ([nodo.target] if isinstance(nodo, ast.AnnAssign) else [])
        )
        if any(
            isinstance(destino, ast.Name) and destino.id == "__version__" for destino in destinos
        ):
            valores.append(nodo.value.value if isinstance(nodo.value, ast.Constant) else None)
    return analizar(valores[0]) if len(valores) == 1 else None
