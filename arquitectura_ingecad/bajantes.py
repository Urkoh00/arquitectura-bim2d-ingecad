# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: bajante BIM de aguas residuales: posición, recorrido, diámetro y ventilación; símbolo, tubo y contrato.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Bajante de aguas residuales: un solo juego de datos para la planta, el tubo y las comprobaciones.

Sigue el patrón de ``ascensores``: los datos van en el XDATA de un INSERT en la
planta más baja, y la regeneración repite el símbolo y el rótulo en las demás
plantas que atraviesa. Sin Qt.
"""
from __future__ import annotations
from .indice_orden import entidades as entidades_de_orden

import hashlib
import json
import math
import uuid

from .saneamiento_hs5 import DIAMETROS

CAPA = "ARQ-SANEAMIENTO"
KIND = "drain"
VENTILACION = {"primaria": "Primaria", "secundaria": "Primaria y secundaria",
               "terciaria": "Primaria, secundaria y terciaria", "aireacion": "Válvulas de aireación"}
PARED = 0.0032                  # m, espesor del tubo que se dibuja en 3D
LADOS = 24
ROTULO = 0.12                   # m, altura del texto
TOL = 0.05
POR_DEFECTO = {"diameter": 110, "rise": 3.0, "extension": 1.30, "walkable": False, "ventilation": "primaria",
               "rotation": 0.0, "mirrored": False, "base": 0.0, "name": "B1"}
TITULOS = {"rise": "altura hasta la cubierta", "extension": "prolongación sobre la cubierta"}


def normalizar(valores):
    """Datos completos y válidos; ValueError con un mensaje para el usuario."""
    datos = {**POR_DEFECTO, **(valores or {})}
    for campo in ("diameter", "rise", "extension", "rotation", "base"):
        try:
            numero = math.nan if isinstance(datos[campo], bool) else float(datos[campo])
        except (TypeError, ValueError, OverflowError):
            numero = math.nan
        if not math.isfinite(numero):
            raise ValueError(f"Bajante: {TITULOS.get(campo, campo)} no es un número finito")
        datos[campo] = numero
    if datos["rise"] <= 0 or datos["extension"] < 0:
        raise ValueError("Bajante: la altura debe ser positiva y la prolongación no puede ser negativa")
    if datos["diameter"] not in DIAMETROS:
        raise ValueError("Bajante: diámetro " + ", ".join(map(str, DIAMETROS)) + " mm")
    datos["diameter"] = int(datos["diameter"])
    if datos["ventilation"] not in VENTILACION:
        raise ValueError("Bajante: ventilación " + ", ".join(VENTILACION))
    if type(datos["walkable"]) is not bool or type(datos["mirrored"]) is not bool:
        raise ValueError("Bajante: «walkable» y «mirrored» deben ser lógicos")
    datos["name"] = str(datos["name"]).strip() or "Bajante"
    return datos


def arriba(datos):
    """Cota a la que llega el tubo. Con válvulas de aireación no sale a la cubierta."""
    return datos["base"] + datos["rise"] + (datos["extension"] if datos["ventilation"] != "aireacion" else 0.0)


def a_planta(datos, punto):
    x, y = punto[0], -punto[1] if datos.get("mirrored") else punto[1]
    angulo = math.radians(datos["rotation"])
    c, s = math.cos(angulo), math.sin(angulo)
    return (datos["position"][0] + x * c - y * s, datos["position"][1] + x * s + y * c)


def simbolo(datos):
    """Trazos locales: el tubo a su tamaño y una cruz que lo sobrepasa."""
    r = datos["diameter"] / 2000.0
    circulo = [(r * math.cos(2 * math.pi * i / LADOS), r * math.sin(2 * math.pi * i / LADOS)) for i in range(LADOS)]
    trazos = [(circulo, True), ([(-1.5 * r, 0.0), (1.5 * r, 0.0)], False), ([(0.0, -1.5 * r), (0.0, 1.5 * r)], False)]
    return [{"points": [[float(v) for v in p] for p in puntos], "closed": cerrado} for puntos, cerrado in trazos]


def rotulo(datos):
    """(texto, punto en planta) del rótulo: «B1 Ø110». No gira con el tubo: se lee siempre horizontal."""
    r = datos["diameter"] / 2000.0
    return f"{datos['name']} Ø{datos['diameter']}", (datos["position"][0] + 1.6 * r, datos["position"][1] + 1.6 * r)


def nombre_bloque(datos):
    contenido = json.dumps(simbolo(datos), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return "ARQ_BAJ_" + hashlib.sha256(contenido).hexdigest()


def registro(punto, angulo, valores):
    datos = normalizar({**valores, "rotation": angulo})
    posicion = [float(v) for v in punto[:2]]
    if not all(map(math.isfinite, posicion)):
        raise ValueError("Bajante: posición no finita")
    datos.update(kind=KIND, schema=1, id=uuid.uuid4().hex, ifc_class="IfcPipeSegment", position=posicion)
    return datos


def plantas(datos, cotas):
    """Cotas de las plantas que atraviesa, de abajo arriba."""
    return sorted(c for c in cotas if datos["base"] - TOL <= c < datos["base"] + datos["rise"] - TOL)


def leer(entidad):
    """Datos de una bajante del dibujo, con lo que IngeCAD le haya hecho."""
    from .architectural import metadata
    from .frame import reconcile

    registro_ = metadata(entidad) or {}
    if registro_.get("kind") != KIND:
        raise ValueError("La entidad no es una bajante BIM")
    return normalizar(reconcile(entidad, registro_))


def del_dibujo(dibujo, avisos):
    """[(datos, manejador)] de las bajantes; las que no se leen van a ``avisos``."""
    from .architectural import metadata

    salida = []
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") != KIND:
            continue
        try:
            salida.append((leer(entidad), entidad.dxf.handle))
        except ValueError as error:
            avisos.append(f"Bajante ({entidad.dxf.handle}): {error}")
    return salida


def elementos(dibujo, omitir=()):
    """Elementos IfcPipeSegment del contrato: el tubo, desde su base hasta la salida."""
    from .architectural import metadata
    from .exchange import caras_a_json as _faces_json, ifc_guid
    from .geom.pluviales import tubo

    salida = []
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") != KIND or entidad.dxf.handle in omitir:
            continue
        datos = leer(entidad)
        x, y = datos["position"]
        alto = arriba(datos)
        caras, volumen = tubo((x, y, alto), datos["base"], datos["diameter"], PARED)
        r = datos["diameter"] / 2000.0 + PARED
        huella = [[x + r * math.cos(2 * math.pi * i / LADOS), y + r * math.sin(2 * math.pi * i / LADOS)] for i in range(LADOS)]
        salida.append({
            "id": datos["id"], "guid": ifc_guid(datos["id"]), "ifc_class": "IfcPipeSegment",
            # IngeTrazo no escribe los psets propios: el diámetro llega al IFC en el nombre.
            "name": f"{datos['name']} DN {datos['diameter']}", "level": datos.get("level", "Planta baja"), "material": "PVC",
            "type_name": f"Bajante de residuales DN {datos['diameter']}",
            "params": {**datos, "stack": True},
            "enums": {"PredefinedType": "RIGIDSEGMENT"},
            "psets": {"ARQ_Saneamiento": {"Papel": "Bajante de aguas residuales", "DiametroNominal": datos["diameter"],
                                          "Ventilacion": VENTILACION[datos["ventilation"]],
                                          "ProlongacionSobreCubierta": datos["extension"]}},
            "volume": volumen, "plan_area": math.pi * r * r, "quantities": {"Length": alto - datos["base"]},
            "faces": _faces_json(caras), "footprint": [[huella, []]],
        })
    return salida
