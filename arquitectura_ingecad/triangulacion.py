# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: SOLAR: triangulación con cinta métrica (tercer vértice por dos
#   distancias), superficie, ángulos y medidas de control; sin Qt.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Cálculo de la orden SOLAR (traducción mejorada de la rutina SL del usuario).

Sobre un lado conocido A–B se miden con cinta las distancias del tercer
vértice C a A (l1) y a B (l2). C queda a uno u otro lado de A–B. La rutina
original lo calculaba con un SCP de tres puntos; aquí se resuelve en el plano
sin cambiar el SCP del usuario, con la fórmula de Herón en su forma estable
(Kahan) para la superficie y con avisos de triángulo mal condicionado.
"""
import math

TOLERANCIA = 1e-7
# Por debajo de este ángulo en C (o por encima de su suplementario), un error pequeño de la cinta mueve mucho el vértice.
ANGULO_MINIMO = 20.0
# Diferencia admisible en una medida de control (m y fracción de la medida).
CONTROL_ABSOLUTO = 0.05
CONTROL_RELATIVO = 0.01


def _medida(valor, nombre):
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        raise ValueError(f"{nombre}: escriba una distancia") from None
    if not math.isfinite(numero) or numero <= TOLERANCIA:
        raise ValueError(f"{nombre} debe ser mayor que cero")
    return numero


def validar(base, l1, l2):
    """Comprueba la desigualdad triangular; devuelve las tres medidas."""
    base = _medida(base, "La base")
    l1 = _medida(l1, "La distancia desde A")
    l2 = _medida(l2, "La distancia desde B")
    for mayor, a, b in ((base, l1, l2), (l1, base, l2), (l2, base, l1)):
        if a + b <= mayor + TOLERANCIA:
            raise ValueError(
                f"La triangulación es errónea: {a:.3f} + {b:.3f} no supera {mayor:.3f} m "
                "(revise las medidas o el lado de partida)")
    return base, l1, l2


def superficie(a, b, c):
    """Herón en la forma de Kahan, estable para triángulos muy alargados."""
    a, b, c = sorted((a, b, c), reverse=True)
    producto = (a + (b + c)) * (c - (a - b)) * (c + (a - b)) * (a + (b - c))
    return 0.25 * math.sqrt(max(producto, 0.0))


def angulos(base, l1, l2):
    """Ángulos (grados) en A, B y C del triángulo A–B–C."""
    def opuesto(o, x, y):
        coseno = (x * x + y * y - o * o) / (2.0 * x * y)
        return math.degrees(math.acos(max(-1.0, min(1.0, coseno))))
    return opuesto(l2, base, l1), opuesto(l1, base, l2), opuesto(base, l1, l2)


def tercer_vertice(a, b, l1, l2, izquierda=True):
    """C a distancia l1 de A y l2 de B, a la izquierda (o derecha) de A→B."""
    base, l1, l2 = validar(math.dist(a, b), l1, l2)
    ux, uy = (b[0] - a[0]) / base, (b[1] - a[1]) / base
    x = (base * base + l1 * l1 - l2 * l2) / (2.0 * base)
    h = 2.0 * superficie(base, l1, l2) / base
    if not izquierda:
        h = -h
    return (a[0] + x * ux - h * uy, a[1] + x * uy + h * ux)


def a_la_izquierda(a, b, p):
    """True si p queda a la izquierda de A→B (o sobre la recta)."""
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0.0


def triangulo(a, b, l1, l2, izquierda=True):
    """Datos completos de un triángulo medido sobre A–B."""
    c = tercer_vertice(a, b, l1, l2, izquierda)
    base = math.dist(a, b)
    en_a, en_b, en_c = angulos(base, l1, l2)
    avisos = []
    # Un error e en l1 o l2 desplaza C del orden de e / sen(C): solo cuenta el ángulo
    # en el vértice que se calcula. Los de A y B no amplían el error.
    seno = math.sin(math.radians(en_c))
    if seno < math.sin(math.radians(ANGULO_MINIMO)):
        factor = 1.0 / max(seno, TOLERANCIA)
        avisos.append(
            f"triángulo mal condicionado (ángulo de {en_c:.1f}° en el vértice nuevo): "
            f"1 cm de error en la cinta mueve el vértice unos {factor:.1f} cm. "
            "Mida mejor otra diagonal")
    return {"a": tuple(a), "b": tuple(b), "c": c, "base": base, "l1": float(l1), "l2": float(l2),
            "superficie": superficie(base, l1, l2), "angulos": (en_a, en_b, en_c), "avisos": avisos}


def control(p, q, medida):
    """Compara la distancia calculada entre dos vértices con la medida en obra."""
    medida = _medida(medida, "La medida de control")
    calculada = math.dist(p, q)
    diferencia = calculada - medida
    admisible = max(CONTROL_ABSOLUTO, CONTROL_RELATIVO * medida)
    return {"calculada": calculada, "medida": medida, "diferencia": diferencia,
            "relativa": diferencia / medida, "admisible": admisible,
            "correcta": abs(diferencia) <= admisible}


def giro_legible(p, q):
    """Ángulo (grados) de un texto paralelo a P–Q que no queda cabeza abajo."""
    angulo = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    if angulo > 90.0 + TOLERANCIA:
        angulo -= 180.0
    elif angulo <= -90.0 + TOLERANCIA:
        angulo += 180.0
    return angulo


def rotulo_lado(p, q, interior, altura):
    """Posición (centro de la base del texto), giro del rótulo de la medida
    de P–Q, desplazado hacia fuera del triángulo (lejos de ``interior``)."""
    medio = ((p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0)
    largo = math.dist(p, q)
    nx, ny = -(q[1] - p[1]) / largo, (q[0] - p[0]) / largo
    if (interior[0] - medio[0]) * nx + (interior[1] - medio[1]) * ny > 0.0:
        nx, ny = -nx, -ny
    giro = giro_legible(p, q)
    # Fuera del triángulo: si la normal exterior mira «abajo» del texto, la
    # base del texto va algo más lejos para que no pise la línea.
    arriba = (-math.sin(math.radians(giro)), math.cos(math.radians(giro)))
    separacion = 0.3 * altura if nx * arriba[0] + ny * arriba[1] >= 0.0 else 1.3 * altura
    return (medio[0] + nx * separacion, medio[1] + ny * separacion), giro


def baricentro(*puntos):
    return (sum(p[0] for p in puntos) / len(puntos), sum(p[1] for p in puntos) / len(puntos))
