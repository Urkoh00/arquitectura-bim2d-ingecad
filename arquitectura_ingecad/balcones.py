# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: BALCON: forjado en voladizo delante de una fachada con su barandilla, en un solo Deshacer.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Balcón o voladizo.

No es un elemento nuevo: es un **forjado** de la clase «balcón», que vuela por
delante de la fachada, y una **defensa** (barandilla, balaustrada o antepecho)
en sus tres bordes libres. Así reutiliza la edición, los niveles, el 3D, las
mediciones y el IFC de los dos.

Al ser un forjado más, el cálculo térmico lo encuentra como voladizo de los huecos
que quedan debajo (``sombras.voladizo``) y mide su vuelo y su separación.
"""
from __future__ import annotations

import math
from .incidencias_ejecucion import primero

POR_DEFECTO = {"vuelo": 1.0, "canto": 0.15, "cota": 0.0, "barandilla": "barandilla", "altura_barandilla": 1.0,
               "name": "Balcón"}
BARANDILLAS = ("barandilla", "balaustrada", "antepecho", "ninguna")
TOLERANCIA = 1e-6


def normalizar(valores):
    datos = {**POR_DEFECTO, **{k: v for k, v in valores.items() if k in POR_DEFECTO}}
    for clave, minimo, maximo in (("vuelo", 0.10, 5.0), ("canto", 0.05, 1.0), ("cota", -10.0, 100.0),
                                  ("altura_barandilla", 0.30, 2.0)):
        valor = datos[clave]
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
            raise ValueError(f"Balcón: {clave} debe ser un número")
        if not minimo <= valor <= maximo:
            raise ValueError(f"Balcón: {clave} entre {minimo:g} y {maximo:g}".replace(".", ","))
        datos[clave] = float(valor)
    if datos["barandilla"] not in BARANDILLAS:
        raise ValueError("Balcón: barandilla, balaustrada, antepecho o ninguna")
    datos["name"] = str(datos["name"] or "").strip() or POR_DEFECTO["name"]
    return datos


def trazado(a, b, lado, vuelo):
    """(contorno del forjado, n hacia fuera) del balcón entre a y b, hacia el lado del punto ``lado``."""
    ux, uy = b[0] - a[0], b[1] - a[1]
    largo = math.hypot(ux, uy)
    if largo <= 0.2:
        raise ValueError("Balcón: el frente debe medir más de 0,20 m")
    ux, uy = ux / largo, uy / largo
    nx, ny = -uy, ux
    if (lado[0] - a[0]) * nx + (lado[1] - a[1]) * ny < 0:
        nx, ny = -nx, -ny
    if abs((lado[0] - a[0]) * nx + (lado[1] - a[1]) * ny) <= TOLERANCIA:
        raise ValueError("Balcón: señale el lado hacia el que vuela, fuera de la línea del frente")
    contorno = [tuple(a[:2]), tuple(b[:2]), (b[0] + nx * vuelo, b[1] + ny * vuelo), (a[0] + nx * vuelo, a[1] + ny * vuelo)]
    return contorno, (nx, ny)


def tramos_barandilla(contorno, espesor):
    """Ejes de la barandilla en los tres bordes libres, dentro del forjado."""
    a, b, c, d = contorno
    ux, uy = b[0] - a[0], b[1] - a[1]
    largo = math.hypot(ux, uy)
    ux, uy = ux / largo, uy / largo
    nx, ny = d[0] - a[0], d[1] - a[1]
    vuelo = math.hypot(nx, ny)
    nx, ny = nx / vuelo, ny / vuelo
    m = espesor / 2
    p = lambda base, s, t: (base[0] + ux * s + nx * t, base[1] + uy * s + ny * t)
    inicio, fin = p(a, m, 0.0), p(b, -m, 0.0)
    esquina_a, esquina_b = p(a, m, vuelo - m), p(b, -m, vuelo - m)
    return [(inicio, esquina_a), (esquina_a, esquina_b), (esquina_b, fin)]


def ordenes(documento, a, b, lado, valores):
    """Órdenes que crean el balcón en la planta activa, para una sola transacción."""
    from core.layers import NewLayerCommand

    from . import defensas as DF
    from . import slabs
    from .architectural_v10 import create_wall
    from .levels import catalog_steps, load

    datos = normalizar(valores)
    catalogo = load(documento)
    nivel = primero((v for v in catalogo["levels"] if v["id"] == catalogo["active"]), "el nivel no figura en el catálogo de niveles")
    contorno, _n = trazado(a, b, lado, datos["vuelo"])
    cara = float(nivel["elevation"]) + datos["cota"]
    pasos = [*catalog_steps(documento, catalogo), NewLayerCommand(slabs.LAYER, color=8),
             slabs.create(contorno, thickness=datos["canto"], top=cara, level_id=nivel["id"], level=nivel["name"],
                          name=datos["name"], slab_kind="balcon")]
    if datos["barandilla"] != "ninguna":
        tipo = datos["barandilla"]
        propios = DF.defaults(tipo)
        for p, q in tramos_barandilla(contorno, propios["thickness"]):
            pasos.append(create_wall(p, q, propios["thickness"], datos["altura_barandilla"], cara, "eje",
                                     name=f"{DF.TYPES[tipo][0]} de {datos['name'].lower()}", wall_category="defensa",
                                     defense_type=tipo, void_ratio=propios["void_ratio"], level_id=nivel["id"],
                                     level=nivel["name"], base_offset=datos["cota"]))
    return pasos, datos
