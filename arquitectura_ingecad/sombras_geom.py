# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: factor de sombra de julio de un hueco por cálculo geométrico: sombras proyectadas, unidas y ponderadas.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Fsh;obst de un hueco calculado con la geometría del modelo.

El DB-HE define el Fsh;obst como la reducción de la irradiación solar incidente
de julio por el sombreamiento permanente de los obstáculos exteriores, y la Guía
de aplicación dice que, para las protecciones fijas, «se obtiene calculando el
porcentaje de rayos solares que la protección bloquea». Eso es lo que se hace aquí:

1. Para cada hora de julio del clima de referencia (.MET del CTE) se toma la
   posición del sol y las irradiancias directa y difusa sobre la horizontal.
2. Cada cara del modelo que está por delante del vidrio se proyecta sobre su
   plano en la dirección del sol. Las sombras de todos los elementos se **unen**:
   lo que tapan dos a la vez cuenta una sola vez.
3. La directa que llega es la de la parte soleada del hueco. La difusa se reduce
   por la parte del cielo que ven tapada, con cielo isótropo.
4. Fsh;obst = (directa + difusa que llega) / (directa + difusa sin obstáculos).

La reflejada por el suelo se toma con un albedo de 0,2 y suelo isótropo: llega al
hueco desde abajo, y la reducen los obstáculos que tapan el suelo que ve.
Las jambas y el dintel son las caras del propio muro, así que salen exactos según
el espesor del muro y la posición del vidrio.

El módulo es puro: también viaja a la extensión de IngeTrazo.
"""
from __future__ import annotations

import math

from .geom import dominio_cubierta as D
from .geom import polygon as P

JULIO = 7
DIAS_MUESTRA = (1, 16, 31)       # geometría del sol a principio, mitad y final de julio
COS_MINIMO = 0.05                # bajo esto la directa normal no es fiable: sol rasante
PASO_CIELO = 15.0                # grados de la malla del cielo para la difusa
ALBEDO = 0.2                     # reflectancia del suelo
EPSILON = 1e-6


# ----------------------------------------------------------------- clima

def leer_met(texto, nombre=""):
    """{'nombre', 'latitud', 'longitud', 'horas': [(dia, hora, directa, difusa, azimut, cenit)]} de julio.

    Formato del documento «Climas de referencia» (febrero de 2017): línea de nombre,
    línea de latitud, longitud, altitud y meridiano, y 8760 líneas horarias."""
    lineas = [linea for linea in texto.splitlines() if linea.strip()]
    if len(lineas) < 3:
        raise ValueError(f"Clima {nombre}: fichero .MET incompleto")
    try:
        latitud, longitud = (float(v) for v in lineas[1].split()[:2])
    except ValueError as error:
        raise ValueError(f"Clima {nombre}: la segunda línea debe dar latitud y longitud") from error
    horas = []
    for numero, linea in enumerate(lineas[2:], start=3):
        campos = linea.split()
        if len(campos) < 13:
            raise ValueError(f"Clima {nombre}: línea {numero} con menos de 13 campos")
        try:
            mes, dia, hora = int(campos[0]), int(campos[1]), int(campos[2])
            directa, difusa = float(campos[5]), float(campos[6])
            azimut, cenit = float(campos[11]), float(campos[12])
        except ValueError as error:
            raise ValueError(f"Clima {nombre}: línea {numero} no numérica") from error
        if mes == JULIO:
            horas.append((dia, hora, directa, difusa, azimut, cenit))
    if len(horas) != 31 * 24:
        raise ValueError(f"Clima {nombre}: julio debe tener 744 horas y tiene {len(horas)}")
    return {"nombre": lineas[0].strip(), "latitud": latitud, "longitud": longitud, "horas": horas}


def hacia_el_sol(azimut, cenit, norte=0.0):
    """Vector unitario hacia el sol en el dibujo.

    ``azimut`` del .MET: desde el sur, negativo hacia el este. ``norte``: como en
    PARAMETROSARQ, en grados horarios desde +Y."""
    rumbo = math.radians(norte + 180.0 + azimut)          # horario desde el norte del dibujo
    z = math.radians(cenit)
    return (math.sin(rumbo) * math.sin(z), math.cos(rumbo) * math.sin(z), math.cos(z))


# --------------------------------------------------------------- escena

def celdas_convexas(cara):
    """Piezas convexas 3D de una cara plana {'outer', 'holes'}."""
    exterior = [tuple(map(float, p)) for p in cara["outer"]]
    if len(exterior) < 3:
        return []
    o = exterior[0]
    normal = [0.0, 0.0, 0.0]
    for a, b in zip(exterior, exterior[1:] + exterior[:1]):
        normal[0] += (a[1] - b[1]) * (a[2] + b[2])
        normal[1] += (a[2] - b[2]) * (a[0] + b[0])
        normal[2] += (a[0] - b[0]) * (a[1] + b[1])
    largo = math.sqrt(sum(v * v for v in normal))
    if largo <= EPSILON:
        return []
    normal = [v / largo for v in normal]
    eje = (1.0, 0.0, 0.0) if abs(normal[0]) < 0.9 else (0.0, 1.0, 0.0)
    u = _unit(_cruz(normal, eje))
    v = _cruz(normal, u)
    plano = lambda p: (sum((p[i] - o[i]) * u[i] for i in range(3)), sum((p[i] - o[i]) * v[i] for i in range(3)))
    espacio = lambda q: tuple(o[i] + u[i] * q[0] + v[i] * q[1] for i in range(3))
    anillo = [plano(p) for p in exterior]
    if D.area(anillo) < 0:
        anillo.reverse()
    huecos = []
    for hueco in cara.get("holes") or ():
        h = [plano(tuple(map(float, p))) for p in hueco]
        huecos.append(h if D.area(h) > 0 else h[::-1])
    try:
        piezas = D.celdas(anillo, huecos)
    except (ValueError, ZeroDivisionError):
        piezas = []
    return [[espacio(q) for q in pieza] for pieza in piezas if abs(D.area(pieza)) > 1e-9]


def _cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(v):
    largo = math.sqrt(sum(c * c for c in v))
    return tuple(c / largo for c in v)


def escena(elementos, excluir=()):
    """[(grupo, nombre, celdas convexas)] de los elementos del contrato que pueden dar sombra.

    No cuentan los recintos, los vacíos, los elementos virtuales ni las protecciones
    móviles (contraventanas, persianas y toldos): esas van en el g del vidrio."""
    salida = []
    for el in elementos:
        clase = el.get("ifc_class")
        if el.get("id") in excluir or clase in ("IfcSpace", "IfcOpeningElement", "IfcVirtualElement"):
            continue
        if clase == "IfcShadingDevice" and (el.get("params") or {}).get("shading_kind") not in ("lamas", "aletas",
                                                                                            "obstaculo"):
            continue
        celdas = [c for cara in el.get("faces") or () for c in celdas_convexas(cara)]
        if celdas:
            salida.append((el["id"], el.get("name") or clase, celdas))
    return salida


# ------------------------------------------------------- hueco y sombras

class Hueco:
    """El hueco en el plano de su vidrio: origen (abajo, al inicio), t a lo largo, n hacia fuera."""

    def __init__(self, origen, t, n, ancho, alto):
        self.o, self.ancho, self.alto = tuple(origen), float(ancho), float(alto)
        self.t = _unit((t[0], t[1], 0.0))
        self.n = _unit((n[0], n[1], 0.0))
        self.rect = [(0.0, 0.0), (self.ancho, 0.0), (self.ancho, self.alto), (0.0, self.alto)]
        self.area = self.ancho * self.alto

    def w(self, p):
        return sum((p[i] - self.o[i]) * self.n[i] for i in range(3))

    def plano(self, p):
        return (sum((p[i] - self.o[i]) * self.t[i] for i in range(3)), p[2] - self.o[2])

    def sombra(self, celda, s):
        """Sombra sobre el plano del vidrio de una celda convexa con el sol en ``s``, o None."""
        sw = sum(s[i] * self.n[i] for i in range(3))
        if sw <= EPSILON:
            return None
        delante = _recortar_delante([(p, self.w(p)) for p in celda])
        if len(delante) < 3:
            return None
        proyeccion = []
        for p, w in delante:
            k = w / sw
            proyeccion.append(self.plano((p[0] - s[0] * k, p[1] - s[1] * k, p[2] - s[2] * k)))
        xs, ys = [q[0] for q in proyeccion], [q[1] for q in proyeccion]
        if max(xs) <= 0 or min(xs) >= self.ancho or max(ys) <= 0 or min(ys) >= self.alto:
            return None
        if abs(P.area(proyeccion)) <= 1e-12:
            return None
        return proyeccion if P.area(proyeccion) > 0 else proyeccion[::-1]


def _recortar_delante(vertices):
    """Parte de un polígono convexo con w ≥ 0 (por delante del plano del vidrio)."""
    if all(w >= 0 for _p, w in vertices):
        return vertices
    salida = []
    for (p, wp), (q, wq) in zip(vertices, vertices[1:] + vertices[:1]):
        if wp >= 0:
            salida.append((p, wp))
        if (wp >= 0) != (wq >= 0):
            k = wp / (wp - wq)
            salida.append((tuple(p[i] + (q[i] - p[i]) * k for i in range(3)), 0.0))
    return salida


def soleado(hueco, grupos, s):
    """(fracción soleada con todo, {grupo: fracción soleada con ese grupo solo})."""
    total = [list(hueco.rect)]
    solos = {}
    for grupo, _nombre, celdas in grupos:
        propias = [hueco.sombra(c, s) for c in celdas]
        propias = [p for p in propias if p]
        if not propias:
            continue
        solo = [list(hueco.rect)]
        for sombra in propias:
            total = P.subtract(total, sombra)
            solo = P.subtract(solo, sombra)
        solos[grupo] = _area(solo) / hueco.area
    return _area(total) / hueco.area, solos


def _area(piezas):
    return math.fsum(abs(P.area(p)) for p in piezas)


def _cielo(hueco, signo=1.0):
    """Direcciones del cielo (o del suelo, con ``signo`` −1) delante del hueco, con su peso."""
    salida = []
    paso = math.radians(PASO_CIELO)
    for i in range(int(90 / PASO_CIELO)):
        alt = signo * (i + 0.5) * paso
        for j in range(int(180 / PASO_CIELO)):
            rel = -math.pi / 2 + (j + 0.5) * paso
            d = (math.cos(alt) * (hueco.n[0] * math.cos(rel) + hueco.t[0] * math.sin(rel)),
                 math.cos(alt) * (hueco.n[1] * math.cos(rel) + hueco.t[1] * math.sin(rel)),
                 math.sin(alt))
            coseno = d[0] * hueco.n[0] + d[1] * hueco.n[1]
            if coseno > EPSILON:
                salida.append((d, coseno * abs(math.cos(alt)) * paso * paso))
    return salida


def factor(hueco, grupos, clima, norte=0.0):
    """{'Fsh', 'directa', 'difusa', 'por_elemento': {grupo: Fsh solo}, 'nombres': {grupo: nombre}}."""
    nombres = {g: n for g, n, _c in grupos}
    # Geometría del sol: tres días de julio por cada hora; cada hora toma el día más próximo.
    muestras = {}
    for dia, hora, directa, _difusa, azimut, cenit in clima["horas"]:
        if dia in DIAS_MUESTRA and cenit < 90.0:
            s = hacia_el_sol(azimut, cenit, norte)
            muestras[(dia, hora)] = soleado(hueco, grupos, s)
    llega = sin = 0.0
    llega_solo = {g: 0.0 for g in nombres}
    directa_llega = directa_sin = 0.0
    for dia, hora, directa, difusa, azimut, cenit in clima["horas"]:
        if cenit >= 90.0 or directa <= 0.0:
            continue
        s = hacia_el_sol(azimut, cenit, norte)
        incidencia = s[0] * hueco.n[0] + s[1] * hueco.n[1]
        if incidencia <= 0.0:
            continue
        normal = directa / max(math.cos(math.radians(cenit)), COS_MINIMO)
        cerca = min(DIAS_MUESTRA, key=lambda d: (abs(d - dia), d))
        fraccion, solos = muestras.get((cerca, hora)) or soleado(hueco, grupos, s)
        energia = normal * incidencia
        directa_sin += energia
        directa_llega += energia * fraccion
        for g in nombres:
            llega_solo[g] += energia * solos.get(g, 1.0)
    # Difusa isótropa del cielo y reflejada isótropa del suelo, en un plano vertical.
    cielo, cielo_solo = _visto(hueco, grupos, nombres, 1.0)
    suelo, suelo_solo = _visto(hueco, grupos, nombres, -1.0)
    sol_arriba = [h for h in clima["horas"] if h[5] < 90.0]
    difusa_sin = 0.5 * math.fsum(h[3] for h in sol_arriba)
    reflejada_sin = 0.5 * ALBEDO * math.fsum(h[2] + h[3] for h in sol_arriba)
    sin = directa_sin + difusa_sin + reflejada_sin
    llega = directa_llega + difusa_sin * cielo + reflejada_sin * suelo
    if sin <= 0.0:
        return {"Fsh": 1.0, "directa": 1.0, "difusa": 1.0, "por_elemento": {}, "nombres": nombres}
    por_elemento = {g: (llega_solo[g] + difusa_sin * cielo_solo[g] + reflejada_sin * suelo_solo[g]) / sin
                    for g in nombres}
    return {"Fsh": llega / sin, "directa": directa_llega / directa_sin if directa_sin else 1.0,
            "difusa": cielo, "reflejada": suelo, "irradiacion": sin / 1000.0,
            "por_elemento": {g: v for g, v in por_elemento.items() if v < 1.0 - 1e-6}, "nombres": nombres}


def _visto(hueco, grupos, nombres, signo):
    """(fracción vista del cielo o del suelo, {grupo: la misma con ese grupo solo})."""
    direcciones = _cielo(hueco, signo)
    total = math.fsum(p for _d, p in direcciones)
    visto, solo = 0.0, {g: 0.0 for g in nombres}
    for d, peso in direcciones:
        fraccion, solos = soleado(hueco, grupos, d)
        visto += peso * fraccion
        for g in nombres:
            solo[g] += peso * solos.get(g, 1.0)
    return visto / total, {g: v / total for g, v in solo.items()}


# ------------------------------------------------- perfil de obstrucción

def perfil(hueco, grupos, paso=10.0):
    """[(azimut relativo, elevación)] de lo que tapa el horizonte desde el centro del hueco.

    Azimut relativo a la normal de la fachada, positivo en sentido horario visto desde
    arriba (a la derecha de quien mira hacia fuera); de −90 a 90 grados.
    Sirve para el patrón de sombras de CE3X o las sombras de HULC."""
    centro = tuple(hueco.o[i] + hueco.t[i] * hueco.ancho / 2 for i in range(2)) + (hueco.o[2] + hueco.alto / 2,)
    tramos = int(180 / paso)
    maximo = [0.0] * tramos
    for _grupo, _nombre, celdas in grupos:
        for celda in celdas:
            puntos = _recortar_delante([(p, hueco.w(p)) for p in celda])
            if len(puntos) < 3:
                continue
            bordes = []
            for (a, _wa), (b, _wb) in zip(puntos, puntos[1:] + puntos[:1]):
                # Tantas muestras como hagan falta para no saltarse ningún tramo de azimut.
                cerca = max(min(math.dist(a, centro), math.dist(b, centro)), 0.05)
                n = min(4000, max(2, math.ceil(math.degrees(math.dist(a, b) / cerca) / (paso / 4.0))))
                bordes += [tuple(a[i] + (b[i] - a[i]) * k / n for i in range(3)) for k in range(n)]
            for p in bordes:
                d = [p[i] - centro[i] for i in range(3)]
                fuera = d[0] * hueco.n[0] + d[1] * hueco.n[1]
                lado = d[0] * hueco.n[1] - d[1] * hueco.n[0]
                if fuera <= EPSILON:
                    continue
                rel = math.degrees(math.atan2(lado, fuera))
                elev = math.degrees(math.atan2(d[2], math.hypot(fuera, lado)))
                k = min(tramos - 1, int((rel + 90.0) // paso))
                maximo[k] = max(maximo[k], elev)
    return [(-90.0 + (k + 0.5) * paso, maximo[k]) for k in range(tramos)]
