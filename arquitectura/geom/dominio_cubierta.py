# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: valida y recorta dominios de cubierta por distancias, sin reparar contornos inválidos.
import math

from .soldadura import TOLERANCIA


def area(anillo):
    origen = anillo[0]
    return (
        math.fsum(
            (a[0] - origen[0]) * (b[1] - origen[1]) - (b[0] - origen[0]) * (a[1] - origen[1])
            for a, b in segmentos(anillo)
        )
        / 2
    )


def segmentos(anillo):
    return zip(anillo, anillo[1:] + anillo[:1])


def cruz(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def en_tramo(punto, inicio, final):
    largo = math.dist(inicio, final)
    if largo <= TOLERANCIA:
        return math.dist(punto, inicio) <= TOLERANCIA
    distancia = abs(cruz(inicio, final, punto)) / largo
    parametro = math.fsum((punto[i] - inicio[i]) * (final[i] - inicio[i]) for i in range(2)) / largo
    return distancia <= TOLERANCIA and -TOLERANCIA <= parametro <= largo + TOLERANCIA


def se_cruzan(a, b, c, d):
    if any(en_tramo(p, x, y) for p, x, y in ((a, c, d), (b, c, d), (c, a, b), (d, a, b))):
        return True
    return cruz(a, b, c) * cruz(a, b, d) < 0 and cruz(c, d, a) * cruz(c, d, b) < 0


def anillo_valido(puntos, horario=False):
    if len(puntos) < 3 or not all(len(p) == 2 and all(math.isfinite(v) for v in p) for p in puntos):
        raise ValueError("Contorno de cubierta: al menos tres puntos XY finitos")
    lados = list(segmentos(puntos))
    for indice, (inicio, final) in enumerate(lados):
        if math.dist(inicio, final) <= TOLERANCIA:
            raise ValueError("Lado de cubierta nulo o menor que la tolerancia de soldadura")
        for anterior, (a, b) in enumerate(lados[:indice]):
            if indice - anterior in (1, len(lados) - 1):
                continue
            if se_cruzan(inicio, final, a, b):
                raise ValueError("Contorno de cubierta cruzado o con contacto no adyacente")
    superficie = area(puntos)
    if abs(superficie) <= TOLERANCIA**2 or (superficie < 0) != horario:
        raise ValueError("El exterior debe ser antihorario y los patios horarios, sin área nula")
    return [tuple(p) for p in puntos]


def contiene(punto, anillo):
    if any(en_tramo(punto, a, b) for a, b in segmentos(anillo)):
        return True
    interior = False
    for a, b in segmentos(anillo):
        if (a[1] > punto[1]) != (b[1] > punto[1]):
            corte = a[0] + (punto[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if corte > punto[0]:
                interior = not interior
    return interior


def dominio(exterior, patios=()):
    exterior = anillo_valido(exterior)
    anteriores = []
    for patio in patios:
        patio = anillo_valido(patio, horario=True)
        for otro in [exterior, *anteriores]:
            if any(se_cruzan(a, b, c, d) for a, b in segmentos(patio) for c, d in segmentos(otro)):
                raise ValueError("Patio que toca o cruza otro contorno")
        if not contiene(patio[0], exterior) or any(
            contiene(patio[0], previo) or contiene(previo[0], patio) for previo in anteriores
        ):
            raise ValueError("Patio exterior, superpuesto o anidado")
        anteriores.append(patio)
    return exterior, anteriores


def limpiar(puntos):
    resultado = []
    for punto in puntos:
        if not resultado or math.dist(punto, resultado[-1]) > TOLERANCIA:
            resultado.append(tuple(punto))
    if len(resultado) > 1 and math.dist(resultado[0], resultado[-1]) <= TOLERANCIA:
        resultado.pop()
    return resultado


def triangulos(anillo):
    pendientes = list(anillo if area(anillo) > 0 else reversed(anillo))
    resultado = []
    while len(pendientes) > 3:
        for indice, actual in enumerate(pendientes):
            anterior = pendientes[indice - 1]
            siguiente = pendientes[(indice + 1) % len(pendientes)]
            if cruz(anterior, actual, siguiente) <= TOLERANCIA**2:
                continue
            otros = [
                p
                for j, p in enumerate(pendientes)
                if j not in (indice, (indice - 1) % len(pendientes), (indice + 1) % len(pendientes))
            ]
            if any(
                cruz(anterior, actual, p) >= -(TOLERANCIA**2)
                and cruz(actual, siguiente, p) >= -(TOLERANCIA**2)
                and cruz(siguiente, anterior, p) >= -(TOLERANCIA**2)
                for p in otros
            ):
                continue
            resultado.append([anterior, actual, siguiente])
            pendientes.pop(indice)
            break
        else:
            # Quitar un vértice colineal no modifica la frontera de esta triangulación.
            for indice, actual in enumerate(pendientes):
                if en_tramo(
                    actual, pendientes[indice - 1], pendientes[(indice + 1) % len(pendientes)]
                ):
                    pendientes.pop(indice)
                    break
            else:
                raise ValueError("No se puede triangular el contorno de cubierta")
    if len(pendientes) == 3 and area(pendientes) > TOLERANCIA**2:
        resultado.append(pendientes)
    return resultado


def recortar(poligono, inicio, final, izquierda=True):
    if not poligono:
        return []
    signo = 1 if izquierda else -1
    resultado = []
    for actual, siguiente in segmentos(poligono):
        da = signo * cruz(inicio, final, actual)
        db = signo * cruz(inicio, final, siguiente)
        if da >= 0:
            resultado.append(actual)
        if (da < 0) != (db < 0):
            parametro = da / (da - db)
            resultado.append(
                tuple(actual[i] + parametro * (siguiente[i] - actual[i]) for i in range(2))
            )
    resultado = limpiar(resultado)
    return resultado if len(resultado) >= 3 and abs(area(resultado)) > TOLERANCIA**2 else []


def interseccion(primero, segundo):
    resultado = primero
    for inicio, final in segmentos(segundo):
        resultado = recortar(resultado, inicio, final)
        if not resultado:
            break
    return resultado


def celdas(exterior, patios=()):
    resultado = triangulos(exterior)
    for patio in patios:
        for triangulo in triangulos(patio):
            resultado = restar(resultado, triangulo)
    return resultado


def restar(piezas, cortante):
    nuevas = []
    for pieza in piezas:
        resto = pieza
        for inicio, final in segmentos(cortante):
            fuera = recortar(resto, inicio, final, izquierda=False)
            if fuera:
                nuevas.append(fuera)
            resto = recortar(resto, inicio, final)
            if not resto:
                break
    return nuevas


def centroide(anillo):
    origen = anillo[0]
    suma = [0.0, 0.0]
    for a, b in segmentos(anillo):
        factor = (a[0] - origen[0]) * (b[1] - origen[1]) - (b[0] - origen[0]) * (a[1] - origen[1])
        for indice in range(2):
            suma[indice] += ((a[indice] - origen[indice]) + (b[indice] - origen[indice])) * factor
    return tuple(origen[i] + suma[i] / (6 * area(anillo)) for i in range(2))
