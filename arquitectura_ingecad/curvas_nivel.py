# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: curvas de nivel sin Qt: cotas automáticas y perspectiva del terreno
#   (axonométrica o cónica) dibujada en 2D, como los alzados.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Una curva es ``{"puntos": [(x, y), ...], "z": cota, "cerrada": bool}``.

IngeCAD dibuja en 2D: la perspectiva del terreno se calcula aquí y se entrega
como polilíneas planas que la orden coloca junto al plano, igual que
ALZADOARQ coloca un alzado. Es una vista de alambre (todas las curvas a la
vista, sin ocultación), con exageración vertical opcional.
"""
from __future__ import annotations

import math

from .geom.perspectiva import Camara

TIPOS = {"axonometrica": "Axonométrica (paralela)", "conica": "Cónica (con punto de vista)"}


def finito(valor, nombre):
    valor = float(valor)
    if not math.isfinite(valor):
        raise ValueError(f"{nombre}: se requiere un número finito")
    return valor


def cotas_automaticas(cantidad, base, paso):
    """Cota de cada curva en el orden dado: base, base + paso, …"""
    base, paso = finito(base, "Cota base"), finito(paso, "Equidistancia")
    if paso == 0:
        raise ValueError("La equidistancia no puede ser nula")
    return [base + i * paso for i in range(cantidad)]


def limites(curvas):
    xs = [p[0] for c in curvas for p in c["puntos"]]
    ys = [p[1] for c in curvas for p in c["puntos"]]
    zs = [c["z"] for c in curvas]
    if not xs:
        raise ValueError("No hay curvas que representar")
    return min(xs), min(ys), max(xs), max(ys), min(zs), max(zs)


def _anillo(curva):
    puntos = [tuple(map(float, p[:2])) for p in curva["puntos"]]
    return puntos + puntos[:1] if curva.get("cerrada") and len(puntos) > 2 else puntos


def _zocalo(curvas):
    """Rectángulo envolvente a la cota más baja y aristas verticales hasta la
    más alta: da la referencia del volumen del terreno."""
    x0, y0, x1, y1, z0, z1 = limites(curvas)
    base = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z0)]
    aristas = [[(x, y, z0), (x, y, z1)] for x, y, _z in base[:4]]
    return [base] + aristas


def perspectiva(curvas, *, tipo="axonometrica", azimut=225.0, inclinacion=30.0,
                exageracion=1.0, angulo=50.0, distancia=None, zocalo=True):
    """Polilíneas 2D de la vista, en las unidades del dibujo y con su esquina
    inferior izquierda en (0, 0). ``azimut``: desde dónde se mira (grados,
    0 = este, sentido antihorario); ``inclinacion``: altura de la mirada sobre
    el horizonte (grados). Devuelve ``{"lineas": [[(x, y)...]], "tipo": tipo}``."""
    if tipo not in TIPOS:
        raise ValueError(f"Tipo de perspectiva desconocido: {tipo}")
    azimut = finito(azimut, "Azimut")
    inclinacion = finito(inclinacion, "Inclinación")
    exageracion = finito(exageracion, "Exageración vertical")
    if not 5 <= inclinacion <= 85:
        raise ValueError("La inclinación debe estar entre 5 y 85 grados")
    if exageracion <= 0:
        raise ValueError("La exageración vertical debe ser positiva")
    x0, y0, x1, y1, z0, z1 = limites(curvas)
    centro = ((x0 + x1) / 2, (y0 + y1) / 2, z0)
    trazos = [[(*p, (c["z"] - z0) * exageracion + z0) for p in _anillo(c)] for c in curvas]
    if zocalo:
        trazos += [[(x, y, (z - z0) * exageracion + z0) for x, y, z in t] for t in _zocalo(curvas)]
    a, b = math.radians(azimut), math.radians(inclinacion)
    if tipo == "axonometrica":
        # Mirada desde (cos a, sin a) hacia el centro, elevada b sobre el horizonte.
        derecha = (-math.sin(a), math.cos(a))
        hacia = (-math.cos(a), -math.sin(a))

        def proyectar(p):
            dx, dy, dz = p[0] - centro[0], p[1] - centro[1], p[2] - centro[2]
            lateral = dx * derecha[0] + dy * derecha[1]
            fondo = dx * hacia[0] + dy * hacia[1]
            return (lateral, fondo * math.sin(b) + dz * math.cos(b))

        lineas = [[proyectar(p) for p in t] for t in trazos]
    else:
        extension = max(x1 - x0, y1 - y0, (z1 - z0) * exageracion, 1.0)
        lejos = finito(distancia, "Distancia") if distancia else 2.2 * extension
        if lejos <= 0:
            raise ValueError("La distancia del observador debe ser positiva")
        ojo = (centro[0] + lejos * math.cos(a) * math.cos(b),
               centro[1] + lejos * math.sin(a) * math.cos(b),
               centro[2] + lejos * math.sin(b))
        camara = Camara(ojo, centro, angulo=angulo, ancho=extension, alto=extension,
                        cercano=lejos / 100, alcance=lejos * 10)
        lineas = []
        for t in trazos:
            lineas.extend(_conica(camara, t))
    lineas = [l for l in lineas if len(l) >= 2]
    if not lineas:
        raise ValueError("La vista no contiene ninguna curva")
    mx = min(p[0] for l in lineas for p in l)
    my = min(p[1] for l in lineas for p in l)
    return {"tipo": tipo, "lineas": [[(x - mx, y - my) for x, y in l] for l in lineas]}


def _conica(camara, trazo):
    """Proyecta un trazo partiéndolo donde cruza el plano cercano."""
    salida, actual = [], []
    locales = [camara.local(p) for p in trazo]
    for i, local in enumerate(locales):
        delante = local[2] >= camara.cercano
        if i and (delante != (locales[i - 1][2] >= camara.cercano)):
            previo = locales[i - 1]
            t = (camara.cercano - previo[2]) / (local[2] - previo[2])
            corte = tuple(previo[k] + t * (local[k] - previo[k]) for k in range(3))
            actual.append(camara.imagen(corte)[:2])
            if not delante:
                salida.append(actual)
                actual = []
        if delante:
            actual.append(camara.imagen(local)[:2])
    salida.append(actual)
    return salida


def medidas(lineas):
    xs = [p[0] for l in lineas for p in l]
    ys = [p[1] for l in lineas for p in l]
    return max(xs) - min(xs), max(ys) - min(ys)
