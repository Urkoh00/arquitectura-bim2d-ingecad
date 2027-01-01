# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cotas de alturas de los alzados y las secciones: qué se acota, dónde va y cómo se dibuja.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Cotas verticales de una vista derivada.

Hasta tres filas a la izquierda del dibujo, de dentro afuera:

- ``huecos``: antepechos y dinteles de las puertas y ventanas que se ven o se
  cortan, entre el suelo y lo más alto;
- ``niveles``: en un alzado, las plantas; en una sección, las caras de los
  forjados y los techos cortados, que dan alturas libres y cantos;
- ``total``: del suelo a lo más alto.

Son parte del dibujo de la vista: salen de los mismos sólidos, se rehacen con
«Actualizar» y cuentan para saber si la vista está al día.
"""
from __future__ import annotations

import math

from .presentacion import longitud

CLAVE = "cotas_alturas"
FILAS = ("huecos", "niveles", "total")
NOMBRES = {"huecos": "Huecos", "niveles": "Plantas o forjados", "total": "Total"}
CAPA = "ARQ-VISTA-COTAS"
TINTA = (2, 13)
PRIMERA = 5.0            # alturas de texto, de lo dibujado a la primera fila
ENTRE = 5.0              # alturas de texto, entre filas
CASI = 0.8               # parte del hueco que debe verse para acotarlo
MISMA = 1e-4             # m: dos cotas a la misma altura


def leer(valor):
    """Normaliza la elección: una lista en el orden de ``FILAS``."""
    if isinstance(valor, str):
        texto = valor.strip().casefold()
        if texto in ("", "ninguna", "no", "sin cotas"):
            return []
        valor = list(FILAS) if texto in ("todas", "si", "sí") else texto.replace(",", "+").split("+")
    elegidas = [str(v).strip().casefold() for v in valor or ()]
    ajenas = set(elegidas) - set(FILAS)
    if ajenas:
        raise ValueError("Cotas de alturas desconocidas: " + ", ".join(sorted(ajenas)))
    return [f for f in FILAS if f in elegidas]


OPCIONES = (("Sin cotas de alturas", ""), ("Huecos, plantas o forjados y total", "huecos+niveles+total"),
            ("Plantas o forjados y total", "niveles+total"), ("Huecos y total", "huecos+total"),
            ("Solo huecos", "huecos"), ("Solo plantas o forjados", "niveles"), ("Solo total", "total"))


def _unir(alturas, minimo):
    """Alturas en orden, sin repetidas ni más juntas que ``minimo``; los extremos se conservan."""
    salida = []
    for z in sorted(alturas):
        if not salida or z - salida[-1] > max(MISMA, minimo):
            salida.append(z)
        elif len(salida) > 1 and z == max(alturas):
            salida[-1] = z
    return salida


def _caras(registro):
    for cara in registro["faces"]:
        yield from (cara["outer"] if isinstance(cara, dict) else cara[0])


def _de_frente(visto, hueco):
    """Se ve casi entero, a lo ancho y a lo alto: ni de canto ni a través de otra ventana."""
    ancho = max(math.dist(p[:2], q[:2]) for p in hueco for q in hueco)
    alto = max(p[2] for p in hueco) - min(p[2] for p in hueco)
    s, z = [p[0] for p in visto], [p[1] for p in visto]
    return max(s) - min(s) >= CASI * ancho and max(z) - min(z) >= CASI * alto


def filas(elegidas, resultado, elementos, niveles, *, seccion, suelo=0.0, minimo=0.0):
    """[(fila, alturas)] con al menos dos alturas cada una."""
    from .vistas_origen import identificadores

    if not (resultado["vistos"] or resultado["cortes"]):
        return []
    bajo, alto = resultado["cotas"]
    base = min(suelo, alto) if bajo < suelo else bajo
    cortados = {c["id"] for c in resultado["cortes"]}
    cajas = {}
    for a, b, quien in resultado["vistos"]:
        for i in identificadores(quien):
            cajas.setdefault(i, []).extend((a, b))
    por_id = {e["id"]: e for e in elementos}
    huecos = {h["guid"]: h for e in elementos for h in e.get("openings") or ()}
    salida = []
    for fila in leer(elegidas):
        # La solera cortada queda bajo el suelo: su canto también se acota.
        desde = bajo if seccion and fila == "niveles" else base
        dentro = lambda z, desde=desde: desde - MISMA <= z <= alto + MISMA
        alturas = {desde, alto}
        if fila == "huecos":
            propias = set()
            for e in elementos:
                if e["ifc_class"] not in ("IfcDoor", "IfcWindow") or e["id"] not in cortados | cajas.keys():
                    continue
                if (por_id.get(e.get("host")) or {}).get("ifc_class") != "IfcWall":
                    continue                        # una ventana de tejado no tiene antepecho
                # El hueco, no la carpintería: sin vierteaguas ni tapajuntas.
                puntos = list(_caras(huecos.get(e.get("fills")) or e))
                zs = [p[2] for p in puntos]
                if e["id"] not in cortados and not _de_frente(cajas[e["id"]], puntos):
                    continue
                propias |= {min(zs), max(zs)}
            if not any(map(dentro, propias)):
                continue
            alturas |= {z for z in propias if dentro(z)}
        elif fila == "niveles":
            if seccion:
                forjados_y_techos = [c for c in resultado["cortes"] if c["clase"] in ("IfcSlab", "IfcCovering")]
                alturas |= {z for c in forjados_y_techos for z in (min(v[1] for r in c["anillos"] for v in r),
                                                          max(v[1] for r in c["anillos"] for v in r)) if dentro(z)}
            if not seccion or len(alturas) == 2:
                alturas |= {float(n["elevation"]) for n in niveles if dentro(float(n["elevation"]))}
        alturas = _unir(alturas, 0.0 if fila == "total" else minimo)
        if len(alturas) >= 2 and not any(a == alturas for _f, a in salida):
            salida.append((fila, alturas))
    return salida


def trazos(cadenas, izquierda, altura, documento=None):
    """(líneas [(a, b)], textos [(texto, punto, giro)]) en coordenadas de la vista."""
    lineas, textos = [], []
    for numero, (_fila, alturas) in enumerate(cadenas):
        x = izquierda - (PRIMERA + ENTRE * numero) * altura
        lineas.append(((x, alturas[0]), (x, alturas[-1])))
        for z in alturas:
            lineas.append(((x - altura / 2, z), (x + altura, z)))
            lineas.append(((x - altura / 3, z - altura / 3), (x + altura / 3, z + altura / 3)))
        for a, b in zip(alturas, alturas[1:]):
            texto = longitud(b - a, documento)
            if b - a > 0.75 * altura * len(texto):
                textos.append((texto, (x - altura * 0.4, (a + b) / 2), 90.0))
            else:                                   # no cabe a lo largo: tumbado, junto a la línea
                textos.append((texto, (x - altura * 0.6, (a + b) / 2), 0.0))
    return lineas, textos


def dibujar(espacio, cadenas, izquierda, altura, xy, documento=None):
    """Entidades de las cotas en la capa de la vista."""
    from ezdxf.enums import TextEntityAlignment as Al

    lineas, textos = trazos(cadenas, izquierda, altura, documento)
    for a, b in lineas:
        yield espacio.add_line(xy(*a), xy(*b), dxfattribs={"layer": CAPA})
    for texto, punto, giro in textos:
        entidad = espacio.add_text(texto, dxfattribs={"layer": CAPA, "height": altura, "rotation": giro})
        entidad.set_placement(xy(*punto), align=Al.BOTTOM_CENTER if giro else Al.MIDDLE_RIGHT)
        yield entidad
