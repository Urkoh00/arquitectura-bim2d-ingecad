# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: espacio que un recinto deja libre delante de sus ventanas al amueblarlo.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Franja interior delante de cada ventana de un recinto, con su antepecho.

Un mueble que cabe bajo el antepecho no la tapa; uno más alto, sí. La usan el
amueblado automático y el baño accesible. Sin dependencias de Qt.
"""
from __future__ import annotations

from .geom import origen_local as OL
from .geom import polygon as P
from .geom.soldadura import TOLERANCIA

FONDO = 0.60


def franjas(dibujo, recinto_id, fondo=FONDO, origen=(0.0, 0.0)):
    """[(piezas convexas de la franja, cota del antepecho, cota del dintel)], en el origen dado."""
    from . import planta_recintos as PR
    from .architectural import metadata

    if not any((m := metadata(e) or {}).get("kind") == "opening" and m.get("type") == "window"
               for e in dibujo.modelspace()):
        return []
    modelo = PR.leer(dibujo)
    recinto = next((r for r in modelo["recintos"] if r["id"] == recinto_id), None)
    salida = []
    for hueco, signo in recinto["huecos"] if recinto else ():
        if hueco["tipo"] != "window":
            continue
        muro, registro = modelo["red"].specs[hueco["muro"]], hueco["registro"]
        cara = muro.hi if signo > 0 else muro.lo
        s0, ancho = float(registro["offset"]), float(registro["width"])
        tramos = 8 if muro.bulge else 1
        piezas = []
        for i in range(tramos):
            a, b = s0 + ancho * i / tramos, s0 + ancho * (i + 1) / tramos
            lazo = [muro.point(s, cara + signo * t) for s, t in ((a, 0.0), (b, 0.0), (b, fondo), (a, fondo))]
            piezas.append(P.ccw(OL.lazo_local(lazo, origen)))
        salida.append((piezas, hueco["base"], hueco["base"] + float(registro["height"])))
    return salida


def tapa(piezas, abajo, arriba, ventanas, siempre=False):
    """Algo entre las cotas ``abajo`` y ``arriba`` se pone delante de una ventana.

    Con ``siempre`` cuenta también lo que queda por debajo del antepecho."""
    return any((siempre or (arriba > antepecho + TOLERANCIA and abajo < dintel - TOLERANCIA))
               and P.overlap_area(piezas, franja) > TOLERANCIA
               for franja, antepecho, dintel in ventanas)
