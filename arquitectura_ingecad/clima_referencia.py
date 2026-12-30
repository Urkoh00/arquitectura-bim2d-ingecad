# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: carpeta de climas de referencia (.MET del CTE) del usuario y lectura del clima de la zona del proyecto.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Los climas de referencia del CTE son ficheros del Ministerio que tiene el usuario.

El plugin no los distribuye. ``BIBLIOTECAHE climas <carpeta>`` deja elegida la
carpeta para todos los proyectos. Cada fichero se reconoce por su primera línea o
por su nombre: el de los ficheros oficiales («zonaC3.met» en la península, Baleares,
Ceuta y Melilla; «zonaC3c.met» y «zonaAlfa1c.met» en Canarias) o el del ejemplo del
documento «Climas de referencia» («C3_peninsula»).
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from .lectura_acotada import MAXIMO_PREFERENCIAS, leer_fichero, leer_json

_OFICIAL = re.compile(r"zona(alfa|α|[a-e])([1-4])(c?)(?:\.met)?", re.IGNORECASE)
_EJEMPLO = re.compile(r"(alfa|α|[a-e])([1-4])_(peninsula|península|canarias)", re.IGNORECASE)


def clave(texto):
    """«c3_peninsula», «alfa1_canarias»… del nombre o la primera línea de un .MET, o None."""
    texto = str(texto or "").strip()
    caso = _OFICIAL.fullmatch(texto)
    if caso:
        zona, verano, canarias = caso.groups()
        lugar = "canarias" if canarias else "peninsula"
    else:
        caso = _EJEMPLO.fullmatch(texto)
        if not caso:
            return None
        zona, verano, lugar = caso.groups()
        lugar = "canarias" if lugar.casefold() == "canarias" else "peninsula"
    zona = zona.casefold()
    return f"{'alfa' if zona in ('alfa', 'α') else zona}{verano}_{lugar}"

_leidos = {}


def ruta_config():
    from .tipologias import ruta_biblioteca

    propia = os.environ.get("ARQ_CONFIG_CLIMAS")
    return Path(propia) if propia else ruta_biblioteca().with_name("climas.json")


def carpeta():
    """Carpeta elegida, o ''."""
    try:
        dato = leer_json(ruta_config(), MAXIMO_PREFERENCIAS)
    except (OSError, ValueError):
        return ""
    elegida = dato.get('carpeta') if isinstance(dato, dict) else None
    return elegida if isinstance(elegida, str) else ''


def disponibles(ruta=None):
    """{clave del clima: ruta} de los .MET de la carpeta (véase ``clave``)."""
    base = Path(ruta or carpeta())
    if not str(ruta or carpeta()) or not base.is_dir():
        return {}
    salida = {}
    for fichero in sorted(base.iterdir()):
        if fichero.suffix.lower() != ".met":
            continue
        try:
            with open(fichero, encoding="latin-1") as entrada:
                primera = entrada.readline(4096).strip()
        except OSError:
            continue
        propia = clave(primera) or clave(fichero.name)
        if propia:
            salida.setdefault(propia, fichero)
    return salida


def elegir(ruta):
    """Comprueba la carpeta y la deja elegida. Devuelve los climas que tiene."""
    from .escritura import abrir_atomico

    hallados = disponibles(ruta)
    if not hallados:
        raise ValueError(f"No hay ficheros .MET de climas de referencia en «{ruta}»")
    destino = ruta_config()
    destino.parent.mkdir(parents=True, exist_ok=True)
    with abrir_atomico(destino, encoding="utf-8", modo_json=True) as salida:
        json.dump({"carpeta": str(Path(ruta).expanduser().resolve())}, salida, ensure_ascii=False)
    return hallados


def identificador(general):
    """«c3_peninsula», «alfa3_canarias»…, o ValueError con lo que falta."""
    from .he_global import es_canarias, zona_completa

    zona = zona_completa(general)
    if zona is None:
        raise ValueError("Zona climática (invierno y verano) sin fijar")
    canarias = es_canarias(general)
    if canarias is None:
        raise ValueError("Indique la provincia en PROYECTOARQ: el clima distingue Canarias")
    propia = clave(f"{zona}_{'canarias' if canarias else 'peninsula'}")
    if propia is None:
        raise ValueError(f"Zona climática «{zona}» no reconocida")
    return propia


def clima(general):
    """Julio del clima de la zona del proyecto (``sombras_geom.leer_met``), o ValueError."""
    from .sombras_geom import leer_met

    buscada = identificador(general)
    hallados = disponibles()
    if not hallados:
        raise ValueError("Sin climas de referencia: elija su carpeta con «BIBLIOTECAHE climas <carpeta>»")
    ruta = hallados.get(buscada)
    if ruta is None:
        zona, lugar = buscada.split("_")
        oficial = f"zona{zona.capitalize() if zona == 'alfa' else zona.upper()}{'c' if lugar == 'canarias' else ''}.met"
        raise ValueError(f"Falta el clima {zona.upper() if zona != 'alfa' else zona} de "
                         f"{'Canarias' if lugar == 'canarias' else 'la península'} ({oficial}) en la carpeta de climas")
    marca = (str(ruta), ruta.stat().st_mtime_ns)
    if marca not in _leidos:
        _leidos.clear()
        _leidos[marca] = leer_met(leer_fichero(ruta, 32 * 1024 * 1024).decode('latin-1'), ruta.name)
    return _leidos[marca]
