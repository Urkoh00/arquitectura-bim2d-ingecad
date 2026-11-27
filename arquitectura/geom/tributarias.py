# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: particiona paños por características de máxima pendiente, sin muestreo.
import math

from . import dominio_cubierta as D
from .soldadura import TOLERANCIA


def evaluar(coeficientes, punto):
    return math.fsum(
        (coeficientes[0] * punto[0], coeficientes[1] * punto[1], coeficientes[2])
    )


def lineal(funcion):
    constante = funcion((0.0, 0.0))
    return (funcion((1.0, 0.0)) - constante, funcion((0.0, 1.0)) - constante, constante)


def recortar(poligono, condicion):
    """Conserva h(x,y)>=0; no identifica vértices mediante sus decimales."""
    resultado = []
    for a, b in D.segmentos(poligono):
        da, db = evaluar(condicion, a), evaluar(condicion, b)
        if da >= 0:
            resultado.append(a)
        if (da < 0) != (db < 0):
            parametro = da / (da - db)
            resultado.append(tuple(a[i] + parametro * (b[i] - a[i]) for i in range(2)))
    resultado = D.limpiar(resultado)
    return (
        resultado
        if len(resultado) >= 3 and abs(D.area(resultado)) > TOLERANCIA**2
        else []
    )


def aplicar(poligono, condiciones):
    for condicion in condiciones:
        poligono = recortar(poligono, condicion)
        if not poligono:
            break
    return poligono


def datos_salida(arista, direccion, transformar=lambda p: p):
    a, b = arista["a"], arista["b"]
    lado = [b[i] - a[i] for i in range(2)]
    divisor = lado[0] * direccion[1] - lado[1] * direccion[0]
    if abs(divisor) <= TOLERANCIA * math.hypot(*lado):
        return None

    def tiempo(punto):
        punto = transformar(punto)
        return (lado[0] * (a[1] - punto[1]) - lado[1] * (a[0] - punto[0])) / divisor

    def parametro(punto):
        origen = transformar(punto)
        t = tiempo(punto)
        return math.fsum(
            (origen[i] + t * direccion[i] - a[i]) * lado[i] for i in range(2)
        ) / math.fsum(v * v for v in lado)

    t, u = lineal(tiempo), lineal(parametro)
    return {
        "t": t,
        "u": u,
        "condiciones": [t, u, (-u[0], -u[1], 1 - u[2])],
        "salida": lambda p: [
            transformar(p)[i] + tiempo(p) * direccion[i] for i in range(2)
        ],
    }


def salidas_faceta(faceta, aristas):
    gradiente = faceta["plane"]["gradient"]
    modulo = math.hypot(*gradiente)
    if modulo <= TOLERANCIA:
        raise ValueError(
            "El paño plano requiere un proyecto de pendientes para calcular tributarias"
        )
    direccion = [-v / modulo for v in gradiente]
    resultado = []
    for arista in aristas:
        if faceta["id"] not in arista["facet_ids"]:
            continue
        medio = [(arista["a"][i] + arista["b"][i]) / 2 for i in range(2)]
        for anillo in [faceta["outer"], *faceta["holes"]]:
            for a, b in D.segmentos(anillo):
                if not D.en_tramo(medio, a, b):
                    continue
                cruz = (b[0] - a[0]) * direccion[1] - (b[1] - a[1]) * direccion[0]
                if cruz < -TOLERANCIA * math.dist(a, b):
                    resultado.append(arista)
    return direccion, resultado


def repartir(poligonos, salidas, direccion, transformar=lambda p: p):
    """Resta las sombras de salidas anteriores en paños no convexos.

    Una franja extruida desde cada borde se solaparía al volver a entrar en
    un paño en L. La comparación de tiempos afines asigna solo la primera
    intersección real de cada trayectoria, también después de un quiebro.
    """
    candidatos = [
        (arista, datos_salida(arista, direccion, transformar)) for arista in salidas
    ]
    for arista, datos in candidatos:
        if datos is None:
            continue
        for original in poligonos:
            pieza = aplicar(original, datos["condiciones"])
            pendientes = [pieza] if pieza else []
            for otra, contraria in candidatos:
                if otra is arista or contraria is None or not pendientes:
                    continue
                diferencia = tuple(datos["t"][i] - contraria["t"][i] for i in range(3))
                sombra = aplicar(original, [*contraria["condiciones"], diferencia])
                if sombra:
                    pendientes = D.restar(pendientes, sombra)
            for pieza in pendientes:
                yield arista, pieza, datos
