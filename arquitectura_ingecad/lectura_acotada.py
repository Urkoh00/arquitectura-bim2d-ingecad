# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: lecturas con tope para ficheros de terceros: tamaño en disco, gzip y miembros ZIP acotados, respuestas de red y JSON estricto.
"""Ayuda común para abrir lo que no escribe el plugin.

Ningún dato de fuera se lee entero sin conocer antes su tamaño, ni se
descomprime sin un tope de salida: un fichero pequeño y malicioso (una «bomba»
gzip o ZIP) no puede llenar la memoria. Los errores son ``ValueError`` con un
texto legible, que las órdenes ya muestran en la línea de órdenes.
"""
from __future__ import annotations

import gzip
import json
import math
import os
import zipfile
import zlib
from contextlib import contextmanager
from pathlib import Path

MIB = 1024 * 1024
MAXIMO_PREFERENCIAS = MIB
#: Un texto técnico (BDC, IFC, BC3) se comprime entre 3 y 30 veces; una bomba,
#: cientos o miles. Por encima de esta razón el miembro de un ZIP no se abre.
RAZON_MAXIMA = 100
_BLOQUE = MIB


def _megas(n):
    return f"{n / MIB:.0f} MiB" if n >= MIB else f"{n} bytes"


def _supera(que, maximo):
    return ValueError(f"{que} supera el tope de {_megas(maximo)}")


def leer_fichero(ruta, maximo, que=None):
    """Bytes del fichero, comprobando su tamaño antes de leerlo."""
    ruta = Path(ruta)
    que = que or f"«{ruta.name}»"
    if ruta.stat().st_size > maximo:
        raise _supera(que, maximo)
    with ruta.open("rb") as fichero:
        datos = fichero.read(maximo + 1)
    if len(datos) > maximo:  # creció mientras se leía
        raise _supera(que, maximo)
    return datos


@contextmanager
def abrir_fichero(ruta, maximo, que=None):
    """Abre el mismo descriptor que se comprueba, sin copiar un ZIP entero.

    Los miembros descomprimidos deben pasar además por ``leer_miembro``.
    El lector de bytes conserva su tope durante la lectura aunque el archivo crezca.
    """
    ruta = Path(ruta)
    with ruta.open('rb') as fichero:
        if os.fstat(fichero.fileno()).st_size > maximo:
            raise _supera(que or f'«{ruta.name}»', maximo)
        yield fichero


def _leer_con_tope(flujo, maximo, que):
    partes, total = [], 0
    while True:
        parte = flujo.read(min(_BLOQUE, maximo + 1 - total))
        if not parte:
            return b"".join(partes)
        total += len(parte)
        if total > maximo:
            raise _supera(que, maximo)
        partes.append(parte)


def descomprimir_gzip(datos, maximo, que="el contenido comprimido"):
    """gzip descomprimido por bloques: se detiene al pasar del tope."""
    import io

    try:
        with gzip.GzipFile(fileobj=io.BytesIO(datos)) as flujo:
            return _leer_con_tope(flujo, maximo, que)
    except (OSError, EOFError, zlib.error) as error:  # gzip.BadGzipFile es OSError
        raise ValueError(f"{que}: gzip dañado ({error})") from error


def leer_miembro(archivo, nombre, maximo):
    """Un miembro de un ``zipfile.ZipFile``, con tope de tamaño y de razón de compresión."""
    info = archivo.getinfo(nombre) if isinstance(nombre, str) else nombre
    que = f"«{info.filename}»"
    if info.file_size > maximo:
        raise _supera(que, maximo)
    if info.file_size > MIB and info.file_size > RAZON_MAXIMA * max(info.compress_size, 1):
        raise ValueError(f"{que} tiene una razón de compresión anómala "
                         f"({info.file_size} bytes de {info.compress_size}); no se abre")
    try:
        with archivo.open(info) as flujo:
            return _leer_con_tope(flujo, maximo, que)
    except (zipfile.BadZipFile, zlib.error, EOFError) as error:
        raise ValueError(f"{que}: ZIP dañado ({error})") from error


def leer_respuesta(respuesta, maximo, que="la descarga"):
    """Cuerpo de una respuesta HTTP (o cualquier flujo) sin pasar del tope."""
    return _leer_con_tope(respuesta, maximo, que)


def _sin_duplicados(pares):
    resultado = {}
    for clave, valor in pares:
        if clave in resultado:
            raise ValueError(f"clave duplicada «{clave}»")
        resultado[clave] = valor
    return resultado


def _no_finito(texto):
    raise ValueError(f"número no finito ({texto})")


def _real_finito(texto):
    valor = float(texto)
    if not math.isfinite(valor):
        _no_finito(texto)
    return valor


def json_acotado(texto):
    """``json.loads`` estricto: sin NaN ni infinitos, sin claves duplicadas y sin
    agotar la pila con un anidamiento excesivo."""
    try:
        return json.loads(texto, object_pairs_hook=_sin_duplicados,
                          parse_constant=_no_finito, parse_float=_real_finito)
    except RecursionError as error:
        raise ValueError("el JSON está anidado en exceso") from error


def leer_json(ruta, maximo, que=None):
    """JSON de un fichero con tope de tamaño (utf-8, con o sin BOM)."""
    datos = leer_fichero(ruta, maximo, que)
    try:
        texto = datos.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError(f"{que or Path(ruta).name}: no es texto UTF-8") from error
    return json_acotado(texto)
