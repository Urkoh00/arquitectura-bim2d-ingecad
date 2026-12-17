# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sección quebrada: su línea por tramos, cómo se señala en planta, cómo se escribe y cómo se edita.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""La línea de una sección quebrada.

La vista guarda su línea recta de siempre (``p`` y ``q``) y, además, sus
``quiebros``: ``[[posición, desplazamiento], …]``. Desde cada posición, medida
sobre la línea, el corte sigue paralelo a ella y desplazado hacia donde se mira
(negativo, hacia atrás). Al ser medidas relativas a la línea, mover, girar o
reflejar la guía no las cambia.

Todos los tramos se miran en la misma dirección y los saltos, perpendiculares,
no se dibujan: la sección sale seguida, como en un plano.
"""
from __future__ import annotations

import math
import re

from .geom.soldadura import TOLERANCIA

CLAVE = "quiebros"


def leer(texto):
    """«4,50:1,20; 8:0» → [[4.5, 1.2], [8.0, 0.0]]. Vacío o «Recta», sin quiebros."""
    if isinstance(texto, (list, tuple)):
        return [[float(a), float(b)] for a, b in texto]
    texto = str(texto or "").strip()
    if texto.casefold() in ("", "recta", "no", "ninguno"):
        return []
    salida = []
    for parte in texto.split(";"):
        caso = re.fullmatch(r"\s*([+-]?\d+(?:[.,]\d+)?)\s*:\s*([+-]?\d+(?:[.,]\d+)?)\s*", parte)
        if caso is None:
            raise ValueError("Quiebros: escriba posición:desplazamiento separados por «;», por ejemplo 4,50:1,20; 8:0")
        salida.append([float(v.replace(",", ".")) for v in caso.groups()])
    return salida


def _numero(valor):
    return f"{valor:.4f}".rstrip("0").rstrip(".").replace(".", ",")


def mostrar(quiebros):
    return "; ".join(f"{_numero(s)}:{_numero(t)}" for s, t in quiebros or ()) or "Recta"


def validar(quiebros, largo):
    """Los quiebros ordenados dentro de la línea, o ``ValueError``."""
    previo, t_previo = 0.0, 0.0
    for par in quiebros:
        if len(par) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in par):
            raise ValueError("Cada quiebro necesita su posición y su desplazamiento, en metros")
        s, t = par
        if s <= previo + TOLERANCIA or s >= largo - TOLERANCIA:
            raise ValueError(f"Los quiebros deben ir en orden y dentro de la línea, entre 0 y {_numero(largo)} m")
        if abs(t - t_previo) <= TOLERANCIA:
            raise ValueError("Dos tramos seguidos de la sección tienen el mismo desplazamiento")
        previo, t_previo = s, t
    return quiebros


def tramos(quiebros, largo):
    """[(s0, s1, t)] de los tramos de corte."""
    paradas = [(0.0, 0.0), *((float(s), float(t)) for s, t in quiebros or ())]
    finales = [s for s, _t in paradas[1:]] + [largo]
    return [(s, fin, t) for (s, t), fin in zip(paradas, finales)]


def vertices(quiebros, largo):
    """Vértices (s, t) de la línea quebrada."""
    return [(s, t) for s0, s1, t in tramos(quiebros, largo) for s in (s0, s1)]


def en_planta(cam):
    """Los vértices de la línea de una cámara, en el dibujo."""
    return [tuple(cam.p[i] + cam.u[i] * s + cam.d[i] * t for i in (0, 1))
            for s, t in vertices(getattr(cam, CLAVE, ()), cam.largo)]


# --------------------------------------------------------------- señalar en planta

class Trazo:
    """Los puntos que pulsa el usuario, enderezados: un tramo, un salto, un tramo…

    El primer tramo da la dirección. Cada punto siguiente avanza o salta, según
    hacia dónde se haya movido más el cursor. Los desplazamientos se miden a la
    izquierda de la línea hasta que se sepa a qué lado se mira."""

    def __init__(self, p, q):
        largo = math.dist(p, q)
        if largo <= TOLERANCIA:
            raise ValueError("el segundo punto coincide con el primero")
        self.p = tuple(map(float, p[:2]))
        self.u = ((q[0] - p[0]) / largo, (q[1] - p[1]) / largo)
        self.n = (-self.u[1], self.u[0])
        self.puntos = [(0.0, 0.0), (largo, 0.0)]

    def local(self, punto):
        v = (punto[0] - self.p[0], punto[1] - self.p[1])
        return (v[0] * self.u[0] + v[1] * self.u[1], v[0] * self.n[0] + v[1] * self.n[1])

    def xy(self, punto):
        return tuple(self.p[i] + self.u[i] * punto[0] + self.n[i] * punto[1] for i in (0, 1))

    def siguiente(self, punto):
        """El vértice (s, t) que daría ese punto."""
        s, t = self.local(punto)
        s0, t0 = self.puntos[-1]
        if abs(t - t0) > abs(s - s0):
            return (s0, t)
        if s <= s0 + TOLERANCIA:
            raise ValueError("la línea de corte no puede retroceder")
        return (s, t0)

    def poner(self, punto):
        nuevo, (s0, t0) = self.siguiente(punto), self.puntos[-1]
        if math.dist(nuevo, (s0, t0)) <= TOLERANCIA:
            raise ValueError("el punto coincide con el anterior")
        anterior = self.puntos[-2]
        # dos movimientos seguidos en la misma dirección son uno solo
        mismo = abs(nuevo[1] - t0) <= TOLERANCIA and abs(anterior[1] - t0) <= TOLERANCIA
        salto = abs(nuevo[0] - s0) <= TOLERANCIA and abs(anterior[0] - s0) <= TOLERANCIA
        if mismo or salto:
            self.puntos.pop()
        self.puntos.append(nuevo)

    def retroceder(self):
        if len(self.puntos) <= 2:
            return False
        self.puntos.pop()
        return True

    @property
    def completo(self):
        """Acaba en un tramo de corte, no en un salto."""
        return abs(self.puntos[-1][1] - self.puntos[-2][1]) <= TOLERANCIA

    def datos(self, lado):
        """{'p', 'q', 'lado', 'quiebros'} mirando hacia ``lado``."""
        if not self.completo:
            raise ValueError("el último punto es un salto: termine con un tramo de corte")
        largo = self.puntos[-1][0]
        izquierda = [[a[0], b[1]] for a, b in zip(self.puntos, self.puntos[1:]) if abs(b[1] - a[1]) > TOLERANCIA]
        s, t = self.local(lado)
        en = next((z for s0, s1, z in tramos(izquierda, largo) if s <= s1), izquierda[-1][1] if izquierda else 0.0)
        if abs(t - en) <= TOLERANCIA:
            raise ValueError("indique hacia qué lado de la línea se mira")
        signo = 1.0 if t > en else -1.0
        return {"p": list(self.p), "q": list(self.xy((largo, 0.0))),
                "lado": [a + signo * b for a, b in zip(self.xy((largo / 2, 0.0)), self.n)],
                CLAVE: [[s_, signo * t_] for s_, t_ in izquierda]}


# ------------------------------------------------------------------------ agarres

def agarres(cam):
    """[(x, y, papel)]: el centro de cada salto y el de cada tramo desplazado."""
    quiebros = getattr(cam, CLAVE, ()) or ()
    punto = lambda s, t: tuple(cam.p[i] + cam.u[i] * s + cam.d[i] * t for i in (0, 1))
    salida, previo = [], 0.0
    for i, (s0, s1, t) in enumerate(tramos(quiebros, cam.largo)[1:]):
        salida.append((*punto(s0, (previo + t) / 2), f"arq_vista_salto_{i}"))
        salida.append((*punto((s0 + s1) / 2, t), f"arq_vista_tramo_{i}"))
        previo = t
    return salida


def mover_agarre(cam, papel, destino):
    """Los quiebros tras llevar un agarre a ``destino``; None si el papel es de otro."""
    caso = re.fullmatch(r"arq_vista_(salto|tramo)_(\d+)", str(papel))
    if caso is None:
        return None
    v = (destino[0] - cam.p[0], destino[1] - cam.p[1])
    quiebros = [list(q) for q in getattr(cam, CLAVE, ())]
    eje, direccion = (0, cam.u) if caso[1] == "salto" else (1, cam.d)
    quiebros[int(caso[2])][eje] = v[0] * direccion[0] + v[1] * direccion[1]
    return validar(quiebros, cam.largo)
