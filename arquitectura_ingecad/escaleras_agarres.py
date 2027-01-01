# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: agarres de una escalera por su recorrido: arrastrar sus puntos o la escalera entera.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Agarres del recorrido de una escalera.

Cada punto del recorrido es un agarre, y otro en el centro de su lado más largo
lleva la escalera entera. En el centro de cada lado hay además un agarre de
**punto nuevo**: arrastrarlo añade un punto al recorrido (en el lado más largo
está a un cuarto, porque el centro es el de toda la escalera). Llevar un punto
sobre el de al lado lo quita. Al arrastrar se ve la escalera que saldría o, si ahí no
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

PUNTO, TODA, NUEVO = "arq_escalera_punto", "center", "arq_escalera_nuevo"
PREVIA = "ARQ_ESC_PREVIA"


def en_planta(datos):
    """Puntos del recorrido en el dibujo."""
    return [escaleras.a_planta(datos, p) for p in datos["path"]]


def centro(puntos):
    a, b = max(zip(puntos, puntos[1:]), key=lambda lado: math.dist(*lado))
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def nuevos_puntos(puntos):
    """Sitio del agarre de punto nuevo de cada lado: el centro, o un cuarto en el lado más largo."""
    largo = max(range(len(puntos) - 1), key=lambda k: math.dist(puntos[k], puntos[k + 1]))
    salida = []
    for k, (a, b) in enumerate(zip(puntos, puntos[1:])):
        t = 0.25 if k == largo else 0.5
        salida.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return salida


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
    """Puntos del recorrido con uno, o todos, llevados a ``destino``; o con uno nuevo.

    Índices: los puntos, luego el de toda la escalera y luego uno de punto nuevo por lado."""
    puntos, destino = en_planta(datos), (float(destino[0]), float(destino[1]))
    if not all(map(math.isfinite, destino)):
        raise ValueError("el agarre necesita un punto finito")
    if indice < len(puntos):
        puntos[indice] = destino
        return puntos
    if indice > len(puntos):
        lado = indice - len(puntos) - 1
        if not 0 <= lado < len(puntos) - 1:
            raise ValueError("ese lado del recorrido no existe")
        return [*puntos[:lado + 1], destino, *puntos[lado + 1:]]
    c = centro(puntos)
    return [(x + destino[0] - c[0], y + destino[1] - c[1]) for x, y in puntos]


def _a_local(datos, punto):
    """De planta al marco local: lo contrario de ``escaleras.a_planta``."""
    angulo = math.radians(datos["rotation"])
    c, s = math.cos(angulo), math.sin(angulo)
    x, y = punto[0] - datos["position"][0], punto[1] - datos["position"][1]
    x, y = x * c + y * s, y * c - x * s
    return (x, -y) if datos["mirrored"] else (x, y)


def retirar_previa(dibujo, *, restaurar=False):
    """Retira el bloque transitorio; al guardar devuelve antes la fuente visible.

    Durante el gesto solo cambia el nombre del INSERT. No se toca el recorrido,
    el marco ni la identidad BIM: el anfitrión sigue siendo dueño de su instantánea.
    """
    if PREVIA not in dibujo.blocks:
        return
    referencias = list(dibujo.modelspace().query('INSERT'))
    if restaurar:
        cambios = []
        for entidad in referencias:
            if entidad.dxf.name != PREVIA:
                continue
            datos = escaleras.leer(entidad)
            if datos.get('kind') != escaleras.KIND:
                raise ValueError('Vista previa de escalera sin su fuente BIM')
            nombre = escaleras.nombre_bloque(datos)
            if nombre not in dibujo.blocks:
                raise ValueError('Falta el bloque original de la escalera; cancele el agarre')
            cambios.append((entidad, nombre))
        for entidad, nombre in cambios:
            entidad.dxf.name = nombre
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
        return [*((x, y, PUNTO) for x, y in puntos), (*centro(puntos), TODA),
                *((x, y, NUEVO) for x, y in nuevos_puntos(puntos))]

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
            if self.indice != len(datos["path"]):
                self.contexto.echo("Escalera: " + resumen(nuevos))
                for criterio, valor, limite, estado in escaleras.comprobaciones(nuevos):
                    if estado == "INCUMPLE":
                        self.contexto.echo(f"  [{estado}] {criterio}: {valor} (límite {limite})")
            return
        self.cambio.do(documento)

    def undo(self, documento):
        if self.cambio is not None:
            self.cambio.undo(documento)


# ------------------------------------------------------------------ PUNTOESCALERA

def insertar(datos, punto):
    """Puntos del recorrido con ``punto`` añadido en el lado más cercano (o como nuevo extremo)."""
    puntos = en_planta(datos)
    p = (float(punto[0]), float(punto[1]))
    mejor = None
    for k, (a, b) in enumerate(zip(puntos, puntos[1:])):
        d = (b[0] - a[0], b[1] - a[1])
        largo2 = d[0] ** 2 + d[1] ** 2
        t = ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / largo2
        q = (a[0] + d[0] * min(1.0, max(0.0, t)), a[1] + d[1] * min(1.0, max(0.0, t)))
        if mejor is None or math.dist(p, q) < mejor[0]:
            mejor = (math.dist(p, q), k, t)
    _d, k, t = mejor
    if k == 0 and t < 0:
        return [p, *puntos]                       # antes del arranque: la escalera empieza ahí
    if k == len(puntos) - 2 and t > 1:
        return [*puntos, p]                       # más allá de la llegada: la prolonga
    return [*puntos[:k + 1], p, *puntos[k + 1:]]


def quitar(datos, punto):
    """Puntos del recorrido sin el más cercano a ``punto``."""
    puntos = en_planta(datos)
    if len(puntos) <= 2:
        raise ValueError("el recorrido necesita al menos dos puntos")
    k = min(range(len(puntos)), key=lambda i: math.dist(puntos[i], punto))
    return puntos[:k] + puntos[k + 1:]


def cambio(entidad, datos, puntos, nombre="ARQ puntos de escalera"):
    """Orden con un Deshacer que deja la escalera con esos puntos; ValueError si no se puede."""
    from .level_layers import RouteLevels
    from .transactions import SafeArchitecturalCommand

    nuevos = con_puntos(datos, puntos)
    return SafeArchitecturalCommand(nombre, [_Recolocar(entidad, nuevos), RouteLevels()]), nuevos
