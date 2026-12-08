# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: frontera cerrada de celdas con suelo y techo afines, sin caras interiores ni claves redondeadas.
import itertools
import math

from . import dominio_cubierta as D
from .soldadura import TOLERANCIA, Soldador


def altura(plano, punto):
    origen = plano["point"]
    return origen[2] + math.fsum(plano["gradient"][i] * (punto[i] - origen[i]) for i in range(2))


def horizontal(cota):
    return {"point": [0.0, 0.0, cota], "gradient": [0.0, 0.0]}


def _mismo_plano(primero, segundo, puntos):
    return all(abs(altura(primero, p) - altura(segundo, p)) <= TOLERANCIA for p in puntos)


def _lazo_valido(puntos):
    resultado = []
    for punto in puntos:
        if not resultado or math.dist(punto, resultado[-1]) > TOLERANCIA:
            resultado.append(tuple(punto))
    if len(resultado) > 1 and math.dist(resultado[0], resultado[-1]) <= TOLERANCIA:
        resultado.pop()
    if len(resultado) < 3:
        return []
    origen = resultado[0]
    area_doble = [0.0, 0.0, 0.0]
    for a, b in D.segmentos(resultado):
        u = [a[i] - origen[i] for i in range(3)]
        v = [b[i] - origen[i] for i in range(3)]
        for i in range(3):
            area_doble[i] += u[(i + 1) % 3] * v[(i + 2) % 3] - u[(i + 2) % 3] * v[(i + 1) % 3]
    return resultado if math.sqrt(math.fsum(v * v for v in area_doble)) > TOLERANCIA**2 else []


def _nodificar(caras):
    soldador = Soldador()
    for cara in caras:
        for punto in cara:
            soldador.indice(punto)
    vertices = soldador.representantes
    resultado = []
    for cara in caras:
        anillo = []
        for inicio, final in D.segmentos(cara):
            rumbo = [final[i] - inicio[i] for i in range(3)]
            largo2 = math.fsum(v * v for v in rumbo)
            if largo2 <= TOLERANCIA**2:
                continue
            # El representante puede caer unas ulps antes del extremo calculado.
            # Cada arista conserva explícitamente su inicio, aunque la proyección
            # de ese mismo representante dé un parámetro ligeramente negativo.
            pasos = [(0.0, soldador.punto(inicio))]
            for punto in vertices:
                parametro = math.fsum((punto[i] - inicio[i]) * rumbo[i] for i in range(3)) / largo2
                if not 0 < parametro < 1:
                    continue
                proyectado = [inicio[i] + parametro * rumbo[i] for i in range(3)]
                if math.dist(punto, proyectado) <= TOLERANCIA:
                    pasos.append((parametro, punto))
            for _parametro, punto in sorted(pasos):
                if not anillo or math.dist(punto, anillo[-1]) > TOLERANCIA:
                    anillo.append(punto)
        if valido := _lazo_valido(anillo):
            resultado.append((valido, []))
    return resultado


def frontera(celdas):
    """Cada celda es (polígono convexo antihorario, plano inferior, plano superior).

    Las celdas pueden apilarse o encontrarse por sus lados. Sus interiores no
    se solapan. Se restan las tapas comunes y los intervalos laterales cubiertos.
    """
    celdas = [(D.limpiar(p), bajo, alto) for p, bajo, alto in celdas]
    caras = []
    volumen = []
    for indice, (poligono, bajo, alto) in enumerate(celdas):
        if not poligono or any(altura(alto, p) < altura(bajo, p) - TOLERANCIA for p in poligono):
            raise ValueError("Celda afín con techo inferior al suelo")
        centro = D.centroide(poligono)
        volumen.append(D.area(poligono) * (altura(alto, centro) - altura(bajo, centro)))
        for plano, superior in ((bajo, False), (alto, True)):
            piezas = [poligono]
            for otro_indice, (otro, bajo_otro, alto_otro) in enumerate(celdas):
                if indice == otro_indice:
                    continue
                contrario = bajo_otro if superior else alto_otro
                if _mismo_plano(plano, contrario, [*poligono, *otro]):
                    piezas = D.restar(piezas, otro)
            for pieza in piezas:
                cara = [(p[0], p[1], altura(plano, p)) for p in pieza]
                if not superior:
                    cara.reverse()
                if valido := _lazo_valido(cara):
                    caras.append(valido)
    soldador = Soldador()
    for poligono, _bajo, _alto in celdas:
        for punto in poligono:
            soldador.indice((*punto, 0.0))
    esquinas = [p[:2] for p in soldador.representantes]
    tramos = {}
    for indice, (poligono, bajo, alto) in enumerate(celdas):
        for inicio, final in D.segmentos(poligono):
            rumbo = [final[i] - inicio[i] for i in range(2)]
            largo2 = math.fsum(v * v for v in rumbo)
            puntos = [p for p in esquinas if D.en_tramo(p, inicio, final)]
            puntos.sort(
                key=lambda p: math.fsum((p[i] - inicio[i]) * rumbo[i] for i in range(2)) / largo2
            )
            for a, b in itertools.pairwise(puntos):
                ia = soldador.indice((*a, 0.0))
                ib = soldador.indice((*b, 0.0))
                if ia != ib:
                    tramos.setdefault(tuple(sorted((ia, ib))), []).append(
                        (indice, a, b, bajo, alto)
                    )
    for vecinos in tramos.values():
        for indice, inicio, final, bajo, alto in vecinos:
            otros = [(piso, techo) for otro, _a, _b, piso, techo in vecinos if otro != indice]
            planos = [bajo, alto, *[plano for pareja in otros for plano in pareja]]
            cortes = [0.0, 1.0]
            for numero, primero in enumerate(planos):
                for segundo in planos[:numero]:
                    da = altura(primero, inicio) - altura(segundo, inicio)
                    db = altura(primero, final) - altura(segundo, final)
                    if da * db < 0:
                        cortes.append(da / (da - db))
            cortes = sorted(set(cortes))
            for ta, tb in itertools.pairwise(cortes):
                a = tuple(inicio[i] + ta * (final[i] - inicio[i]) for i in range(2))
                b = tuple(inicio[i] + tb * (final[i] - inicio[i]) for i in range(2))
                if math.dist(a, b) <= TOLERANCIA:
                    continue
                medio = tuple((a[i] + b[i]) / 2 for i in range(2))
                ordenados = sorted(planos, key=lambda plano: altura(plano, medio))
                for piso, techo in itertools.pairwise(ordenados):
                    z = (altura(piso, medio) + altura(techo, medio)) / 2
                    if altura(techo, medio) - altura(piso, medio) <= TOLERANCIA:
                        continue
                    if not altura(bajo, medio) < z < altura(alto, medio):
                        continue
                    if any(altura(p, medio) < z < altura(t, medio) for p, t in otros):
                        continue
                    cara = [
                        (*a, altura(piso, a)),
                        (*b, altura(piso, b)),
                        (*b, altura(techo, b)),
                        (*a, altura(techo, a)),
                    ]
                    if valido := _lazo_valido(cara):
                        caras.append(valido)
    return _nodificar(caras), math.fsum(volumen)
