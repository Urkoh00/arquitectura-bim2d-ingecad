# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: trazado de las rampas en L, en U y curvas: piezas, sólido soldado, bordes para pasamanos y planta.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Trazado de una rampa en el marco local de ``rampas`` (arranque en el origen,
subida hacia +x, giro a la izquierda; a la derecha con ``mirrored``).

Una rampa está hecha de **tramos** rectos en pendiente y de **mesetas**
horizontales. En L, el primer brazo llega a una meseta cuadrada de lado
``max(anchura, meseta)`` y el segundo sale hacia +y por su lado de arriba, enrasado
con el borde exterior. En U, la meseta ocupa los dos brazos y el ojo, con fondo
``meseta``, y el segundo brazo vuelve hacia -x. Una rampa curva sigue un arco de
radio ``radius`` en su eje, con sus tramos y mesetas a lo largo del arco.

Cada pieza es un sólido cerrado. Las caras por las que se tocan dos piezas son
iguales y opuestas, y se quitan al soldarlas: queda un único cuerpo cerrado.
Los **bordes** izquierdo y derecho de la pisada (con su cota) son el camino de
los pasamanos. Sin Qt.
"""
from __future__ import annotations

import math

from .geom.polygon import area
from .geom.soldadura import TOLERANCIA, Soldador

#: Ángulo máximo entre dos secciones de una rampa curva (rad): 5°.
PASO_CURVA = math.pi / 36


# --- tramos y mesetas de cada brazo -----------------------------------------------

def brazos(datos, tramos_por_brazo, n_brazos):
    """[[("tramo", largo, sube) | ("meseta", largo, 0)], ...] de cada brazo."""
    from .rampas import longitud_inclinada

    total = tramos_por_brazo * n_brazos
    largo = longitud_inclinada(datos) / total
    sube = datos["rise"] / total
    salida = []
    for _b in range(n_brazos):
        brazo = []
        for k in range(tramos_por_brazo):
            if k:
                brazo.append(("meseta", datos["landing"], 0.0))
            brazo.append(("tramo", largo, sube))
        salida.append(brazo)
    return salida


def _brazo_recto(brazo, origen, direccion, w, z, piezas, bordes):
    """Coloca un brazo recto; añade sus piezas y los puntos de sus dos bordes.
    Devuelve (punto final del eje, cota final)."""
    (ox, oy), (dx, dy) = origen, direccion
    nx, ny = -dy, dx
    s = 0.0
    for tipo, largo, sube in brazo:
        a = (ox + dx * s, oy + dy * s)
        b = (ox + dx * (s + largo), oy + dy * (s + largo))
        if tipo == "tramo":
            piezas.append({"tipo": "tramo", "o": a, "d": (dx, dy), "largo": largo, "z0": z, "z1": z + sube})
        else:
            piezas.append({"tipo": "meseta", "z": z, "poligono": _rect_orientado(a, b, (nx, ny), w)})
        for lado, signo in (("izquierdo", 1.0), ("derecho", -1.0)):
            for p, cota in ((a, z), (b, z + sube)):
                bordes[lado].append((p[0] + nx * w / 2 * signo, p[1] + ny * w / 2 * signo, cota))
        s += largo
        z += sube
    return (ox + dx * s, oy + dy * s), z


def _rect_orientado(a, b, n, w):
    """Rectángulo antihorario de a a b con anchura w centrada (n: normal izquierda)."""
    h = w / 2
    puntos = [(a[0] - n[0] * h, a[1] - n[1] * h), (b[0] - n[0] * h, b[1] - n[1] * h),
              (b[0] + n[0] * h, b[1] + n[1] * h), (a[0] + n[0] * h, a[1] + n[1] * h)]
    return puntos if area(puntos) > 0 else puntos[::-1]


def _mismo(p, q):
    return math.dist(p, q) <= TOLERANCIA


def _sin_repetidos(puntos, cerrado=True):
    """Sin vértices seguidos iguales (en 2D o en 3D, según los puntos)."""
    salida = []
    for p in puntos:
        if not salida or not _mismo(p, salida[-1]):
            salida.append(p)
    if cerrado and len(salida) > 1 and _mismo(salida[0], salida[-1]):
        salida.pop()
    return salida


def disposicion(datos):
    """{"piezas": [...], "bordes": {"izquierdo": [(x, y, z)], "derecho": [...]},
    "eje": [(x, y)], "flechas": [(desde, hasta)], "zonas": [polígonos de arranque y llegada],
    "giro": (polígono de la meseta de giro o None), "lado_giro": m}.

    Solo para L, U y curva; la recta sigue en ``rampas``."""
    from .rampas import tramo_maximo_norma

    tipo = datos["ramp_type"]
    w = datos["width"]
    maximo = datos["max_run"] or tramo_maximo_norma(datos)
    if tipo == "curva":
        return _curva(datos)
    from .rampas import longitud_inclinada

    k = 1 if not maximo else max(1, math.ceil(longitud_inclinada(datos) / 2 / maximo - TOLERANCIA))
    uno, dos = brazos(datos, k, 2)
    piezas, bordes = [], {"izquierdo": [], "derecho": []}
    fin1, z = _brazo_recto(uno, (0.0, 0.0), (1.0, 0.0), w, 0.0, piezas, bordes)
    xe = fin1[0]
    izquierdo1, derecho1 = bordes["izquierdo"], bordes["derecho"]
    bordes2 = {"izquierdo": [], "derecho": []}
    if tipo == "l":
        lado = max(w, datos["landing"])
        yt = -w / 2 + lado
        giro = _sin_repetidos([(xe, -w / 2), (xe + lado, -w / 2), (xe + lado, yt), (xe + lado - w, yt),
                               (xe, yt), (xe, w / 2)])
        origen2, direccion2 = (xe + lado - w / 2, yt), (0.0, 1.0)
        fin2, _z = _brazo_recto(dos, origen2, direccion2, w, z, piezas, bordes2)
        esquina_izq = [(xe, w / 2, z), (xe, yt, z), (xe + lado - w, yt, z)]
        esquina_der = [(xe, -w / 2, z), (xe + lado, -w / 2, z), (xe + lado, yt, z)]
        eje = [(0.0, 0.0), (xe + lado - w / 2, 0.0), fin2]
        largo_giro = 2 * (lado - w / 2)
    else:
        ojo = datos["gap"]
        fondo = datos["landing"]
        y2 = w + ojo
        giro = _sin_repetidos([(xe, -w / 2), (xe + fondo, -w / 2), (xe + fondo, y2 + w / 2), (xe, y2 + w / 2),
                               (xe, w / 2 + ojo), (xe, w / 2)])
        origen2, direccion2 = (xe, y2), (-1.0, 0.0)
        fin2, _z = _brazo_recto(dos, origen2, direccion2, w, z, piezas, bordes2)
        esquina_izq = [(xe, w / 2, z), (xe, w / 2 + ojo, z)]
        esquina_der = [(xe, -w / 2, z), (xe + fondo, -w / 2, z), (xe + fondo, y2 + w / 2, z), (xe, y2 + w / 2, z)]
        eje = [(0.0, 0.0), (xe + fondo / 2, 0.0), (xe + fondo / 2, y2), fin2]
        largo_giro = fondo + y2
        lado = fondo
    piezas.append({"tipo": "meseta", "z": z, "poligono": giro})
    salida_bordes = {
        "izquierdo": _sin_repetidos(izquierdo1 + esquina_izq + bordes2["izquierdo"], cerrado=False),
        "derecho": _sin_repetidos(derecho1 + esquina_der + bordes2["derecho"], cerrado=False),
    }
    zonas = []
    if datos["start_landing"] > TOLERANCIA:
        zonas.append(_rect_orientado((-datos["start_landing"], 0.0), (0.0, 0.0), (0.0, 1.0), w))
    if datos["end_landing"] > TOLERANCIA:
        d = direccion2
        zonas.append(_rect_orientado(fin2, (fin2[0] + d[0] * datos["end_landing"],
                                            fin2[1] + d[1] * datos["end_landing"]), (-d[1], d[0]), w))
    flechas = [(p["o"], (p["o"][0] + p["d"][0] * p["largo"], p["o"][1] + p["d"][1] * p["largo"]))
               for p in piezas if p["tipo"] == "tramo"]
    return {"piezas": piezas, "bordes": salida_bordes, "eje": eje, "flechas": flechas, "zonas": zonas,
            "giro": giro, "lado_giro": lado, "largo_giro": largo_giro, "tramos_por_brazo": k}


# --- curva -----------------------------------------------------------------------

def _en_arco(R, s, y):
    """Punto del marco local a la abscisa ``s`` del eje y a ``y`` a su izquierda."""
    phi = s / R
    r = R - y
    return (r * math.sin(phi), R - r * math.cos(phi))


def _secciones(datos):
    """[(s, cota de pisada)] del eje de una curva: juntas de piezas, cortes de la losa con el
    suelo y una sección cada ``PASO_CURVA`` como mucho."""
    from . import rampas as RA

    plano = RA.cuerpo(datos)                      # la misma disposición que la recta, a lo largo del arco
    juntas = [(plano[0]["x0"], plano[0]["z0"])] + [(p["x1"], p["z1"]) for p in plano]
    t = datos["waist"]
    marcas = list(juntas)
    for (sa, za), (sb, zb) in zip(juntas, juntas[1:]):
        if (za - t < 0) != (zb - t < 0) and zb != za:
            sc = sa + (sb - sa) * (t - za) / (zb - za)
            if sa + TOLERANCIA < sc < sb - TOLERANCIA:
                marcas.append((sc, t))
    marcas.sort()
    paso = PASO_CURVA * datos["radius"]
    salida = [marcas[0]]
    for (sa, za), (sb, zb) in zip(marcas, marcas[1:]):
        n = max(1, math.ceil((sb - sa) / paso - 1e-9))
        for k in range(1, n + 1):
            salida.append((sa + (sb - sa) * k / n, za + (zb - za) * k / n))
    return salida


def _curva(datos):
    from . import rampas as RA

    R, w = datos["radius"], datos["width"]
    secciones = _secciones(datos)
    plano = RA.cuerpo(datos)
    bordes = {lado: [(*_en_arco(R, s, y), z) for s, z in secciones]
              for lado, y in (("izquierdo", w / 2), ("derecho", -w / 2))}
    eje = [_en_arco(R, s, 0.0) for s, _z in secciones]
    flechas = []
    for p in plano:
        if p["tipo"] == "tramo":
            puntos = [_en_arco(R, s, 0.0) for s, _z in secciones if p["x0"] - 1e-9 <= s <= p["x1"] + 1e-9]
            flechas.append((puntos[-2], puntos[-1]))
    zonas = []
    if datos["start_landing"] > TOLERANCIA:
        zonas.append(_rect_orientado((-datos["start_landing"], 0.0), (0.0, 0.0), (0.0, 1.0), w))
    if datos["end_landing"] > TOLERANCIA:
        s = secciones[-1][0]
        fin = _en_arco(R, s, 0.0)
        d = (math.cos(s / R), math.sin(s / R))
        zonas.append(_rect_orientado(fin, (fin[0] + d[0] * datos["end_landing"],
                                           fin[1] + d[1] * datos["end_landing"]), (-d[1], d[0]), w))
    return {"piezas": [{"tipo": "arco", "secciones": secciones}], "bordes": bordes, "eje": eje,
            "flechas": flechas, "zonas": zonas, "giro": None, "lado_giro": 0.0, "largo_giro": 0.0,
            "tramos_por_brazo": RA.tramos(datos)}


# --- sólido ----------------------------------------------------------------------

def _caras_tramo(p, w, t):
    """Losa de un tramo recto: su sección (s, z) extruida a lo ancho, como en ``rampas.caras``."""
    largo, z0, z1 = p["largo"], p["z0"], p["z1"]
    # Antihoraria en (s, z): el fondo de arranque a llegada y la pisada de vuelta.
    fondo = [(0.0, max(0.0, z0 - t))]
    ya, yb = z0 - t, z1 - t
    if (ya < 0) != (yb < 0):
        sc = largo * (0.0 - ya) / (yb - ya)
        if TOLERANCIA < sc < largo - TOLERANCIA:
            fondo.append((sc, 0.0))
    fondo.append((largo, max(0.0, z1 - t)))
    contorno = _sin_repetidos(fondo + [(largo, z1), (0.0, z0)])
    if area(contorno) < 0:
        contorno.reverse()
    (ox, oy), (dx, dy) = p["o"], p["d"]
    nx, ny = -dy, dx

    def v(s, y, z):
        return (ox + dx * s + nx * y, oy + dy * s + ny * y, z)

    izquierda = [v(s, -w / 2, z) for s, z in contorno]
    derecha = [v(s, w / 2, z) for s, z in contorno]
    caras = [izquierda, derecha[::-1]]
    n = len(contorno)
    for i in range(n):
        j = (i + 1) % n
        caras.append([izquierda[j], izquierda[i], derecha[i], derecha[j]])
    return caras


def _caras_meseta(p, t):
    z = p["z"]
    zb = max(0.0, z - t)
    poligono = p["poligono"] if area(p["poligono"]) > 0 else p["poligono"][::-1]
    arriba = [(x, y, z) for x, y in poligono]
    abajo = [(x, y, zb) for x, y in poligono]
    caras = [arriba, abajo[::-1]]
    n = len(poligono)
    for i in range(n):
        j = (i + 1) % n
        caras.append([abajo[i], abajo[j], arriba[j], arriba[i]])
    return caras


def _caras_arco(datos, secciones):
    R, w, t = datos["radius"], datos["width"], datos["waist"]
    filas = []
    for s, z in secciones:
        zb = max(0.0, z - t)
        dentro, fuera = _en_arco(R, s, w / 2), _en_arco(R, s, -w / 2)
        filas.append(((*fuera, z), (*dentro, z), (*fuera, zb), (*dentro, zb)))
    caras = []
    for a, b in zip(filas, filas[1:]):
        fa, da, fba, dba = a
        fb, db, fbb, dbb = b
        caras += [[fa, fb, db], [fa, db, da]]                  # pisada
        caras += [[fba, dba, dbb], [fba, dbb, fbb]]            # fondo
        caras.append([fba, fbb, fb, fa])                       # cara exterior
        caras.append([dba, da, db, dbb])                       # cara interior
    fa, da, fba, dba = filas[0]
    caras.append([fba, fa, da, dba])                           # arranque
    fb, db, fbb, dbb = filas[-1]
    caras.append([fbb, dbb, db, fb])                           # llegada
    return caras


def _limpias(caras):
    """Caras sin vértices repetidos ni caras sin superficie."""
    salida = []
    for cara in caras:
        cara = _sin_repetidos(cara)
        if len(cara) >= 3:
            salida.append(cara)
    return salida


def soldar(caras):
    """Quita los pares de caras iguales y opuestas (por donde se tocan dos piezas)."""
    soldador = Soldador(TOLERANCIA)
    claves = []
    for cara in caras:
        indices = tuple(soldador.indice(tuple(p)) for p in cara)
        menor = indices.index(min(indices))
        claves.append(indices[menor:] + indices[:menor])
    vistas = {}
    for k, clave in enumerate(claves):
        vistas.setdefault(clave, []).append(k)
    quitar = set()
    for k, clave in enumerate(claves):
        if k in quitar:
            continue
        inversa = tuple(reversed(clave))
        menor = inversa.index(min(inversa))
        inversa = inversa[menor:] + inversa[:menor]
        pareja = next((j for j in vistas.get(inversa, []) if j != k and j not in quitar), None)
        if pareja is not None:
            quitar.update((k, pareja))
    return [cara for k, cara in enumerate(caras) if k not in quitar]


def caras_locales(datos, forma=None):
    """Caras del sólido en el marco local (x, y, z sobre la base)."""
    forma = forma or disposicion(datos)
    w, t = datos["width"], datos["waist"]
    caras = []
    for p in forma["piezas"]:
        if p["tipo"] == "tramo":
            caras += _caras_tramo(p, w, t)
        elif p["tipo"] == "meseta":
            caras += _caras_meseta(p, t)
        else:
            caras += _caras_arco(datos, p["secciones"])
    return soldar(_limpias(caras))


# --- bordes desplazados (pasamanos) ---------------------------------------------------

def desplazar(borde, distancia):
    """Polilínea (x, y, z) desplazada ``distancia`` a su izquierda, con juntas en inglete."""
    if len(borde) < 2:
        return list(borde)
    direcciones = []
    for a, b in zip(borde, borde[1:]):
        d = math.dist(a[:2], b[:2])
        direcciones.append(((b[0] - a[0]) / d, (b[1] - a[1]) / d))
    salida = []
    for k, p in enumerate(borde):
        u, v = direcciones[max(0, k - 1)], direcciones[min(k, len(direcciones) - 1)]
        nx, ny = -(u[1] + v[1]), u[0] + v[0]
        largo = math.hypot(nx, ny)
        if largo < 1e-9:
            nx, ny = -u[1], u[0]
        else:
            nx, ny = nx / largo, ny / largo
        corte = min(3.0, 1.0 / max(1e-6, nx * -u[1] + ny * u[0]))
        salida.append((p[0] + nx * distancia * corte, p[1] + ny * distancia * corte, p[2]))
    return salida


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
punto_en_arco = _en_arco
rectangulo_orientado = _rect_orientado
