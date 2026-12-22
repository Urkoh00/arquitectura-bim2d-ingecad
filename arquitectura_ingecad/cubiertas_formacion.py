# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: formación de pendientes de la cubierta plana: paños de poca pendiente hacia sus cazoletas.
"""Formación de pendientes de una cubierta «plana».

La cubierta mal llamada plana no es horizontal: sobre el forjado, una capa de formación de
pendientes lleva el agua a las cazoletas con planos de poca pendiente (del 1 al 5 % en el
DB HS 1, tabla 2.9). Aquí se describe con ``modelo["formation"]``::

    {"slope": 0.015, "drains": [{"id": "...", "xy": [x, y]}, ...]}

con las cazoletas en coordenadas locales de la cubierta, a la cota de arranque.

Cada cazoleta recoge la parte de la cubierta más cerca de ella que de las demás (su celda de
Voronoi recortada por el contorno). Dentro de su celda la superficie sube con la distancia a
la cazoleta: cada vértice de la celda queda a ``slope × distancia`` sobre ella y la celda se
divide en triángulos con vértice en la cazoleta. Cada triángulo es un paño plano; los que
llegan a la cazoleta se encuentran en limahoyas y las celdas vecinas, en limatesas a la misma
cota por los dos lados, porque sus puntos equidistan de las dos cazoletas. Para que ningún paño
quede más empinado de lo debido, cada lado de la celda se parte por el pie de la
perpendicular desde la cazoleta: así la pendiente de cada paño queda entre ``slope`` y
``slope·√2``, y todo paño desagua en su cazoleta, sin charcos.

Una celda debe verse entera desde su cazoleta (si el contorno es muy quebrado, añada otra).
Los patios aún no se admiten con formación de pendientes."""
import math
import uuid

from .geom import dominio_cubierta as D
from .geom.soldadura import TOLERANCIA

#: Pendiente por omisión: 1,5 %, dentro del 1 al 5 % de la tabla 2.9 del DB HS 1.
PENDIENTE = 0.015
#: Intervalo habitual de la tabla 2.9 del DB HS 1 para cubiertas planas.
PENDIENTE_MINIMA = 0.01
PENDIENTE_MAXIMA = 0.05
#: Límite de datos: por encima ya no es una cubierta plana.
PENDIENTE_LIMITE = 0.15
ESPACIO = uuid.UUID("6d1f0c7e-6a2b-4f43-9b1e-2c51b4c0a7d3")


def tiene(modelo):
    return bool(modelo.get("formation"))


def validar(modelo):
    formacion = modelo["formation"]
    if modelo["mode"] != "flat":
        raise ValueError("La formación de pendientes es propia de la cubierta plana")
    pendiente = formacion["slope"]
    if type(pendiente) not in (int, float) or not math.isfinite(pendiente):
        raise ValueError("Pendiente de formación no numérica")
    if not 0 < pendiente <= PENDIENTE_LIMITE:
        raise ValueError("La pendiente de formación debe estar entre 0 y el 15 %")
    cazoletas = formacion["drains"]
    if not cazoletas:
        raise ValueError("La formación de pendientes necesita al menos una cazoleta")
    ids = [c["id"] for c in cazoletas]
    if any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Cazoletas sin identidad única")
    for c in cazoletas:
        if len(c["xy"]) != 2 or any(type(v) not in (int, float) or not math.isfinite(v) for v in c["xy"]):
            raise ValueError("Cazoleta con posición no válida")
    for i, a in enumerate(cazoletas):
        for b in cazoletas[:i]:
            if math.dist(a["xy"], b["xy"]) <= 10 * TOLERANCIA:
                raise ValueError("Dos cazoletas en el mismo punto")
    if modelo["holes"]:
        raise ValueError("La formación de pendientes aún no admite patios en la cubierta")


def _semiplano(celda, propia, otra):
    """Recorta ``celda`` a los puntos más cerca de ``propia`` que de ``otra``."""
    medio = ((propia[0] + otra[0]) / 2, (propia[1] + otra[1]) / 2)
    direccion = (-(otra[1] - propia[1]), otra[0] - propia[0])
    final = (medio[0] + direccion[0], medio[1] + direccion[1])
    izquierda = D.cruz(medio, final, propia) > 0
    return D.recortar(celda, medio, final, izquierda=izquierda)


def celdas(modelo, exterior):
    """[(cazoleta, celda antihoraria)] en coordenadas locales."""
    contorno = list(exterior if D.area(exterior) > 0 else reversed(exterior))
    resultado = []
    cazoletas = modelo["formation"]["drains"]
    for cazoleta in cazoletas:
        q = tuple(cazoleta["xy"])
        if not D.contiene(q, contorno):
            raise ValueError("Hay una cazoleta fuera de la cubierta")
        celda = contorno
        for otra in cazoletas:
            if otra is not cazoleta and celda:
                celda = _semiplano(celda, q, tuple(otra["xy"]))
        if not celda:
            raise ValueError("Una cazoleta no recoge ninguna parte de la cubierta")
        resultado.append((cazoleta, D.limpiar(celda)))
    total = math.fsum(D.area(c) for _q, c in resultado)
    perimetro = math.fsum(math.dist(a, b) for a, b in D.segmentos(contorno))
    if abs(total - D.area(contorno)) > TOLERANCIA * max(perimetro, 1.0):
        raise ValueError("Las áreas de las cazoletas no cubren la cubierta")
    return resultado


def _abanico(q, celda):
    """Triángulos (q, a, b) que cubren la celda desde la cazoleta, con el pie de la
    perpendicular de cada lado como vértice. Falla si la celda no se ve desde q."""
    triangulos = []
    for a, b in D.segmentos(celda):
        if D.en_tramo(q, a, b):
            continue          # la cazoleta está en este lado: no hay triángulo
        largo = math.dist(a, b)
        t = ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / (largo * largo)
        puntos = [a, b]
        if TOLERANCIA < t * largo < largo - TOLERANCIA:
            puntos = [a, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), b]
        for p, r in zip(puntos, puntos[1:]):
            area = D.cruz(q, p, r) / 2
            if area < -TOLERANCIA ** 2:
                raise ValueError("Parte del área de una cazoleta no se ve desde ella: "
                                 "añada otra cazoleta o muévala")
            if area > TOLERANCIA ** 2:
                triangulos.append([q, p, r])
    return triangulos


def plano(q, a, b, pendiente, cota):
    """Plano por la cazoleta (a su cota) y por a y b, a ``pendiente × distancia``."""
    ax, ay = a[0] - q[0], a[1] - q[1]
    bx, by = b[0] - q[0], b[1] - q[1]
    za, zb = pendiente * math.hypot(ax, ay), pendiente * math.hypot(bx, by)
    det = ax * by - ay * bx
    return {"point": [q[0], q[1], cota], "gradient": [(za * by - zb * ay) / det, (ax * zb - bx * za) / det]}


def facetas(modelo, exterior, cota):
    """Paños de la formación: un triángulo plano por tramo del abanico de cada cazoleta.

    La identidad de cada paño depende de la cubierta, de su cazoleta y de su orden en el
    abanico, de modo que se conserva al volver a resolver con la misma geometría."""
    pendiente = modelo["formation"]["slope"]
    resultado = []
    for cazoleta, celda in celdas(modelo, exterior):
        q = tuple(cazoleta["xy"])
        for k, (_q, a, b) in enumerate(_abanico(q, celda)):
            resultado.append({
                "id": uuid.uuid5(ESPACIO, f"{modelo['id']}/{cazoleta['id']}/{k}").hex,
                "source_edge_ids": [],
                "drain_id": cazoleta["id"],
                "outer": [list(q), list(a), list(b)],
                "holes": [],
                "plane": plano(q, a, b, pendiente, cota),
            })
    return resultado


def cota_cazoletas(modelo):
    return modelo["edges"][0]["start_offset"]


def espesor_maximo(modelo):
    """Lo que sube la formación sobre las cazoletas en su punto más alto."""
    from . import cubiertas as C

    base = cota_cazoletas(modelo)
    return max(C.cota(f["plane"], p) - base for f in modelo["solution"]["facets"] for p in f["outer"])


def avisos(modelo):
    """Lo que conviene revisar de la formación: la pendiente fuera del 1 al 5 %."""
    if not tiene(modelo):
        return []
    pendiente = modelo["formation"]["slope"]
    if PENDIENTE_MINIMA - 1e-12 <= pendiente <= PENDIENTE_MAXIMA + 1e-12:
        return []
    return [f"formación de pendientes al {pendiente * 100:.2f} %, fuera del 1 al 5 % habitual "
            "en cubiertas planas (DB HS 1, tabla 2.9)".replace(".", ",", 1)]


def tributarias(modelo):
    """Una fila por cazoleta: su celda y los paños que desaguan en ella."""
    from . import cubiertas as C

    exterior, _patios = C.dominio_resuelto(modelo)
    por_cazoleta = {}
    for faceta in modelo["solution"]["facets"]:
        por_cazoleta.setdefault(faceta["drain_id"], []).append(faceta["id"])
    filas = []
    for cazoleta, celda in celdas(modelo, exterior):
        q = list(cazoleta["xy"])
        filas.append({
            "a": q, "b": q, "rol": "sumidero",
            "reference": {"role": "sumidero", "drain": cazoleta["id"]},
            "facet_ids": sorted(por_cazoleta.get(cazoleta["id"], [])),
            "source_edge_ids": [],
            "catchments": [{"polygon": celda, "u": 0.0, "facet_id": None}],
            "area": abs(D.area(celda)),
        })
    return filas
