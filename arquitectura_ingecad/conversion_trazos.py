# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: LINEASAMURO: huecos dibujados sobre un muro de trazo continuo, peldaños que no son muros y muros de trazo grueso.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Lecturas que no dependen de que el muro esté interrumpido.

Muchos planos insertan la puerta o la ventana sin cortar las caras del muro.
El hueco se deduce entonces de la propia carpintería: el giro de la puerta o
las líneas de la ventana dentro del espesor."""
from __future__ import annotations

import math

APOYO = 0.06                      # m: la bisagra puede separarse esto de la cara del muro
UNION = 0.08                      # m: las dos hojas de una puerta doble se tocan
GIRO = (0.35, 1.60)               # m: radios posibles de una hoja
VENTANA = (0.30, 8.0)             # m: anchos posibles de una ventana
HUELLA = (0.20, 0.36)             # m: separación entre peldaños
PELDANOS = 4                      # a partir de cuántas líneas iguales y equidistantes
IGUAL = 0.015                     # m: dos largos o dos huellas son iguales


def _local(a, u, p):
    x, y = p[0] - a[0], p[1] - a[1]
    return x * u[0] + y * u[1], -x * u[1] + y * u[0]


def _solapan(tramo, otros, margen=0.05):
    return any(min(tramo[1], o[1]) - max(tramo[0], o[0]) > margen for o in otros)


def _giros(muros, hojas):
    """{muro: [(inicio, fin, bisagra, lado)]}; cada giro va al muro cuyo eje tiene más cerca."""
    from .convert_tools import _pieces

    por_muro = {}
    for entidad, papel in hojas:
        if papel not in ("carpinteria", "puertas"):
            continue
        for centro, radio, a0, a1 in _pieces(entidad)[1]:
            if not (math.radians(40) <= a1 - a0 <= math.radians(130) and GIRO[0] <= radio <= GIRO[1]):
                continue
            mejor = None
            for k, (a, b, espesor) in enumerate(muros):
                largo = math.dist(a, b)
                u = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
                s, o = _local(a, u, centro)
                if abs(o) > espesor / 2 + APOYO or not -APOYO <= s <= largo + APOYO:
                    continue
                puntas = [_local((0.0, 0.0), u, (math.cos(x), math.sin(x))) for x in (a0, a1)]
                cerrada = max(puntas, key=lambda p: abs(p[0]))
                abierta = puntas[0] if cerrada is puntas[1] else puntas[1]
                if abs(cerrada[0]) < 0.985 or abs(abierta[1]) < 0.35:
                    continue
                fin = s + math.copysign(radio, cerrada[0])
                if min(s, fin) < -0.02 or max(s, fin) > largo + 0.02:
                    continue
                if mejor is None or abs(o) < mejor[0]:
                    mejor = (abs(o), k, (max(0.0, min(s, fin)), min(largo, max(s, fin)), -1 if fin > s else 1, 1 if abierta[1] > 0 else -1))
            if mejor:
                por_muro.setdefault(mejor[1], []).append(mejor[2])
    return por_muro


def _puertas(giros):
    """Una puerta por giro, o una de dos hojas cuando se encuentran abriendo al mismo lado."""
    salida, usados = [], set()
    giros = sorted(giros)
    for i, uno in enumerate(giros):
        if i in usados:
            continue
        for j in range(i + 1, len(giros)):
            otro = giros[j]
            if j not in usados and uno[3] == otro[3] and uno[2] == -1 and otro[2] == 1 and abs(otro[0] - uno[1]) <= UNION:
                usados.add(j)
                uno = (uno[0], otro[1], -1, uno[3])
                break
        if not _solapan(uno, salida):
            salida.append(uno)
    return salida


def huecos_sobre_muro(muros, huecos, hojas):
    """Huecos que faltan en muros dibujados sin interrumpir: [(muro, posición, ancho, tipo, bisagra, lado)]."""
    from .convert_tools import _pieces

    nuevos = []
    giros = _giros(muros, hojas)
    for k, (a, b, espesor) in enumerate(muros):
        largo = math.dist(a, b)
        u = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
        leidos = [(h[1] - h[2] / 2, h[1] + h[2] / 2) for h in huecos if h[0] == k]
        ocupado = list(leidos)
        for inicio, fin, bisagra, lado in _puertas(giros.get(k, ())):
            if not _solapan((inicio, fin), ocupado):
                ocupado.append((inicio, fin))
                nuevos.append((k, (inicio + fin) / 2, fin - inicio, "door", bisagra, lado))
        dentro, jambas = [], []
        for entidad, papel in hojas:
            if papel not in ("carpinteria", "ventanas"):
                continue
            for x0, y0, x1, y1 in _pieces(entidad)[0]:
                (s0, o0), (s1, o1) = _local(a, u, (x0, y0)), _local(a, u, (x1, y1))
                if max(abs(o0), abs(o1)) > espesor / 2 + 0.005 or min(s0, s1) < -0.02 or max(s0, s1) > largo + 0.02:
                    continue
                if abs(s1 - s0) >= VENTANA[0] and abs(o1 - o0) <= 0.01 and max(abs(o0), abs(o1)) < espesor / 2 - 0.004:
                    dentro.append((min(s0, s1), max(s0, s1)))
                elif abs(s1 - s0) <= 0.01:
                    jambas.append((s0 + s1) / 2)
        unidos = []
        for tramo in sorted(dentro):
            if unidos and tramo[0] <= unidos[-1][1] + 0.03:
                unidos[-1] = (unidos[-1][0], max(unidos[-1][1], tramo[1]))
            else:
                unidos.append(tramo)
        for inicio, fin in unidos:
            # El marco dibujado llega a la jamba aunque el vidrio se quede corto.
            inicio = min([inicio, *(j for j in jambas if inicio - 0.10 <= j < inicio)])
            fin = max([fin, *(j for j in jambas if fin < j <= fin + 0.10)])
            inicio, fin = max(0.0, inicio), min(largo, fin)
            if _solapan((inicio, fin), leidos, -0.10):
                continue                              # la hoja de una corredera escondida junto a su hueco
            if VENTANA[0] <= fin - inicio <= VENTANA[1] and not _solapan((inicio, fin), ocupado):
                ocupado.append((inicio, fin))
                nuevos.append((k, (inicio + fin) / 2, fin - inicio, "window", 0, 0))
    return nuevos


def peldanos(segmentos):
    """Índices de los segmentos que son peldaños: iguales, alineados y equidistantes."""
    datos, celdas = [], {}
    for i, (x0, y0, x1, y1) in enumerate(segmentos):
        largo = math.hypot(x1 - x0, y1 - y0)
        if not 0.60 <= largo <= 4.0:
            continue
        angulo = math.atan2(y1 - y0, x1 - x0) % math.pi
        u = (math.cos(angulo), math.sin(angulo))
        datos.append((i, u, largo, ((x0 + x1) / 2, (y0 + y1) / 2)))
        # Las celdas solo acotan la búsqueda; el parecido se decide por distancia.
        celdas.setdefault((math.floor(angulo / 0.05), math.floor(largo / 0.10)), []).append(len(datos) - 1)
    vueltas, marcados = math.floor(math.pi / 0.05), set()
    for i, u, largo, centro in datos:
        if i in marcados:
            continue
        angulo = math.atan2(u[1], u[0]) % math.pi
        fila = []
        for da in (-1, 0, 1):
            for dl in (-1, 0, 1):
                for j in celdas.get(((math.floor(angulo / 0.05) + da) % (vueltas + 1), math.floor(largo / 0.10) + dl), ()):
                    otro, v, largo2, centro2 = datos[j]
                    s, o = _local(centro, u, centro2)
                    if abs(u[0] * v[1] - u[1] * v[0]) < 0.01 and abs(largo2 - largo) <= IGUAL and abs(s) <= IGUAL:
                        fila.append((o, otro))
        fila.sort()
        tanda = fila[:1]
        for anterior, actual in zip(fila, fila[1:]):
            paso = actual[0] - anterior[0]
            if HUELLA[0] <= paso <= HUELLA[1] and (len(tanda) < 2 or abs(paso - (tanda[-1][0] - tanda[-2][0])) <= IGUAL):
                tanda.append(actual)
                continue
            if len(tanda) >= PELDANOS:
                marcados.update(n for _o, n in tanda)
            tanda = [anterior, actual] if HUELLA[0] <= paso <= HUELLA[1] else [actual]
        if len(tanda) >= PELDANOS:
            marcados.update(n for _o, n in tanda)
    return marcados


def caras_de_trazo_grueso(entidad, minimo, maximo):
    """Las dos caras de una polilínea recta cuyo grosor es un espesor de muro; [] si no lo es."""
    if entidad.dxftype() != "LWPOLYLINE":
        return []
    puntos = [tuple(map(float, p)) for p in entidad.get_points("xyseb")]
    if entidad.dxf.get("const_width", 0.0):
        ancho = float(entidad.dxf.const_width)
        puntos = [(x, y, ancho, ancho, b) for x, y, _s, _e, b in puntos]
    if entidad.closed and len(puntos) > 2:
        puntos.append(puntos[0])
    caras = []
    for (x0, y0, w0, w1, curva), (x1, y1, *_resto) in zip(puntos, puntos[1:]):
        largo = math.hypot(x1 - x0, y1 - y0)
        if largo < 1e-9:
            continue
        if abs(w0 - w1) > 1e-9 or not minimo - 1e-9 <= w0 <= maximo + 1e-9 or abs(curva) > 1e-9:
            return []
        nx, ny = -(y1 - y0) / largo * w0 / 2, (x1 - x0) / largo * w0 / 2
        caras += [((x0 + nx, y0 + ny), (x1 + nx, y1 + ny)), ((x0 - nx, y0 - ny), (x1 - nx, y1 - ny))]
    return caras
