# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: superficie construida de cada planta según la norma 11.3 del RD 1020/1993.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Superficie construida por plantas, sin interfaz.

El Decreto 10/2019 de Extremadura (art. 2.5) remite a la norma 11.3 del Real
Decreto 1020/1993, que es estatal:

- la incluida dentro de la línea exterior de los paramentos perimetrales y,
  en su caso, de los ejes de las medianerías;
- se deducen los patios de luces;
- balcones, terrazas, porches y demás elementos cubiertos computan al 50 %,
  salvo que estén cerrados por tres de sus cuatro orientaciones: entonces, al 100 %;
- en uso residencial no computan los espacios de altura inferior a 1,50 m.

Solo cuentan los edificios con algún recinto interior: un cercado no es
superficie construida.
"""
from __future__ import annotations

import math

from .geom import polygon as P
from .geom import spaces as SP
from .geom.soldadura import TOLERANCIA

NORMA = "norma 11.3 del RD 1020/1993"
ALTURA_MINIMA = 1.50
#: parte de una orientación que debe tener muro para considerarla cerrada
CIERRE = 0.90
TOL_NIVEL = 0.30


def _sobre(p, muro):
    """El punto está en una de las dos caras del muro."""
    s, t = muro.local(p)
    return -1e-6 <= s <= muro.length + 1e-6 and min(abs(t - muro.lo), abs(t - muro.hi)) <= 10 * TOLERANCIA


def orientaciones_cerradas(sala, red):
    """Cuántas de las cuatro orientaciones del espacio están cerradas por muros.

    Las orientaciones se toman respecto a su lado más largo, no a los ejes del
    dibujo."""
    lazo = sala["outer"]
    lados = [(a, b, math.dist(a, b)) for a, b in zip(lazo, lazo[1:] + lazo[:1])]
    a, b, largo = max(lados, key=lambda x: x[2])
    u = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
    total, cerrado = [0.0] * 4, [0.0] * 4
    for a, b, d in lados:
        if d <= TOLERANCIA:
            continue
        v = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        angulo = math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
        k = math.floor(angulo / (math.pi / 2) + 0.5) % 4
        total[k] += d
        medio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if any(_sobre(medio, muro) for muro in red.specs.values()):
            cerrado[k] += d
    return sum(1 for t, c in zip(total, cerrado) if t > 0 and c >= CIERRE * t)


def _medianeras(lazo, red, registros):
    """m² que sobran por medir hasta la cara exterior y no hasta el eje de las medianeras."""
    from .wall_categories import category

    muros = [m for m in red.specs.values() if category(registros.get(m.id, {})) == "medianera"]
    if not muros:
        return 0.0
    sobra = 0.0
    for a, b in zip(lazo, lazo[1:] + lazo[:1]):
        medio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        muro = next((m for m in muros if _sobre(medio, m)), None)
        if muro is not None:
            sobra += math.dist(a, b) * (muro.hi - muro.lo) / 2
    return sobra


def medir(salas, result, registros):
    """[{'base', 'planta', 'construida', 'cubiertos'}] por planta, de abajo arriba.

    ``salas``: {'registro', 'sala'} de cada recinto, con su registro efectivo;
    ``registros``: {id: muro}."""
    plantas = []
    for item in sorted(salas, key=lambda s: float(s["registro"].get("base", 0.0))):
        base = float(item["registro"].get("base", 0.0))
        if not plantas or base - plantas[-1]["base"] > TOL_NIVEL:
            plantas.append({"base": base, "planta": item["registro"].get("level") or "Planta baja", "salas": []})
        plantas[-1]["salas"].append(item)
    salida = []
    for planta in plantas:
        red = SP.network_at(result, planta["base"])
        clase = [(s, s["registro"].get("enclosure") or "interior") for s in planta["salas"]]
        total = cubiertos = 0.0
        envolventes = [exterior for exterior, _huecos in SP.components(red)]
        interiores = [s["sala"]["pieces"] for s, c in clase if c == "interior"]
        validas = [lazo for lazo in envolventes
                   if any(P.overlap_area(piezas, P.convex_parts(lazo)) > 1e-6 for piezas in interiores)]
        for lazo in validas:
            total += abs(P.area(lazo)) - _medianeras(lazo, red, registros)
        for item, cual in clase:
            sala = item["sala"]
            dentro = any(P.overlap_area(sala["pieces"], P.convex_parts(lazo)) > sala["area"] / 2
                         for lazo in validas)
            bajo = float(item["registro"].get("height") or 0.0) < ALTURA_MINIMA - TOLERANCIA
            if cual == "interior":
                total -= sala["area"] if bajo and dentro else 0.0
                continue
            if cual == "exterior_descubierto" or bajo:
                factor = 0.0
            else:
                factor = 1.0 if orientaciones_cerradas(sala, red) >= 3 else 0.5
                cubiertos += factor * sala["area"]
            total += (factor - 1.0 if dentro else factor) * sala["area"]
        salida.append({"base": planta["base"], "planta": planta["planta"], "construida": total,
                       "cubiertos": cubiertos})
    return salida
