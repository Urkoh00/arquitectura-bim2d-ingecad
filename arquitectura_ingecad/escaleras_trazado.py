# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escalera sobre un recorrido cualquiera: línea de huella, peldaños compensados, mesetas en las esquinas y pasamanos.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Geometría de una escalera a partir de su eje en planta. Módulo puro.

El recorrido es una polilínea por el centro de la escalera, en metros. En cada
esquina, la línea de huella describe un arco alrededor del vértice interior.
Los peldaños se reparten iguales sobre esa línea, que es donde se pisa.

- **Compensada**: la dirección de las contrahuellas gira poco a poco, desde
  unos peldaños antes de la esquina hasta otros tantos después. Así, el lado
  estrecho no acaba en punta.
- **Con mesetas**: las contrahuellas son perpendiculares al tramo y cada esquina
  es una meseta, que absorbe la longitud sobrante.

``e`` es siempre la distancia al borde izquierdo de la escalera, subiendo.
"""
from __future__ import annotations

import math
from bisect import bisect_right
from typing import NamedTuple

TOL = 1e-9
GIRO_MINIMO, GIRO_MAXIMO = math.radians(1.0), math.radians(135.0)
#: m del lado estrecho a la línea de huella en escaleras anchas (DB-SUA 1, 4.1 y 4.2.1)
A_50 = 0.50
#: m: por debajo, dos contrahuellas se juntan y no hay peldaño que construir
ESTRECHO_MINIMO = 0.01
HUELLA_MINIMA = 0.10
PASO_ARCO = math.radians(3.0)


class Linea(NamedTuple):
    """Una contrahuella: su punto en la línea de huella y sus extremos en los dos bordes."""
    s: float
    punto: tuple
    izquierda: tuple
    derecha: tuple
    ui: float              # abscisa en el borde izquierdo
    ud: float              # abscisa en el borde derecho


def _mas(p, v, k=1.0):
    return (p[0] + v[0] * k, p[1] + v[1] * k)


def _angulo(u, v):
    return math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])


def limpiar(puntos):
    """Recorrido sin puntos repetidos ni alineados. ValueError si no sirve para una escalera."""
    salida = []
    for p in puntos:
        p = (float(p[0]), float(p[1]))
        if not all(map(math.isfinite, p)):
            raise ValueError("Escalera: el recorrido tiene coordenadas no válidas")
        if not salida or math.dist(p, salida[-1]) > 1e-6:
            salida.append(p)
    k = 1
    while k < len(salida) - 1:
        u, v = (tuple(b - a for a, b in zip(salida[j], salida[j + 1])) for j in (k - 1, k))
        giro = abs(_angulo(u, v))
        if giro > GIRO_MAXIMO:
            raise ValueError("Escalera: el recorrido vuelve sobre sí mismo; entre dos tramos paralelos ponga otro punto")
        if giro < GIRO_MINIMO:
            salida.pop(k)
        else:
            k += 1
    if len(salida) < 2:
        raise ValueError("Escalera: el recorrido necesita al menos dos puntos")
    return salida


class Polilinea:
    """Borde o paralela de la escalera, con abscisas."""

    def __init__(self, puntos):
        self.puntos = puntos
        self.s = [0.0]
        for a, b in zip(puntos, puntos[1:]):
            self.s.append(self.s[-1] + math.dist(a, b))

    def punto(self, u):
        k = min(max(bisect_right(self.s, u) - 1, 0), len(self.puntos) - 2)
        a, b = self.puntos[k], self.puntos[k + 1]
        t = (u - self.s[k]) / max(self.s[k + 1] - self.s[k], TOL)
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    def cortar(self, p, v):
        """(abscisa, punto) del primer corte de la semirrecta que sale de ``p`` hacia ``v``."""
        mejor = None
        for k, (a, b) in enumerate(zip(self.puntos, self.puntos[1:])):
            d = (b[0] - a[0], b[1] - a[1])
            det = v[0] * d[1] - v[1] * d[0]
            if abs(det) < TOL * max(1.0, math.hypot(*d)):
                continue
            w = (a[0] - p[0], a[1] - p[1])
            t = (w[0] * d[1] - w[1] * d[0]) / det
            x = (w[0] * v[1] - w[1] * v[0]) / det
            if t >= -1e-7 and -1e-7 <= x * math.hypot(*d) and (x - 1) * math.hypot(*d) <= 1e-7 and (
                    mejor is None or t < mejor[0]):
                x = min(1.0, max(0.0, x))
                mejor = (t, self.s[k] + x * (self.s[k + 1] - self.s[k]), _mas(a, d, x))
        if mejor is None:
            raise ValueError("Escalera: una contrahuella no llega al borde; revise el recorrido")
        return mejor[1], mejor[2]

    def entre(self, u0, u1):
        """Vértices del borde situados entre dos abscisas."""
        return [p for p, s in zip(self.puntos, self.s) if u0 + 1e-7 < s < u1 - 1e-7]


class Trazado:
    """El eje de la escalera y sus paralelas."""

    def __init__(self, puntos, ancho):
        self.ejes, self.ancho = limpiar(puntos), float(ancho)
        pares = list(zip(self.ejes, self.ejes[1:]))
        self.largos = [math.dist(a, b) for a, b in pares]
        self.u = [((b[0] - a[0]) / largo, (b[1] - a[1]) / largo) for (a, b), largo in zip(pares, self.largos)]
        self.giros = [_angulo(a, b) for a, b in zip(self.u, self.u[1:])]
        # Distancia de cada esquina al pie de la perpendicular que pasa por el vértice interior.
        self.recortes = [ancho / 2 * math.tan(abs(g) / 2) for g in self.giros]
        antes, despues = [0.0, *self.recortes], [*self.recortes, 0.0]
        self.rectos = [largo - a - b for largo, a, b in zip(self.largos, antes, despues)]
        if min(self.rectos) < -1e-6:
            raise ValueError("Escalera: un lado del recorrido es más corto que el ancho que necesita su esquina")
        self.rectos = [max(0.0, r) for r in self.rectos]
        self.izquierda, self.derecha = self.paralela(0.0), self.paralela(self.ancho)

    @property
    def giro_total(self):
        return math.fsum(self.giros)

    def mismo_sentido(self):
        return all(g > 0 for g in self.giros) or all(g < 0 for g in self.giros)

    def huella_en(self):
        """``e`` de la línea de huella: el eje o, en escaleras anchas, a 50 cm del lado estrecho."""
        if self.giros and self.ancho > 2 * A_50 and self.mismo_sentido():
            return A_50 if self.giros[0] > 0 else self.ancho - A_50
        return self.ancho / 2

    def paralela(self, e):
        """Polilínea a ``e`` del borde izquierdo, con las esquinas en inglete."""
        k, salida = self.ancho / 2 - e, []
        for i, p in enumerate(self.ejes):
            if i in (0, len(self.ejes) - 1):
                u = self.u[0 if i == 0 else -1]
                salida.append(_mas(p, (-u[1], u[0]), k))
            else:
                u, g = self.u[i - 1], self.giros[i - 1]
                salida.append(_mas(_mas(p, (-u[1], u[0]), k), u, -k * math.tan(g / 2)))
        return Polilinea(salida)

    def curva(self, e):
        """Línea de marcha a ``e`` del borde izquierdo: [(tipo, s0, largo, datos)]."""
        k, s, salida, giro = self.ancho / 2 - e, 0.0, [], math.atan2(self.u[0][1], self.u[0][0])
        for i, recto in enumerate(self.rectos):
            u = self.u[i]
            n = (-u[1], u[0])
            inicio = _mas(_mas(self.ejes[i], u, self.recortes[i - 1] if i else 0.0), n, k)
            salida.append(("recta", s, recto, (inicio, u, giro)))
            s += recto
            if i < len(self.giros):
                g = self.giros[i]
                radio = e if g > 0 else self.ancho - e
                lado = 1.0 if g > 0 else -1.0
                centro = _mas(_mas(inicio, u, recto), n, lado * radio)
                salida.append(("arco", s, radio * abs(g), (centro, radio, giro, g)))
                s += radio * abs(g)
                giro += g
        return Curva(salida, s)


class Curva:
    def __init__(self, trozos, largo):
        self.trozos, self.largo = trozos, largo

    def punto(self, s):
        for tipo, s0, largo, datos in self.trozos:
            if s <= s0 + largo + TOL or (tipo, s0) == self.trozos[-1][:2]:
                if tipo == "recta":
                    p, u, _g = datos
                    return _mas(p, u, s - s0)
                centro, radio, g0, g = datos
                lado = 1.0 if g > 0 else -1.0
                a = g0 + g * ((s - s0) / largo if largo > TOL else 0.5)
                return _mas(centro, (math.sin(a), -math.cos(a)), lado * radio)
        raise ValueError("Escalera sin recorrido")

    def muestras(self, paso=PASO_ARCO):
        """[(abscisa, punto)]: los extremos de cada recta y el arco cada 3 grados."""
        puntos = [(0.0, self.punto(0.0))]
        for tipo, s0, largo, datos in self.trozos:
            n = 1 if tipo == "recta" else max(1, math.ceil(abs(datos[3]) / paso))
            for k in range(1, n + 1):
                s = s0 + largo * k / n
                p = self.punto(s)
                if math.dist(p, puntos[-1][1]) > 1e-7:
                    puntos.append((s, p))
        return puntos

    def polilinea(self):
        return [p for _s, p in self.muestras()]


def _direccion(curva, giro0, alcance):
    """Función s → ángulo de marcha suavizado: cada giro se reparte ``alcance`` m antes y después."""
    rampas = [(s0 - min(alcance, s0), s0 + largo + min(alcance, curva.largo - s0 - largo), datos[3])
              for tipo, s0, largo, datos in curva.trozos if tipo == "arco"]

    def angulo(s):
        total = giro0
        for a, b, g in rampas:
            total += g * (min(1.0, max(0.0, (s - a) / (b - a))) if b - a > TOL else (1.0 if s > a else 0.0))
        return total
    return angulo


def _linea(trazado, curva, s, angulo):
    p = curva.punto(s)
    n = (-math.sin(angulo), math.cos(angulo))
    ui, izquierda = trazado.izquierda.cortar(p, n)
    ud, derecha = trazado.derecha.cortar(p, (-n[0], -n[1]))
    return Linea(s, p, izquierda, derecha, ui, ud)


def compensada(trazado, contrahuellas, peldanos=3.0):
    """(líneas, huella) con las contrahuellas repartidas por igual sobre la línea de huella."""
    curva = trazado.curva(trazado.huella_en())
    huella = curva.largo / (contrahuellas - 1)
    if huella < HUELLA_MINIMA:
        raise ValueError("Escalera: el recorrido es demasiado corto para tantos peldaños")
    giro0 = math.atan2(trazado.u[0][1], trazado.u[0][0])
    angulo = _direccion(curva, giro0, peldanos * huella)
    lineas = [_linea(trazado, curva, k * huella, angulo(k * huella)) for k in range(contrahuellas)]
    for a, b in zip(lineas, lineas[1:]):
        if min(b.ui - a.ui, b.ud - a.ud) < ESTRECHO_MINIMO:
            raise ValueError("Escalera: los peldaños se juntan en el lado estrecho; compense más peldaños "
                             "o separe la esquina del arranque y de la llegada")
    return lineas, huella


def _reparto(rectos, contrahuellas, huella):
    """(contrahuellas de cada tramo, huella): la pedida, o la mayor que cabe."""
    def cuentas(h):
        salida = [math.floor(r / h + 1e-7) + 1 for r in rectos]
        for i, n in enumerate(salida):
            if n < 3 and 0 < i < len(salida) - 1:
                salida[i] = 0                 # un lado corto entre dos esquinas: una sola meseta
        return salida

    posibles = sorted({r / k for r in rectos for k in range(1, contrahuellas + 1) if r / k >= HUELLA_MINIMA}, reverse=True)
    for h in [huella, *(p for p in posibles if p < huella)]:
        reparto = cuentas(h)
        if sum(reparto) >= contrahuellas:
            break
    else:
        raise ValueError("Escalera: el recorrido es demasiado corto para tantos peldaños")
    while sum(reparto) > contrahuellas:
        mayor = max(range(len(reparto)), key=lambda i: (reparto[i], -i))
        if reparto[mayor] <= 1:
            raise ValueError("Escalera: faltan peldaños para tantos tramos")
        reparto[mayor] -= 1
    return reparto, h


def con_mesetas(trazado, contrahuellas, huella):
    """(líneas, huella, contrahuellas por tramo)."""
    if not trazado.giros:
        lineas, real = compensada(trazado, contrahuellas, 0.0)
        return lineas, real, [contrahuellas]
    reparto, real = _reparto(trazado.rectos, contrahuellas, huella)
    curva = trazado.curva(trazado.ancho / 2)
    lineas, ultimo = [], len(reparto) - 1
    rectas = [t for t in curva.trozos if t[0] == "recta"]
    for i, (n, (_t, s0, largo, (_p, _u, giro))) in enumerate(zip(reparto, rectas)):
        desde = s0 + largo - (n - 1) * real if i == ultimo else s0      # el último tramo acaba en la llegada
        lineas += [_linea(trazado, curva, desde + k * real, giro) for k in range(n)]
    return lineas, real, [n for n in reparto if n]


def rectas(trazado, grupos, huella):
    """Contrahuellas perpendiculares a su tramo: ``grupos`` = [(tramo, distancia a su inicio, cuántas)]."""
    curva = trazado.curva(trazado.ancho / 2)
    trozos = [t for t in curva.trozos if t[0] == "recta"]
    return [_linea(trazado, curva, trozos[i][1] + desde + k * huella, trozos[i][3][2])
            for i, desde, cuantas in grupos for k in range(cuantas)]


def franja(trazado, a, b):
    """Contorno antihorario entre dos contrahuellas, con los vértices de los bordes."""
    puntos = [a.derecha, *trazado.derecha.entre(a.ud, b.ud), b.derecha,
              b.izquierda, *reversed(trazado.izquierda.entre(a.ui, b.ui)), a.izquierda]
    salida = []
    for p in puntos:
        if not salida or math.dist(p, salida[-1]) > 1e-9:
            salida.append(p)
    if math.dist(salida[0], salida[-1]) <= 1e-9:
        salida.pop()
    return salida


def huellas_a(trazado, lineas, distancia, lado):
    """Huella de cada peldaño a ``distancia`` del lado «estrecho» o «ancho», en el sentido de la marcha.

    Se mide sobre la curva; en el mismo borde (distancia 0), por la cuerda, como
    admite el comentario del DB-SUA 1, 4.2.2. En un tramo recto es lo mismo."""
    medidas = []
    for desde_izquierda in (True, False):
        e = distancia if desde_izquierda else trazado.ancho - distancia
        muestras = trazado.curva(e).muestras()
        curva = Polilinea([p for _s, p in muestras])
        curva.s = [s for s, _p in muestras]          # abscisas de la curva, no de sus cuerdas
        puntos = []
        for linea in lineas:
            v = (linea.izquierda[0] - linea.derecha[0], linea.izquierda[1] - linea.derecha[1])
            largo = math.hypot(*v)
            v = (v[0] / largo, v[1] / largo)
            # La semirrecta sale del borde opuesto para no perder un corte justo en el borde.
            origen, sentido = (linea.derecha, v) if desde_izquierda else (linea.izquierda, (-v[0], -v[1]))
            try:
                puntos.append(curva.cortar(origen, sentido))
            except ValueError:                  # el borde llega más allá que la curva: se mide en el borde
                puntos.append((None, linea.izquierda if desde_izquierda else linea.derecha))
        medidas.append([math.dist(p, q) if not distancia or u is None or v is None else v - u
                        for (u, p), (v, q) in zip(puntos, puntos[1:])])
    izquierda, derecha = medidas
    elegir = []
    for i, (a, b) in enumerate(zip(izquierda, derecha)):
        estrecho_izquierda = lineas[i + 1].ui - lineas[i].ui <= lineas[i + 1].ud - lineas[i].ud
        elegir.append(a if estrecho_izquierda == (lado == "estrecho") else b)
    return elegir


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
linea_de_trazado = _linea
