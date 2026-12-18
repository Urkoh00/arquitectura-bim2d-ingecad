# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: carpeta de climas de referencia (.MET del CTE) del usuario y lectura del clima de la zona del proyecto.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Los climas de referencia del CTE son ficheros del Ministerio que tiene el usuario.

El plugin no los distribuye. ``BIBLIOTECAHE climas <carpeta>`` deja elegida la
carpeta para todos los proyectos. Cada fichero se reconoce por su primera línea
(«C3_peninsula», «A3_canarias»…), que es la que fija el documento «Climas de
referencia» (febrero de 2017); el nombre del fichero no importa.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

_leidos = {}


def ruta_config():
    from .tipologias import ruta_biblioteca

    propia = os.environ.get("ARQ_CONFIG_CLIMAS")
    return Path(propia) if propia else ruta_biblioteca().with_name("climas.json")


def carpeta():
    """Carpeta elegida, o ''."""
    try:
        dato = json.loads(ruta_config().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return str(dato.get("carpeta") or "") if isinstance(dato, dict) else ""


def disponibles(ruta=None):
    """{identificador en minúsculas: ruta} de los .MET de la carpeta."""
    base = Path(ruta or carpeta())
    if not str(ruta or carpeta()) or not base.is_dir():
        return {}
    salida = {}
    for fichero in sorted(base.iterdir()):
        if fichero.suffix.lower() != ".met":
            continue
        try:
            with open(fichero, encoding="latin-1") as entrada:
                primera = entrada.readline().strip()
        except OSError:
            continue
        if primera:
            salida[primera.casefold()] = fichero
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
    """«c3_peninsula», «α3_canarias»…, o ValueError con lo que falta."""
    from .he_global import es_canarias, zona_completa

    zona = zona_completa(general)
    if zona is None:
        raise ValueError("Zona climática (invierno y verano) sin fijar")
    canarias = es_canarias(general)
    if canarias is None:
        raise ValueError("Indique la provincia en PROYECTOARQ: el clima distingue Canarias")
    return f"{zona}_{'canarias' if canarias else 'peninsula'}".casefold()


def clima(general):
    """Julio del clima de la zona del proyecto (``sombras_geom.leer_met``), o ValueError."""
    from .sombras_geom import leer_met

    clave = identificador(general)
    hallados = disponibles()
    if not hallados:
        raise ValueError("Sin climas de referencia: elija su carpeta con «BIBLIOTECAHE climas <carpeta>»")
    alternativas = {clave, clave.replace("α", "alfa")}
    ruta = next((hallados[k] for k in alternativas if k in hallados), None)
    if ruta is None:
        raise ValueError(f"No hay clima «{clave}» en la carpeta de climas")
    marca = (str(ruta), ruta.stat().st_mtime_ns)
    if marca not in _leidos:
        _leidos.clear()
        _leidos[marca] = leer_met(ruta.read_text(encoding="latin-1"), ruta.name)
    return _leidos[marca]
