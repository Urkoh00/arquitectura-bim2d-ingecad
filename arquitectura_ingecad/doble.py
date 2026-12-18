# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: doble carpintería: una segunda carpintería en el mismo hueco, enrasada con la cara exterior.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Doble carpintería, la de la rehabilitación: se deja la existente y se pone otra
por fuera, casi siempre corredera.

Se guarda en el registro de la carpintería (claves ``doble*``). La segunda es una
carpintería propia (``segunda``): misma anchura, altura y antepecho, con su
apertura, hojas, cerco y materiales, enrasada con la cara exterior del muro. En el
modelo es otro ``IfcDoor`` o ``IfcWindow`` que rellena el mismo hueco.

**DB-HE.** La U del conjunto sigue la fórmula de las ventanas dobles de la
UNE-EN ISO 10077-1, a la que remite el DA DB-HE/1 (2.1.4.1):

    U = 1 / (1/U1 − Rsi + Rs − Rse + 1/U2)

con Rsi = 0,13 y Rse = 0,04 m²K/W y Rs la resistencia de la cámara entre las dos.
Si falta U2 o Rs, la U queda pendiente. El g que se declara en la ficha es el del
conjunto; la tabla 11 del DA da 0,68 para la doble ventana.
"""
from __future__ import annotations

import math

DEFECTOS = {"doble": False, "doble_operation": "SLIDING", "doble_leaves": 2, "doble_frame_width": 0.05,
            "doble_frame_depth": 0.06, "doble_material": "Aluminio", "doble_glass_material": "Vidrio",
            "doble_uh": None, "doble_rs": None}
CLAVES = tuple(DEFECTOS)
RSI, RSE = 0.13, 0.04
G_TABLA_11 = 0.68
APERTURAS = {"SLIDING": "corredera", "SIDEHUNG": "abatible", "FIXED": "fija", "SWINGING": "abatible"}


def tiene(registro):
    return bool(registro.get("doble")) and registro.get("type") in ("door", "window") \
        and not registro.get("cabinet") and not registro.get("_cabinet_front")


def sin_doble(registro):
    return {clave: valor for clave, valor in registro.items() if clave not in CLAVES}


def _numero(valor, nombre, minimo, maximo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise ValueError(f"{nombre}: número finito")
    if not minimo <= valor <= maximo:
        raise ValueError(f"{nombre}: entre {minimo:g} y {maximo:g}".replace(".", ","))
    return float(valor)


def validar(registro):
    """{clave: valor} de la segunda carpintería, o {} si no tiene."""
    if not isinstance(registro.get("doble", False), bool):
        raise ValueError("Doble carpintería: sí o no")
    if not tiene(registro):
        return {}
    if registro.get("curve_mode") == "curva":
        raise ValueError("La doble carpintería necesita una carpintería plana")
    datos = {clave: registro.get(clave, valor) for clave, valor in DEFECTOS.items()}
    if datos["doble_operation"] not in APERTURAS:
        raise ValueError("Segunda carpintería: corredera, abatible o fija")
    if type(datos["doble_leaves"]) is not int or not 1 <= datos["doble_leaves"] <= 4:
        raise ValueError("Segunda carpintería: de 1 a 4 hojas")
    if datos["doble_operation"] == "FIXED":
        datos["doble_leaves"] = 1
    datos["doble_frame_width"] = _numero(datos["doble_frame_width"], "Cerco de la segunda (m)", 0.02, 0.20)
    datos["doble_frame_depth"] = _numero(datos["doble_frame_depth"], "Fondo de la segunda (m)", 0.03, 0.20)
    for clave in ("doble_uh", "doble_rs"):
        if datos[clave] is not None:
            datos[clave] = _numero(datos[clave], "U de la segunda" if clave == "doble_uh" else "Rs de la cámara",
                                   0.0 if clave == "doble_rs" else 0.1, 10.0)
    for clave in ("doble_material", "doble_glass_material"):
        datos[clave] = str(datos[clave] or "").strip() or DEFECTOS[clave]
    if registro.get("proteccion") == "persiana" and registro.get("proteccion_cajon", "compacto") != "exterior":
        raise ValueError("Las guías de la persiana y la doble carpintería ocupan el mismo sitio")
    return datos


def segunda(registro):
    """Registro de la segunda carpintería: el mismo hueco, enrasada con la cara exterior."""
    tipo = registro["type"]
    operacion = registro["doble_operation"]
    if tipo == "door" and operacion == "SIDEHUNG":
        operacion = "SWINGING"
    if tipo == "window" and operacion == "SWINGING":
        operacion = "SIDEHUNG"
    hojas = registro["doble_leaves"]
    salida = {clave: registro[clave] for clave in ("offset", "width", "height", "sill", "side", "wall_id", "level",
                                                     "level_id") if clave in registro}
    salida.update(id=registro.get("id", "") + "-doble", kind="opening", type=tipo, operation=operacion, leaves=hojas,
                  frame_width=registro["doble_frame_width"], frame_depth=registro["doble_frame_depth"],
                  face="distancia", setback=0.0, setback_from="exterior", frame_material=registro["doble_material"],
                  leaf_material=registro["doble_material"], glass_material=registro["doble_glass_material"],
                  name=f"Segunda carpintería de {registro.get('mark') or registro.get('name') or 'la ventana'}",
                  sill_kind="ventanal", angle=0.0, tapajuntas_caras="ninguna", _segunda=True)
    if tipo == "door":
        ancho = float(registro["width"]) - 2 * registro["doble_frame_width"]
        salida.update(leaf=ancho / hojas, leaf2=ancho / 2 if hojas == 2 else 0.0)
    return salida


def comprobar_sitio(muro, registro):
    """ValueError si las dos carpinterías no caben en el espesor del muro."""
    from .openings import carpentry_parts, frame_band, normalise

    primera = frame_band(muro, normalise(sin_doble(registro)))
    otra = frame_band(muro, normalise(segunda(registro)))
    choca = min(primera[1], otra[1]) - max(primera[0], otra[0]) > 1e-9
    if not choca:
        # Las manillas y herrajes salen del cerco: se comparan las piezas reales.
        cajas = [[p["box"] for p in carpentry_parts(muro, r, 0.0) if "box" in p]
                 for r in (normalise(sin_doble(registro)), normalise(segunda(registro)))]
        choca = any(min(min(a[i + 1], b[i + 1]) - max(a[i], b[i]) for i in (0, 2, 4)) > 1e-9
                    for a in cajas[0] for b in cajas[1])
    if choca:
        raise ValueError("No caben las dos carpinterías en el espesor del muro: retranquee la existente hacia el interior")


def u_conjunto(u1, u2, rs):
    """U de la doble ventana (UNE-EN ISO 10077-1), o None si falta un dato."""
    if None in (u1, u2, rs):
        return None
    return 1.0 / (1.0 / u1 - RSI + rs - RSE + 1.0 / u2)


def descripcion(registro):
    if not tiene(registro):
        return ""
    hojas = registro["doble_leaves"]
    return (f"Doble carpintería: {APERTURAS[registro['doble_operation']]} exterior de "
            f"{registro['doble_material'].lower()}, {hojas} hoja{'' if hojas == 1 else 's'}")


def definicion(registro):
    return {clave: registro[clave] for clave in CLAVES if clave in registro} if tiene(registro) else {}
