# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: agarres de una escalera por su recorrido: arrastrar sus puntos o la escalera entera.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Agarres del recorrido de una escalera.

Cada punto del recorrido es un agarre, y otro en el centro de su lado más largo
lleva la escalera entera. Al arrastrar se ve la escalera que saldría o, si ahí no
cabe, solo el recorrido. Al soltar se guarda con un Deshacer; si no es posible, no cambia nada
y se dice el motivo.

La vista previa es un bloque de paso que se retira al soltar o en cuanto
IngeCAD vuelve a pedir los agarres. Los datos no se tocan durante el gesto.
"""
from __future__ import annotations

import math

from core.commands import Command

from . import escaleras, escaleras_trazado as T
from .architectural import metadata
from .escaleras_edicion import EditarEscalera
from .incidencias_ejecucion import ERRORES_ORDEN

PUNTO, TODA = "arq_escalera_punto", "center"
PREVIA = "ARQ_ESC_PREVIA"


def en_planta(datos):
    """Puntos del recorrido en el dibujo."""
    return [escaleras.a_planta(datos, p) for p in datos["path"]]


def centro(puntos):
    a, b = max(zip(puntos, puntos[1:]), key=lambda lado: math.dist(*lado))
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def con_puntos(datos, puntos):
    """Datos de la misma escalera por otros puntos. ValueError si no se puede construir.

    Llevar un punto sobre el de al lado lo quita."""
    from .escalera_tools import en_local

    arranque, angulo, local = en_local(T.limpiar(puntos))
    if datos["mirrored"]:                       # una simétrica sigue siéndolo: sus lados no se cambian
        local = [[x, -y] for x, y in local]
    nuevos = escaleras.normalizar({**datos, "path": local, "rotation": angulo})
    nuevos["position"] = [float(v) for v in arranque]
    return nuevos


def arrastrados(datos, indice, destino):
    """Puntos del recorrido con uno, o todos, llevados a ``destino``."""
    puntos, destino = en_planta(datos), (float(destino[0]), float(destino[1]))
    if not all(map(math.isfinite, destino)):
        raise ValueError("el agarre necesita un punto finito")
    if indice < len(puntos):
        puntos[indice] = destino
        return puntos
    c = centro(puntos)
    return [(x + destino[0] - c[0], y + destino[1] - c[1]) for x, y in puntos]


def _a_local(datos, punto):
    """De planta al marco local: lo contrario de ``escaleras.a_planta``."""
    angulo = math.radians(datos["rotation"])
    c, s = math.cos(angulo), math.sin(angulo)
    x, y = punto[0] - datos["position"][0], punto[1] - datos["position"][1]
    x, y = x * c + y * s, y * c - x * s
    return (x, -y) if datos["mirrored"] else (x, y)


def retirar_previa(dibujo):
    """Quita el bloque de paso si ninguna escalera lo está usando."""
    if PREVIA in dibujo.blocks and not any(e.dxf.name == PREVIA for e in dibujo.modelspace().query("INSERT")):
        dibujo.blocks.delete_block(PREVIA, safe=False)


class AgarresRecorrido:
    def datos(self, entidad):
        """Datos de una escalera por su recorrido que se puede editar, o None."""
        registro = metadata(entidad) or {}
        if (entidad.dxftype() != "INSERT" or registro.get("kind") != escaleras.KIND
                or registro.get("stair_type") != "trazado"):
            return None
        from types import SimpleNamespace

        from .level_layers import require_unlocked

        capas = entidad.doc.layers
        if entidad.dxf.layer in capas:
            capa = capas.get(entidad.dxf.layer)
            if not capa.is_on() or capa.is_frozen() or capa.is_locked():
                return None
        try:
            # La planta no cuenta: una escalera sube de una a otra y su capa ya dice si se ve.
            require_unlocked(SimpleNamespace(doc=entidad.doc), entidad)
            return escaleras.leer(entidad)
        except ValueError:
            return None

    def grips(self, entidad):
        datos = self.datos(entidad)
        if datos is None:
            return None
        retirar_previa(entidad.doc)
        puntos = en_planta(datos)
        return [*((x, y, PUNTO) for x, y in puntos), (*centro(puntos), TODA)]

    def move(self, entidad, indice, destino):
        datos = self.datos(entidad)
        if datos is None:
            return False
        try:
            puntos = arrastrados(datos, indice, destino)
        except ValueError:
            return True
        try:
            nuevos = con_puntos(datos, puntos)
            trazos = [([escaleras.a_planta(nuevos, p) for p in t["points"]], t["closed"]) for t in escaleras.simbolo(nuevos)]
        except ValueError:
            trazos = [(puntos, False)]
        bloques = entidad.doc.blocks
        bloque = bloques.get(PREVIA) if PREVIA in bloques else bloques.new(PREVIA)
        bloque.delete_all_entities()
        for trazo, cerrado in trazos:
            bloque.add_lwpolyline([_a_local(datos, p) for p in trazo], close=cerrado, dxfattribs={"layer": "0", "color": 0})
        entidad.dxf.name = PREVIA
        return True

    def drop(self, contexto, entidad, indice, destino):
        return CambiarRecorrido(contexto, entidad, indice, destino) if self.datos(entidad) is not None else None


class _Recolocar(EditarEscalera):
    """Como editar sus propiedades, pero también cambia el arranque."""

    def __init__(self, entidad, nuevos):
        super().__init__(entidad, nuevos)
        self.nuevos["position"] = nuevos["position"]


class CambiarRecorrido(Command):
    """Se construye al soltar, cuando IngeCAD ya ha retirado su vista previa."""

    name = "ARQ recorrido de escalera"
    needs_regen = True

    def __init__(self, contexto, entidad, indice, destino):
        self.contexto, self.entidad = contexto, entidad
        self.indice, self.destino = indice, tuple(destino[:2])
        self.cambio = None

    def do(self, documento):
        from .escalera_tools import resumen
        from .level_layers import RouteLevels
        from .transactions import SafeArchitecturalCommand

        retirar_previa(documento.doc)
        if self.cambio is None:
            datos = escaleras.leer(self.entidad)
            try:
                nuevos = con_puntos(datos, arrastrados(datos, self.indice, self.destino))
                cambio = SafeArchitecturalCommand(self.name, [_Recolocar(self.entidad, nuevos), RouteLevels()])
                cambio.do(documento)
            except ERRORES_ORDEN as error:
                self.contexto.echo(f"Escalera sin modificar: {error}")
                return
            self.cambio = cambio
            if self.indice < len(datos["path"]):
                self.contexto.echo("Escalera: " + resumen(nuevos))
                for criterio, valor, limite, estado in escaleras.comprobaciones(nuevos):
                    if estado == "INCUMPLE":
                        self.contexto.echo(f"  [{estado}] {criterio}: {valor} (límite {limite})")
            return
        self.cambio.do(documento)

    def undo(self, documento):
        if self.cambio is not None:
            self.cambio.undo(documento)
