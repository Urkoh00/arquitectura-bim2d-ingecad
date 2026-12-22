# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ESQUINAMURO: cierra en L dos muros rectos de una vez, alargando o recortando ambos.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""ESQUINAMURO.

Se designan dos muros rectos, cada uno por la parte que se conserva. Los dos
llegan al cruce de sus líneas de referencia: el que no alcanza se alarga y el que
se pasa se recorta, como un empalme de radio cero. Los extremos quedan en el mismo
punto, así que el motor de encuentros los resuelve en esquina (L). Los dos cambios
son un solo Deshacer y cada muro conserva su identidad BIM y sus carpinterías.
"""
from __future__ import annotations

import math

from tools.base import Tool

from .architectural import metadata
from .incidencias_ejecucion import ERRORES_ORDEN
from .wall_operaciones import apply, reshape_wall, wall_from_pick

#: Por debajo de este seno del ángulo entre los muros se consideran paralelos.
PARALELOS = 1e-6
#: Un extremo a menos de esta distancia del cruce ya está en él.
YA_EN_EL_CRUCE = 1e-9


def cruce(a1, b1, a2, b2):
    """Punto donde se cortan las rectas a1b1 y a2b2; ValueError si son paralelas."""
    d1 = (b1[0] - a1[0], b1[1] - a1[1])
    d2 = (b2[0] - a2[0], b2[1] - a2[1])
    det = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(det) <= PARALELOS * math.hypot(*d1) * math.hypot(*d2):
        raise ValueError("los muros son paralelos: no forman esquina")
    t = ((a2[0] - a1[0]) * d2[1] - (a2[1] - a1[1]) * d2[0]) / det
    return (a1[0] + t * d1[0], a1[1] + t * d1[1])


def extremo_que_se_mueve(a, b, pick, x):
    """0 (el inicio a) o 1 (el final b): el extremo que llega al cruce ``x``.

    Si el cruce cae dentro del muro, se conserva la parte en la que se designó
    (se mueve el extremo del otro lado); si cae fuera, se mueve el extremo más
    próximo al cruce, que es el que se alarga."""
    d = (b[0] - a[0], b[1] - a[1])
    largo2 = d[0] * d[0] + d[1] * d[1]
    sx = ((x[0] - a[0]) * d[0] + (x[1] - a[1]) * d[1]) / largo2
    if 0.0 < sx < 1.0:
        sp = ((pick[0] - a[0]) * d[0] + (pick[1] - a[1]) * d[1]) / largo2
        if abs(sp - sx) * math.sqrt(largo2) <= YA_EN_EL_CRUCE:
            raise ValueError("designe el muro lejos del cruce, en la parte que se conserva")
        return 1 if sp < sx else 0
    return 0 if sx <= 0.0 else 1


def nuevos_extremos(datos1, pick1, datos2, pick2):
    """[(a, b, extremo movido)] de los dos muros para cerrar la esquina."""
    for datos in (datos1, datos2):
        if abs(float(datos.get("bulge") or 0.0)) > 0.0:
            raise ValueError("ESQUINAMURO trabaja con muros rectos")
    if datos1.get("id") == datos2.get("id"):
        raise ValueError("designe dos muros distintos")
    (a1, b1), (a2, b2) = ((tuple(map(float, d["a"])), tuple(map(float, d["b"]))) for d in (datos1, datos2))
    x = cruce(a1, b1, a2, b2)
    salida = []
    for a, b, pick in ((a1, b1, pick1), (a2, b2, pick2)):
        fin = extremo_que_se_mueve(a, b, pick, x)
        na, nb = (x, b) if fin == 0 else (a, x)
        if math.dist(na, nb) <= YA_EN_EL_CRUCE:
            raise ValueError("un muro quedaría sin longitud")
        salida.append((na, nb, fin))
    return salida


class EsquinaMuroTool(Tool):
    """ESQUINAMURO: dos muros rectos en esquina (L) de una vez, un solo Deshacer."""

    name = "ESQUINAMURO"
    entity_picker = True

    def start(self):
        self.name = type(self).name
        self.primero = None
        self.prompt("ESQUINAMURO: designe el primer muro por la parte que se conserva:")

    def on_point(self, p):
        p = (float(p[0]), float(p[1]))
        muro, _linea = wall_from_pick(self.ctx, p)
        if muro is None:
            self.ctx.echo("ESQUINAMURO: designe un muro (su contorno o su eje).")
            return
        if self.primero is None:
            self.primero = (muro, p)
            self.prompt("ESQUINAMURO: designe el segundo muro por la parte que se conserva:")
            return
        (muro1, p1), self.primero = self.primero, None
        try:
            (a1, b1, f1), (a2, b2, f2) = nuevos_extremos(metadata(muro1), p1, metadata(muro), p)
            # Los dos cambios en una sola orden: un solo Deshacer.
            apply(self.ctx, "ARQ ESQUINAMURO",
                  reshape_wall(muro1, a1, b1, f1) + reshape_wall(muro, a2, b2, f2))
            self.ctx.echo("ESQUINAMURO: esquina cerrada; los dos muros conservan su identidad BIM.")
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"ESQUINAMURO: {error}")
        self.prompt("ESQUINAMURO: designe el primer muro por la parte que se conserva (Intro termina):")

    def on_enter(self):
        self.ctx.finish()

    def preview_segments(self, cursor):
        return []
