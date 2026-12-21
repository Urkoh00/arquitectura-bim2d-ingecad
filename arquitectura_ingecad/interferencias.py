# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: interferencias entre elementos del modelo (pilares, huecos, mobiliario, escaleras, muros y forjados).
"""Detección de interferencias (choques) para ARQVALIDAR.

Sin dependencias de Qt. Trabaja sobre el contrato que se exporta
(``exchange.build``), es decir, sobre la geometría ya resuelta: los muros están
recortados por los pilares y sus encuentros, y cada hueco lleva su vacío. Dos
elementos chocan cuando sus huellas en planta se solapan más de ``AREA_MINIMA`` y
sus cotas, más de ``TOLERANCIA``. Tocarse (un mueble contra un muro, un muro
sobre un forjado) no es un choque.

Solo se comparan los pares en los que un choque es un error de proyecto:

* un pilar con otro pilar, con una puerta o ventana o el vacío de un hueco, con un
  mueble o con una escalera;
* un mueble con un muro, con otro mueble, con una escalera o con un hueco;
* una escalera con un muro o con un hueco;
* un forjado con una puerta, ventana o hueco (el forjado lo atraviesa) y con una escalera
  que lo cruza sin hueco de forjado.

No se comparan muros entre sí (sus encuentros los resuelve el motor), ni pilares
con forjados o muros, ni recintos, cubiertas, estructura de cubierta o armarios.
"""
import math
import re

from .fases import coexisten
from .geom import polygon
from .geom.soldadura import TOLERANCIA

#: Solape mínimo en planta para considerar un choque: 1 mm².
AREA_MINIMA = 1e-6

NOMBRES = {"pilar": "Pilar", "hueco": "Hueco", "mueble": "Mueble", "escalera": "Escalera", "rampa": "Rampa",
           "ascensor": "Ascensor", "muro": "Muro", "forjado": "Forjado"}
PARES = {
    frozenset(("pilar",)), frozenset(("pilar", "hueco")), frozenset(("pilar", "mueble")),
    frozenset(("pilar", "escalera")),
    frozenset(("mueble", "muro")), frozenset(("mueble",)), frozenset(("mueble", "escalera")),
    frozenset(("mueble", "hueco")),
    frozenset(("escalera", "muro")), frozenset(("escalera", "hueco")),
    frozenset(("forjado", "hueco")), frozenset(("forjado", "escalera")),
    frozenset(("pilar", "ascensor")), frozenset(("mueble", "ascensor")), frozenset(("escalera", "ascensor")),
    frozenset(("ascensor", "muro")), frozenset(("ascensor",)), frozenset(("forjado", "ascensor")),
    frozenset(("pilar", "rampa")), frozenset(("mueble", "rampa")), frozenset(("rampa", "muro")),
    frozenset(("rampa", "hueco")), frozenset(("rampa", "escalera")), frozenset(("rampa", "ascensor")),
    frozenset(("forjado", "rampa")), frozenset(("rampa",)),
}
MOTIVOS = {
    frozenset(("forjado", "escalera")): "la escalera atraviesa el forjado: falta el hueco de forjado",
    frozenset(("forjado", "ascensor")): "el ascensor atraviesa el forjado: falta el hueco de forjado",
    frozenset(("forjado", "hueco")): "el forjado atraviesa el hueco",
    frozenset(("forjado", "rampa")): "la rampa atraviesa el forjado: falta el hueco de forjado",
}


def _cotas(caras):
    zetas = [p[2] for cara in caras for p in cara["outer"]]
    return min(zetas), max(zetas)


def _cotas_elemento(categoria, elemento):
    """El ascensor ocupa todo su hueco, no solo la cabina que se dibuja en 3D."""
    if categoria != "ascensor":
        return _cotas(elemento["faces"])
    datos = elemento["params"]
    return datos["base"], datos["base"] + datos["rise"] + datos["cabin_height"]


def _piezas(contornos):
    """Piezas convexas de [[exterior, [islas]], ...]."""
    piezas = []
    for exterior, islas in contornos:
        propias = polygon.convex_parts([tuple(p[:2]) for p in exterior])
        for isla in islas:
            propias = polygon.subtract(propias, [tuple(p[:2]) for p in isla])
        piezas.extend(propias)
    return piezas


def _planta_vacio(caras):
    """Huella del vacío de un hueco: sus caras horizontales inferiores."""
    z0, _z1 = _cotas(caras)
    inferiores = [cara["outer"] for cara in caras
                  if all(abs(p[2] - z0) <= TOLERANCIA for p in cara["outer"])]
    return [[[tuple(p[:2]) for p in contorno], []] for contorno in inferiores]


def _envolvente(caras):
    """Envolvente convexa en planta (cadena monótona) de los vértices de las caras.
    La usan puertas y ventanas, que no llevan huella: su cuerpo es un prisma recto."""
    puntos = sorted({(p[0], p[1]) for cara in caras for p in cara["outer"]})
    if len(puntos) < 3:
        return []

    def giro(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    inferior, superior = [], []
    for cadena, recorrido in ((inferior, puntos), (superior, puntos[::-1])):
        for punto in recorrido:
            while len(cadena) >= 2 and giro(cadena[-2], cadena[-1], punto) <= 0:
                cadena.pop()
            cadena.append(punto)
    envolvente = inferior[:-1] + superior[:-1]
    return [[envolvente, []]] if len(envolvente) >= 3 else []


def _categoria(elemento):
    clase = elemento["ifc_class"]
    parametros = elemento.get("params") or {}
    if clase == "IfcColumn":
        return "pilar"
    if parametros.get("dormer_of"):
        return None                           # la buhardilla nace de su cubierta
    if parametros.get("railing_of"):
        return None                           # el pasamanos va con su escalera
    if clase in ("IfcWall", "IfcRailing"):
        return "muro"
    if clase == "IfcStair":
        return "escalera"
    if clase == "IfcTransportElement":
        return "ascensor"
    if clase == "IfcRamp":
        return "rampa"
    if clase == "IfcSlab":
        return "forjado"
    if clase in ("IfcDoor", "IfcWindow"):
        return "hueco"
    if parametros.get("furniture_type"):
        return "mueble"
    return None


def piezas_del_modelo(contrato):
    """[(categoría, id, nombre, piezas en planta, (z0, z1), estado)] de los
    elementos comparables; ``estado`` es su fase de reforma en el contrato
    (``status``: EXISTING, DEMOLISH, NEW) o None."""
    salida = []
    for elemento in contrato["elements"]:
        categoria = _categoria(elemento)
        if categoria is not None and elemento.get("faces"):
            huella = elemento.get("footprint") or _envolvente(elemento["faces"])
            salida.append((categoria, elemento["id"], elemento.get("name") or NOMBRES[categoria],
                           _piezas(huella), _cotas_elemento(categoria, elemento), elemento.get("status")))
        for vacio in elemento.get("openings", ()):
            # Puertas y ventanas se comparan por su propio cuerpo: el vacío que
            # recortan sobresale 1 cm de cada cara del muro y haría chocar un mueble
            # arrimado. El hueco sin carpintería solo tiene su vacío.
            if elemento["ifc_class"] == "IfcWall" and vacio.get("kind") == "gap" and vacio.get("faces"):
                salida.append(("hueco", vacio.get("id") or vacio["guid"], vacio.get("name") or "Hueco",
                               _piezas(_planta_vacio(vacio["faces"])), _cotas(vacio["faces"]),
                               vacio.get("status", elemento.get("status"))))
    return salida


def detectar(contrato):
    """[{"texto", "ids", "area", "categorias"}] de los choques, ordenados por texto."""
    piezas = [(c, i, n, p, z, e, polygon.bbox(p))
              for c, i, n, p, z, e in piezas_del_modelo(contrato) if p]
    choques = []
    for indice, (ca, ia, na, pa, za, ea, ba) in enumerate(piezas):
        for cb, ib, nb, pb, zb, eb, bb in piezas[indice + 1:]:
            par = frozenset((ca, cb))
            if par not in PARES or ia == ib or polygon.boxes_apart(ba, bb):
                continue
            if not coexisten(ea, eb):
                # Lo que se demuele y lo nuevo no están a la vez (fases.py).
                continue
            if min(za[1], zb[1]) - max(za[0], zb[0]) <= TOLERANCIA:
                continue
            solape = polygon.overlap_area(pa, pb)
            if solape <= AREA_MINIMA:
                continue
            # El orden de la frase sigue el de NOMBRES: «Pilar … con Hueco …».
            (c1, n1, i1), (c2, n2, i2) = sorted(((ca, na, ia), (cb, nb, ib)),
                                                key=lambda t: list(NOMBRES).index(t[0]))
            motivo = MOTIVOS.get(par, "se solapan")
            lado = math.sqrt(solape)
            texto = (f"Interferencia: {NOMBRES[c1].lower()} «{n1}» ({i1[:6]}) y {NOMBRES[c2].lower()} "
                     f"«{n2}» ({i2[:6]}): {motivo} ({solape:.4f} m² en planta, ~{lado:.2f} m)")
            choques.append({"texto": _decimal(texto), "ids": [i1, i2], "area": solape,
                            "categorias": [c1, c2]})
    return sorted(choques, key=lambda choque: choque["texto"])


def _decimal(texto):
    """Coma decimal solo en los números (no en los puntos de los nombres)."""
    return re.sub(r"(\d)\.(\d)", r"\1,\2", texto)
