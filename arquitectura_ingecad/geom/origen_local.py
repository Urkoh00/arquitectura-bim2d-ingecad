# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: origen entero cercano al edificio. Los encuentros, los contornos y los
#   recintos se calculan junto a él y se entregan en coordenadas del dibujo.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Cálculo en un origen local.

En coordenadas UTM un número en coma flotante solo conserva décimas de
nanómetro, y los productos que intervienen en un encuentro multiplican ese
error por millones. El mismo edificio, junto al origen, se resuelve sin él.

El motor resta un origen ENTERO (la resta es exacta), calcula y conserva el
resultado local en ``Result.local``. Las piezas que ven los demás módulos van
en coordenadas del dibujo; los trazados y los recintos vuelven a usar el
resultado local, porque volver desde las absolutas reintroduciría el error.
"""
from __future__ import annotations

import copy
import math

#: por debajo de esta distancia al origen la precisión sobra y no se traslada
LEJOS = 1000.0


def elegir(puntos):
    """Origen entero ``(x, y)`` junto a la mediana de ``puntos``, o ``None``.

    La mediana evita que un elemento suelto en (0, 0) aleje el origen del
    edificio."""
    puntos = list(puntos)
    if not puntos:
        return None
    origen = []
    for eje in (0, 1):
        valores = sorted(float(p[eje]) for p in puntos)
        medio = valores[len(valores) // 2]
        if not math.isfinite(medio):
            return None
        origen.append(float(math.floor(medio)))
    return tuple(origen) if max(map(abs, origen)) > LEJOS else None


def a_local(punto, origen):
    return (float(punto[0]) - origen[0], float(punto[1]) - origen[1])


def a_dibujo(punto, origen):
    return (punto[0] + origen[0], punto[1] + origen[1])


def lazo_local(lazo, origen):
    return [a_local(p, origen) for p in lazo]


def lazo_dibujo(lazo, origen):
    return [a_dibujo(p, origen) for p in lazo]


def muro_local(registro, origen):
    return {**registro, "a": a_local(registro["a"], origen), "b": a_local(registro["b"], origen)}


def pilar_local(registro, origen):
    salida = dict(registro)
    if salida.get("center") is not None:
        salida["center"] = a_local(salida["center"], origen)
    if salida.get("polygon") is not None:
        salida["polygon"] = lazo_local(salida["polygon"], origen)
    return salida


def particion_local(registro, origen):
    return {**registro, "points": lazo_local(registro["points"], origen)}


def recinto_dibujo(recinto, origen):
    salida = dict(recinto)
    salida["outer"] = lazo_dibujo(recinto["outer"], origen)
    for campo in ("holes", "pieces"):
        salida[campo] = [lazo_dibujo(lazo, origen) for lazo in recinto[campo]]
    return salida


def region_local(region, origen):
    return {**region, "outer": lazo_local(region["outer"], origen),
            "holes": [lazo_local(h, origen) for h in region.get("holes", ())]}


def componentes_dibujo(componentes, origen):
    return [(lazo_dibujo(exterior, origen), [lazo_dibujo(h, origen) for h in huecos])
            for exterior, huecos in componentes]


def entregar(local, origen, specs, particiones=None):
    """El resultado ``local`` en coordenadas del dibujo, con ``local`` y ``origen``."""
    memoria = {}

    def geometria(geo):
        if id(geo) not in memoria:
            nueva = dict(geo)
            memoria[id(geo)] = nueva
            nueva["pieces"] = [lazo_dibujo(p, origen) for p in geo["pieces"]]
            nueva["loops"] = componentes_dibujo(geo["loops"], origen)
            if "bands" in geo:
                nueva["bands"] = [(lo, hi, geometria(g)) for lo, hi, g in geo["bands"]]
        return memoria[id(geo)]

    redes = {}

    def red(parte):
        if id(parte) not in redes:
            salida = copy.copy(parte)
            redes[id(parte)] = salida
            salida.__dict__.pop("_components", None)
            salida.walls = {k: geometria(g) for k, g in parte.walls.items()}
            salida.columns = {k: lazo_dibujo(p, origen) for k, p in parte.columns.items()}
            salida.nodes = [{**n, "point": a_dibujo(n["point"], origen)} for n in parte.nodes]
            for campo in ("tees", "clips", "warnings"):
                setattr(salida, campo, list(getattr(parte, campo)))
            salida.specs = {k: specs[k] for k in parte.specs}
            if getattr(parte, "column_bands", None) is not None:
                salida.column_bands = {k: [(lo, hi, lazo_dibujo(p, origen)) for lo, hi, p in franjas]
                                       for k, franjas in parte.column_bands.items()}
            if getattr(parte, "vertical_networks", None) is not None:
                salida.vertical_networks = [(cotas, red(otra)) for cotas, otra in parte.vertical_networks]
            salida.local, salida.origen = parte, origen
        return redes[id(parte)]

    resultado = red(local)
    if particiones is not None:
        resultado.virtual_partitions = list(particiones)
    return resultado
