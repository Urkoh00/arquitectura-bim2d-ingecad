# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: hueco del forjado de una escalera: se abre solo, la sigue si cambia y se cierra si desaparece.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Hueco que una escalera abre en el forjado al que sube.

La escalera decide qué abre (``slab_hole``: no, todo o altura). El forjado
guarda el hueco como los demás y anota en ``stair_holes`` de qué escalera es:
``{id del hueco: id de la escalera}``. ``HuecosEscaleraReactor`` compara, tras
cada orden, los huecos que hay con los que deberían estar, en el mismo Deshacer.

Un hueco dibujado a mano no se toca. Si ya cubre la escalera, no se abre otro.
"""
from __future__ import annotations

import math
import uuid

from core.commands import Command

from . import escaleras as E
from .architectural import metadata
from .geom import polygon as P
from .geom.regiones import region, ring
from .geom.soldadura import TOLERANCIA
from .incidencias_ejecucion import ERRORES_DATOS

ALTURA_LIBRE = 2.20              # m: DB-SUA 2, 1.1
MISMA_COTA = 0.30                # m: la cara superior del forjado y la llegada de la escalera


def contorno(datos, canto):
    """Contorno en planta de lo que hay que abrir en un forjado de ``canto`` m, o None."""
    forma, llegada = E.disposicion(datos), datos["rise"]
    celdas = [(h["contorno"], h["cota"]) for t in forma["tramos"] for h in t["huellas"]]
    celdas += [(m["contorno"], m["cota"]) for m in forma["mesetas"]]
    if datos["slab_hole"] == "altura":
        celdas = [c for c in celdas if llegada - canto - c[1] < ALTURA_LIBRE - TOLERANCIA]
    if not celdas:
        return None
    piezas = [p for poligono, _z in celdas for p in P.convex_parts(P.ccw(list(poligono)))]
    ojo = _ojo(datos, {cota for _c, cota in celdas})
    if ojo:
        piezas = piezas + P.convex_parts(ojo)
    lazos = P.merge(piezas)
    if len(lazos) != 1 or lazos[0][1]:
        return None
    return ring([E.a_planta(datos, p) for p in lazos[0][0]])


def _ojo(datos, cotas):
    """Contorno del ojo entre tramos que vuelven: va dentro del hueco, no deja una lengua de forjado."""
    eje, lineas = E.eje_y_lineas(datos)
    if not eje.giros or not eje.mismo_sentido() or abs(eje.giro_total) < math.radians(150):
        return None
    c = E.contrahuella(datos)
    primero = next((k for k in range(len(lineas) - 1) if any(abs((k + 1) * c - z) < 1e-6 for z in cotas)), None)
    if primero is None:
        return None
    a, b = lineas[primero], lineas[-1]
    dentro_izquierda = eje.giros[0] > 0
    borde = eje.izquierda if dentro_izquierda else eje.derecha
    u0, u1 = (a.ui, b.ui) if dentro_izquierda else (a.ud, b.ud)
    p0, p1 = (a.izquierda, b.izquierda) if dentro_izquierda else (a.derecha, b.derecha)
    puntos = [p0, *borde.entre(u0, u1), p1]
    if len(puntos) < 3 or abs(P.area(puntos)) < 1e-9:
        return None
    try:
        return ring(puntos)
    except ValueError:
        return None


def _leidos(dibujo):
    """({id: datos} de las escaleras, [(entidad, datos)] de los forjados)."""
    from .slabs import read

    escaleras, forjados = {}, []
    for entidad in dibujo.modelspace().query("INSERT HATCH"):
        clase = (metadata(entidad) or {}).get("kind")
        try:
            if clase == E.KIND:
                datos = E.leer(entidad)
                escaleras[datos["id"]] = datos
            elif clase == "slab":
                forjados.append((entidad, read(entidad)))
        except ERRORES_DATOS:
            continue                          # ARQVALIDAR señala el elemento ilegible
    return escaleras, forjados


def _iguales(a, b):
    return len(a) == len(b) and all(min(math.dist(p, q) for q in b) <= 1e-6 for p in a)


def _cubre(hueco, otro):
    piezas = P.convex_parts(P.ccw(list(otro)))
    return abs(P.overlap_area(P.convex_parts(P.ccw(list(hueco))), piezas) - abs(P.area(otro))) <= 1e-6


def revisar(dibujo):
    """([(entidad, registro nuevo)], [(id de la escalera, motivo)]) para que cada hueco esté en su sitio."""
    escaleras, forjados = _leidos(dibujo)
    cambios, motivos = [], []
    for entidad, forjado in forjados:
        propios = dict(forjado.get("stair_holes") or {})
        pares = list(zip(forjado["holes"], forjado["hole_ids"]))
        manuales = [(h, i) for h, i in pares if i not in propios]
        techo = forjado["base"] + forjado["thickness"]
        nuevos, dueños, fallos = list(manuales), {}, []
        for ident, datos in escaleras.items():
            if datos["slab_hole"] == "no" or abs(datos["base"] + datos["rise"] - techo) > MISMA_COTA:
                continue
            hueco = contorno(datos, forjado["thickness"])
            if hueco is None or P.overlap_area(P.convex_parts(forjado["outer"]), P.convex_parts(hueco)) <= 1e-6:
                continue
            if any(_cubre(h, hueco) for h, _i in nuevos):
                continue
            try:
                region(forjado["outer"], [h for h, _i in nuevos] + [hueco])
            except ValueError:
                fallos.append((ident, "el hueco toca el borde del forjado u otro hueco: ábralo con HUECOFORJADO"))
                continue
            # La identidad depende de la pareja: el mismo hueco conserva su GlobalId al moverse la escalera.
            propio = uuid.uuid5(uuid.NAMESPACE_URL, f"arquitectura:hueco:{ident}:{forjado['id']}").hex
            nuevos.append((hueco, propio))
            dueños[propio] = ident
        motivos += fallos
        igual = len(nuevos) == len(pares) and dueños == propios and all(
            i == j and _iguales(h, g) for (h, i), (g, j) in zip(_por_id(nuevos), _por_id(pares)))
        if igual:
            continue
        registro = {**forjado, "holes": [h for h, _i in nuevos], "hole_ids": [i for _h, i in nuevos], "stair_holes": dueños}
        if not dueños:
            registro.pop("stair_holes")
        cambios.append((entidad, registro))
    return cambios, motivos


def _por_id(pares):
    return sorted(pares, key=lambda par: par[1])


class SeguirEscaleras(Command):
    """Pone al día los huecos de los forjados; Rehacer vuelve a mirar el dibujo."""

    name = "ARQ huecos de escalera"
    needs_regen = True

    def __init__(self):
        self.hechos = []

    def do(self, document):
        from .slabs import EditSlab

        self.hechos = []
        for entidad, registro in revisar(document.doc)[0]:
            orden = EditSlab(entidad, registro)
            orden.do(document)
            self.hechos.append(orden)

    def undo(self, document):
        for orden in reversed(self.hechos):
            orden.undo(document)


class HuecosEscaleraReactor:
    """Después de cada orden, los forjados abren o cierran los huecos de las escaleras."""

    name = "arquitectura-huecos-escalera"

    def before(self, document):
        return True

    def react(self, document, state):
        if not _hay_que_mirar(document.doc):
            return None
        try:
            return SeguirEscaleras() if revisar(document.doc)[0] else None
        except ERRORES_DATOS:
            return None


def _hay_que_mirar(dibujo):
    """Sin escaleras que abran ni forjados con huecos de escalera no se calcula nada."""
    forjados = False
    vinculos = False
    for entidad in dibujo.modelspace().query("INSERT HATCH"):
        datos = metadata(entidad) or {}
        if datos.get("kind") == "slab":
            forjados = True
            vinculos = vinculos or bool(datos.get("stair_holes"))
        elif datos.get("kind") == E.KIND:
            vinculos = vinculos or datos.get("slab_hole", "no") != "no"
        if forjados and vinculos:
            return True
    return False


def motivo_de(dibujo, ident):
    """Por qué no se ha abierto el hueco de una escalera, o ''."""
    return next((texto for quien, texto in revisar(dibujo)[1] if quien == ident), "")
