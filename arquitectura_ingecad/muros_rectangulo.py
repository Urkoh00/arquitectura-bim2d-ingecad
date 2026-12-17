# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: opción «cUatro muros» de MURO: una estancia rectangular por dos esquinas.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Cuatro muros por dos esquinas opuestas, en un solo Deshacer.

El rectángulo se recorre siempre en sentido antihorario, se marque como se
marque. Así la referencia del muro tiene un significado fijo: con el
cuerpo a la izquierda el rectángulo es la medida exterior; a la derecha, la interior.
"""
from __future__ import annotations

import math
import re

_LADOS = re.compile(r"^\s*([0-9]+(?:[.,][0-9]+)?)\s*[xX×*]\s*([0-9]+(?:[.,][0-9]+)?)\s*$")
#: un número suelto va con punto: ``10,10`` es, como en todo IngeCAD, el punto (10, 10)
_NUMERO = re.compile(r"^\s*[0-9]+(?:\.[0-9]+)?\s*$")
MEDIDA = {"izquierda": "medida exterior", "derecha": "medida interior", "eje": "medida a ejes"}


def _valor(texto):
    return float(texto.replace(",", "."))


def esquinas(a, b, giro=0.0):
    """Los cuatro vértices del rectángulo de diagonal a-b girado ``giro`` grados, en antihorario."""
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    dx, dy = b[0] - a[0], b[1] - a[1]
    ancho, fondo = dx * c + dy * s, -dx * s + dy * c
    if abs(ancho) <= 1e-6 or abs(fondo) <= 1e-6:
        raise ValueError("las dos esquinas deben ser opuestas")
    x0, x1 = sorted((0.0, ancho))
    y0, y1 = sorted((0.0, fondo))
    return [(a[0] + x * c - y * s, a[1] + x * s + y * c) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def comprobar(vertices, espesor, referencia):
    """Un rectángulo por fuera debe dejar sitio a los dos muros de cada dirección."""
    libre = min(math.dist(vertices[0], vertices[1]), math.dist(vertices[1], vertices[2]))
    resto = {"izquierda": 2 * espesor, "eje": espesor, "derecha": 0.0}[referencia]
    if libre - resto <= 1e-6:
        raise ValueError("el rectángulo es más estrecho que sus muros")


def tramos_libres(a, b, espesor, referencia, muros):
    """Partes del lado a-b que no están ya ocupadas por un muro existente a lo largo de él.

    Dos estancias contiguas comparten su muro: dibujarlo dos veces daría dos
    muros en el mismo sitio."""
    from .geom.junctions import Wall

    lado = Wall("lado", a, b, espesor, referencia)
    libres = [(0.0, lado.length)]
    for muro in muros:
        if getattr(muro, "curved", False) or abs(lado.u[0] * muro.u[1] - lado.u[1] * muro.u[0]) > 1e-6:
            continue
        bordes = [lado.local(muro.point(s, t)) for s in (0.0, muro.length) for t in (muro.lo, muro.hi)]
        t0, t1 = min(p[1] for p in bordes), max(p[1] for p in bordes)
        if min(t1, lado.hi) - max(t0, lado.lo) <= 1e-6:
            continue                                  # paralelo, pero al lado
        s0, s1 = min(p[0] for p in bordes), max(p[0] for p in bordes)
        libres = [x for c, d in libres for x in ((c, min(d, s0)), (max(c, s1), d)) if x[1] > x[0]]
    minimo = max(espesor, 0.05)
    return [(lado.point(c, 0.0), lado.point(d, 0.0)) for c, d in libres if d - c > minimo]


class CuatroMuros:
    """Estado de la opción dentro de MURO. ``herramienta`` es la orden que la contiene."""

    def __init__(self, herramienta):
        self.h = herramienta
        self.a = None
        self.ancho = None
        self.giro = 0.0
        self.pide_giro = False
        self.cursor = None

    def pedir(self):
        h = self.h
        medida = MEDIDA[h.reference]
        if self.a is None:
            h.prompt(f"MURO cuatro muros ({medida}): primera esquina o [Giro <{self.giro:g}°>/Invertir/Salir]:")
        elif self.ancho is None:
            h.prompt(f"MURO cuatro muros ({medida}): esquina opuesta, o sus medidas (5x4):")
        else:
            h.prompt(f"MURO cuatro muros: fondo del rectángulo de {self.ancho:g} m:".replace(".", ","))

    def punto(self, p):
        if self.a is None:
            self.a = (float(p[0]), float(p[1]))
            self.h.last_point = self.a
            self.pedir()
        else:
            self.crear((float(p[0]), float(p[1])))

    def _por_medidas(self, ancho, fondo):
        """La esquina opuesta con esas medidas, hacia el lado del cursor."""
        c, s = math.cos(math.radians(self.giro)), math.sin(math.radians(self.giro))
        x, y = self.cursor or (self.a[0] + c - s, self.a[1] + s + c)
        dx, dy = x - self.a[0], y - self.a[1]
        ancho = math.copysign(ancho, dx * c + dy * s)
        fondo = math.copysign(fondo, -dx * s + dy * c)
        self.crear((self.a[0] + ancho * c - fondo * s, self.a[1] + ancho * s + fondo * c))

    def crear(self, b):
        from .architectural_v10 import create_wall
        from .incidencias_ejecucion import ERRORES_ORDEN
        from .wall_tools import apply

        h = self.h
        self.ancho = None
        try:
            v = esquinas(self.a, b, self.giro)
            comprobar(v, h.thickness, h.reference)
            vecinos = self._de_la_planta()
            tramos = [t for p, q in zip(v, v[1:] + v[:1])
                      for t in tramos_libres(p, q, h.thickness, h.reference, vecinos)]
            if not tramos:
                raise ValueError("ya hay muros en los cuatro lados")
            apply(h.ctx, "ARQ cuatro muros", [
                create_wall(p, q, h.thickness, h.height, h.base, h.reference, **h.bim) for p, q in tramos])
        except ERRORES_ORDEN as error:
            h.ctx.echo(f"MURO: no se han dibujado los cuatro muros: {error}.")
            self.pedir()
            return
        lados = " × ".join(f"{math.dist(v[i], v[i + 1]):.2f}" for i in (0, 1)).replace(".", ",")
        cuantos = "cuatro muros" if len(tramos) == 4 and not vecinos else f"{len(tramos)} muros nuevos en un rectángulo"
        h.ctx.echo(f"MURO: {cuantos} de {lados} m ({MEDIDA[h.reference]}). Siga con otro rectángulo o Intro para salir.")
        self.a = None
        h.last_point = None
        self.pedir()

    def _de_la_planta(self):
        """Los muros que hay a la altura de los nuevos."""
        from .compat import require_document
        from .exchange import read_model
        from .geom.junctions import walls_from_records

        base, cima = float(self.h.base), float(self.h.base) + float(self.h.height)
        registros = read_model(require_document(self.h.ctx).doc, strict=False)[0]
        return walls_from_records([(i, m) for i, m in registros
                                   if float(m["base"]) < cima - 1e-6 and float(m["base"]) + float(m["height"]) > base + 1e-6])

    def opcion(self, texto):
        """True si el texto es una respuesta de esta opción."""
        clave = str(texto).strip().casefold()
        if self.pide_giro:
            self.pide_giro = False
            try:
                self.giro = _valor(clave.rstrip("°"))
            except ValueError:
                self.h.ctx.echo("MURO: escriba el giro en grados.")
            self.pedir()
            return True
        if self.a is not None:
            medidas = _LADOS.match(clave)
            if medidas:
                self._por_medidas(*map(_valor, medidas.groups()))
                return True
            if _NUMERO.match(clave):
                if self.ancho is None:
                    self.ancho = _valor(clave)
                    self.pedir()
                else:
                    self._por_medidas(self.ancho, _valor(clave))
                return True
        if self.a is None and clave in ("giro", "g"):
            self.pide_giro = True
            self.h.prompt(f"MURO cuatro muros: giro del rectángulo en grados <{self.giro:g}>:")
            return True
        return False

    def intro(self):
        """Intro: suelta la esquina o la pregunta; True si la opción sigue abierta."""
        if self.pide_giro or self.ancho is not None or self.a is not None:
            self.pide_giro, self.ancho, self.a = False, None, None
            self.h.last_point = None
            self.pedir()
            return True
        return False

    def contorno(self, cursor):
        """Las caras de los cuatro muros con la esquina opuesta en el cursor."""
        self.cursor = (float(cursor[0]), float(cursor[1]))
        if self.a is None:
            return []
        from .architectural_v10 import wall_corners
        try:
            v = esquinas(self.a, self.cursor, self.giro)
        except ValueError:
            return []
        h, segmentos = self.h, []
        for p, q in zip(v, v[1:] + v[:1]):
            c = wall_corners(p, q, h.thickness, h.reference)
            segmentos += list(zip(c, c[1:] + c[:1]))
        return segmentos

    def cotas(self, px):
        """Las dos medidas del rectángulo, como cotas temporales."""
        if self.a is None or self.cursor is None:
            return []
        from . import temp_dims as TD
        from .compat import require_document
        from .geom.junctions import offsets
        try:
            v = esquinas(self.a, self.cursor, self.giro)
        except ValueError:
            return []
        lo, hi = offsets(self.h.thickness, self.h.reference)
        documento = require_document(self.h.ctx)
        # Se recorren al revés para que las cotas queden por fuera del rectángulo.
        return [TD.wall_dims(p, q, self.h.thickness, -hi, -lo, [], px, documento=documento)[0]
                for p, q in ((v[1], v[0]), (v[2], v[1]))]
