# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: unión y recorte de las caras del recinto con el núcleo existente, sin dependencias externas.
import math

from . import polygon as P
from .soldadura import TOLERANCIA


def poligonos(caras, transformar):
    """Piezas convexas sin solapamiento; las caras repetidas no suman área."""
    union = []
    for cara in caras:
        exterior = cara['outer'] if isinstance(cara, dict) else cara[0]
        huecos = cara.get('holes', []) if isinstance(cara, dict) else cara[1]
        anillo = P.dedupe(transformar(exterior))
        if abs(P.area(anillo)) <= P.EPS_AREA:
            continue
        piezas = P.convex_parts(anillo)
        for hueco in huecos:
            interior = P.dedupe(transformar(hueco))
            if abs(P.area(interior)) > P.EPS_AREA:
                piezas = P.subtract(piezas, interior)
        for existente in union:
            candidatas = []
            for pieza in piezas:
                if P.boxes_apart(P.bbox([pieza]), P.bbox([existente])):
                    candidatas.append(pieza)
                else:
                    candidatas.extend(P.convex_difference(pieza, existente))
            piezas = candidatas
            if not piezas:
                break
        union.extend(piezas)
    return union


def intervalo(a, b, poligono):
    """Parámetros del segmento dentro de un polígono convexo, incluido el contacto."""
    direccion = P.sub(b, a)
    inferior, superior = 0.0, 1.0
    for i, p in enumerate(poligono):
        arista = P.sub(poligono[(i + 1) % len(poligono)], p)
        constante = P.cross(arista, P.sub(a, p))
        pendiente = P.cross(arista, direccion)
        if abs(pendiente) <= 1e-14 * max(1.0, math.hypot(*arista) * math.hypot(*direccion)):
            if constante < -TOLERANCIA * math.hypot(*arista):
                return None
            continue
        corte = -constante / pendiente
        if pendiente > 0:
            inferior = max(inferior, corte)
        else:
            superior = min(superior, corte)
        if inferior > superior:
            return None
    return inferior, superior


def contacto(piezas_a, piezas_b):
    if P.boxes_apart(P.bbox(piezas_a), P.bbox(piezas_b), eps=TOLERANCIA):
        return False
    for pieza_a in piezas_a:
        for pieza_b in piezas_b:
            if P.boxes_apart(P.bbox([pieza_a]), P.bbox([pieza_b]), eps=TOLERANCIA):
                continue
            for i, a in enumerate(pieza_a):
                if intervalo(a, pieza_a[(i + 1) % len(pieza_a)], pieza_b) is not None:
                    return True
            for i, a in enumerate(pieza_b):
                if intervalo(a, pieza_b[(i + 1) % len(pieza_b)], pieza_a) is not None:
                    return True
    return False


def recortar_segmento(a, b, piezas):
    from .vistas import unir_tramos as _union

    intervalos = [valor for pieza in piezas if (valor := intervalo(a, b, pieza)) is not None]
    for inferior, superior in _union(intervalos):
        inicial = tuple(a[i] + (b[i] - a[i]) * inferior for i in (0, 1))
        final = tuple(a[i] + (b[i] - a[i]) * superior for i in (0, 1))
        if math.dist(inicial, final) > TOLERANCIA:
            yield inicial, final
