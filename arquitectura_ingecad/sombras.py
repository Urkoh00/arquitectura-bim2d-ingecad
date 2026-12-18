# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: factor de sombra de un hueco por lo dibujado: voladizos medidos en el modelo, lamas fijas y su combinación.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Sombras de un hueco que salen del dibujo (DA DB-HE/1, enero de 2020).

- **Voladizo** (tabla 16): se busca sobre el hueco el forjado o la cubierta que
  vuela por delante de la fachada. Su vuelo L es el menor a lo ancho del hueco y
  su separación D, la mayor: así nunca se concede más sombra de la que hay. Si hay
  retranqueo, L se mide desde el acristalamiento, como pide la nota de la tabla.
- **Lamas** (tabla 18): horizontales por su inclinación β; verticales por su
  ángulo σ con la normal a la fachada, positivo en sentido horario. Entre dos
  ángulos de la tabla se toma el valor que da menos sombra; fuera de ella, o con
  D/L mayor que 1, no se concede sombra.
- **Combinación.** El DA no dice cómo se combinan. Varios obstáculos juntos dan al
  menos la sombra del que más da, así que se toma el **menor** Fsh de los presentes.
  No se multiplican.

El módulo es puro: también viaja a la extensión de IngeTrazo.
"""
from __future__ import annotations

import math

TOLERANCIA = 0.005           # m: un forjado que nace a menos de esto de la cara sigue siendo vuelo
EPSILON = 1e-6               # m: se mide a ambos lados de cada vértice, no sobre él

# Tabla 18. Lamas horizontales: β 0, 30 y 60.
ANGULOS_H = (0.0, 30.0, 60.0)
_HORIZONTALES = {"S": (0.49, 0.42, 0.26), "SE": (0.54, 0.44, 0.26), "E": (0.57, 0.45, 0.27)}
# Lamas verticales: σ −60, −45, −30, 0, 30, 45 y 60.
ANGULOS_V = (-60.0, -45.0, -30.0, 0.0, 30.0, 45.0, 60.0)
_VERTICALES = {
    "S": (0.37, 0.44, 0.49, 0.53, 0.47, 0.41, 0.32),
    "SE": (0.46, 0.53, 0.56, 0.56, 0.47, 0.40, 0.30),
    "E": (0.39, 0.47, 0.54, 0.63, 0.55, 0.45, 0.32),
    "O": (0.44, 0.52, 0.58, 0.63, 0.50, 0.41, 0.29),
    "SO": (0.38, 0.44, 0.50, 0.56, 0.53, 0.48, 0.38),
}
NOMBRES = {"retranqueo": "retranqueo", "voladizo": "voladizo", "lamas": "lamas fijas"}


def _en_tabla(angulo, angulos, valores):
    """Valor de la tabla; entre dos columnas, el que da menos sombra (el mayor)."""
    for k, a in enumerate(angulos):
        if abs(angulo - a) <= 1e-9:
            return valores[k]
        if k and angulos[k - 1] < angulo < a:
            return max(valores[k - 1], valores[k])
    return None


def factor_lamas(orientacion, direccion, angulo, ancho, paso):
    """(Fsh, motivo). Sin tabla para esa orientación vale 1, como el valor simplificado del norte."""
    if direccion not in ("horizontales", "verticales"):
        raise ValueError("Lamas: horizontales o verticales")
    if min(ancho, paso) <= 0:
        raise ValueError("Lamas: ancho y paso positivos")
    if paso / ancho > 1 + 1e-9:
        return 1.0, "Lamas con un paso mayor que su ancho (D/L > 1): fuera de la tabla 18"
    if direccion == "horizontales":
        grupo = {"SO": "SE", "O": "E"}.get(orientacion, orientacion)
        if grupo not in _HORIZONTALES:
            return 1.0, ""
        valor = _en_tabla(angulo, ANGULOS_H, _HORIZONTALES[grupo])
    else:
        if orientacion not in _VERTICALES:
            return 1.0, ""
        valor = _en_tabla(angulo, ANGULOS_V, _VERTICALES[orientacion])
    if valor is None:
        return 1.0, f"Lamas a {angulo:g}°: fuera de la tabla 18".replace(".", ",")
    return valor, ""


def combinar(factores):
    """(Fsh, causa) de {causa: Fsh}: el menor. Sin ninguno, (1, '')."""
    presentes = {c: v for c, v in factores.items() if v is not None}
    if not presentes:
        return 1.0, ""
    causa = min(presentes, key=lambda c: (presentes[c], list(presentes).index(c)))
    return presentes[causa], causa


# ---------------------------------------------------------------- voladizos medidos

def _cortes(anillos, s):
    """Intervalos de d en los que la recta s = cte está dentro de la región (coordenadas locales).

    ``anillos``: el contorno y sus huecos; se cuentan los cruces con todos."""
    d = []
    for poligono in anillos:
        n = len(poligono)
        for k in range(n):
            (s0, d0), (s1, d1) = poligono[k], poligono[(k + 1) % n]
            if (s0 - s) * (s1 - s) < 0:
                d.append(d0 + (d1 - d0) * (s - s0) / (s1 - s0))
    d.sort()
    return list(zip(d[0::2], d[1::2]))


def _local(fachada, punto):
    x, y = punto[0] - fachada["origen"][0], punto[1] - fachada["origen"][1]
    t, n = fachada["t"], fachada["n"]
    return (x * t[0] + y * t[1], x * n[0] + y * n[1])


def _mundo(fachada, s, d):
    o, t, n = fachada["origen"], fachada["t"], fachada["n"]
    return (o[0] + t[0] * s + n[0] * d, o[1] + t[1] * s + n[1] * d)


def _muestras(fachada, celdas):
    s0, s1 = fachada["s0"], fachada["s1"]
    puntos = {s0 + EPSILON, s1 - EPSILON}
    for anillos, _cota in celdas:
        for p in (p for anillo in anillos for p in anillo):
            s = _local(fachada, p)[0]
            if s0 < s < s1:
                puntos.update((s - EPSILON, s + EPSILON))
    orden = sorted(p for p in puntos if s0 < p < s1)
    return sorted({*orden, *((a + b) / 2 for a, b in zip(orden, orden[1:]))})


def _vuelo(fachada, celdas, s):
    """(L, cotas del intradós a lo largo del vuelo) en una sección s, o (0, [])."""
    tramos = []
    for anillos, cota in celdas:
        local = [[_local(fachada, p) for p in anillo] for anillo in anillos]
        for d0, d1 in _cortes(local, s):
            if d1 > max(d0, 0.0):
                d0 = max(d0, 0.0)
                tramos.append((d0, d1, cota(_mundo(fachada, s, d0)), cota(_mundo(fachada, s, d1))))
    tramos.sort()
    alcance, cotas = 0.0, []
    for d0, d1, z0, z1 in tramos:
        if d0 > alcance + TOLERANCIA:
            break
        if d1 > alcance:
            alcance = d1
        cotas += [z0, z1]
    return alcance, cotas


def voladizo(fachada, superficies, cota_hueco):
    """El voladizo más próximo por encima del hueco, o None.

    ``fachada``: {'origen', 't', 'n', 's0', 's1'}: punto de la cara exterior, su
    dirección, la normal hacia fuera y el tramo del hueco en ella.
    ``superficies``: [{'id', 'nombre', 'celdas': [(anillos, cota(punto) del intradós)]}]; los
    anillos son el contorno y sus huecos.
    Devuelve {'id', 'nombre', 'vuelo', 'separacion'} con el vuelo desde la cara.
    """
    mejor = None
    for superficie in superficies:
        celdas = superficie["celdas"]
        vuelos, cotas = [], []
        for s in _muestras(fachada, celdas):
            largo, zs = _vuelo(fachada, celdas, s)
            vuelos.append(largo)
            cotas += zs
        if not vuelos or min(vuelos) <= TOLERANCIA or min(cotas) < cota_hueco - 1e-6:
            continue                    # no cubre todo el hueco, o no está encima
        separacion = max(max(cotas) - cota_hueco, 0.0)
        if mejor is None or separacion < mejor["separacion"]:
            mejor = {"id": superficie["id"], "nombre": superficie["nombre"],
                     "vuelo": min(vuelos), "separacion": separacion}
    return mejor
