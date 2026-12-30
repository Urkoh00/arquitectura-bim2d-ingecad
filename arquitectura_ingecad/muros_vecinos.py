# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: distancia libre de un muro a sus vecinos paralelos, traslado que estira sus encuentros y candados.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Cota a los muros vecinos y candado.

Al seleccionar un muro recto, las cotas de la selección miden la distancia libre,
de cara a cara, hasta el muro paralelo más próximo a cada lado. Escribir otra
medida traslada el muro en perpendicular: las esquinas y los muros que acometen a
él en T se estiran con él, en un solo Deshacer.

**Candado.** Una cota puede bloquearse. El muro guarda en ``candados`` la
distancia libre y el vecino, y desde entonces le sigue: si el vecino se mueve, el
muro se traslada lo mismo después de la regeneración (``SeguirCandados``), en el
mismo paso de Deshacer. Si se mueven los dos juntos no cambia nada. Para cambiar
la medida bloqueada hay que quitar antes el candado. Una copia del muro no hereda
sus candados (``sync``).
"""
from __future__ import annotations

import copy
import math

from core.commands import Command

from .architectural import metadata
from .geom import junctions as J
from .geom.soldadura import TOLERANCIA

#: Paralelismo admitido entre dos muros (seno del ángulo).
PARALELO = 1e-6
ROLES = {1: "vecino_a", -1: "vecino_b"}
LADOS = {rol: lado for lado, rol in ROLES.items()}


def _spec(registro):
    return J.walls_from_records([(registro["id"], registro)])[0]


def _cara(spec, lado):
    """Desplazamiento lateral de la cara del muro hacia ``lado``."""
    return spec.hi if lado > 0 else spec.lo


def _misma_planta(uno, otro):
    if uno.get("level_id") != otro.get("level_id"):
        return False
    abajo = max(float(uno["base"]), float(otro["base"]))
    arriba = min(float(uno["base"]) + float(uno["height"]), float(otro["base"]) + float(otro["height"]))
    return arriba - abajo > TOLERANCIA


def medir(registro, otro):
    """{'lado', 'distancia', 'tramo': (s0, s1)} del vecino paralelo ``otro``, o None.

    La distancia es libre, de cara a cara; el tramo es lo que se solapan a lo largo
    del muro."""
    if registro.get("bulge") or otro.get("bulge") or otro["id"] == registro["id"]:
        return None
    if not _misma_planta(registro, otro):
        return None
    spec, vecino = _spec(registro), _spec(otro)
    if abs(spec.u[0] * vecino.u[1] - spec.u[1] * vecino.u[0]) > PARALELO:
        return None
    s = sorted(spec.local(p)[0] for p in (vecino.a, vecino.b))
    tramo = (max(0.0, s[0]), min(spec.length, s[1]))
    if tramo[1] - tramo[0] <= TOLERANCIA:
        return None
    caras = [spec.local(vecino.point(s_, lateral))[1] for s_ in (0.0,) for lateral in (vecino.lo, vecino.hi)]
    if min(caras) >= spec.hi - TOLERANCIA:
        lado, cara_vecino = 1, min(caras)
    elif max(caras) <= spec.lo + TOLERANCIA:
        lado, cara_vecino = -1, max(caras)
    else:
        return None                          # se solapan en planta: no hay distancia libre
    return {"lado": lado, "distancia": lado * (cara_vecino - _cara(spec, lado)), "tramo": tramo}


def vecinos(registro, registros):
    """{rol: {'id', 'lado', 'distancia', 'tramo'}} del vecino más próximo a cada lado."""
    salida = {}
    for otro in registros:
        medida = medir(registro, otro)
        if medida is None:
            continue
        rol = ROLES[medida["lado"]]
        if rol not in salida or medida["distancia"] < salida[rol]["distancia"] - TOLERANCIA:
            salida[rol] = {"id": otro["id"], **medida}
    return salida


def candados(registro):
    """Candados válidos del muro: [{'vecino', 'lado', 'distancia'}]."""
    salida = []
    for c in registro.get("candados") or ():
        if (isinstance(c, dict) and isinstance(c.get("vecino"), str) and c.get("lado") in (1, -1)
                and isinstance(c.get("distancia"), (int, float)) and math.isfinite(c["distancia"])):
            salida.append({"vecino": c["vecino"], "lado": c["lado"], "distancia": float(c["distancia"])})
    return salida


def bloqueado(registro, rol):
    """El candado del muro en ese lado, o None."""
    return next((c for c in candados(registro) if c["lado"] == LADOS[rol]), None)


# ----------------------------------------------------------------------- traslado

def comandos_traslado(entidad, desplazamiento, mover=None):
    """Órdenes que trasladan el muro ``desplazamiento`` y estiran lo que se une a él.

    Las esquinas coincidentes las resuelve ``muros_agarres.comandos_extremos``; aquí
    se añaden los muros que acometen en T (un extremo dentro del espesor del muro),
    cuyo extremo se traslada igual. ``mover``: identidades que ya se trasladan
    enteras en la misma operación y no deben estirarse."""
    from .muros_agarres import comandos_extremos, disponible
    from .wall_operaciones import reshape_wall

    datos = metadata(entidad)
    dx, dy = desplazamiento
    inicial = (datos["a"][0] + dx, datos["a"][1] + dy)
    final = (datos["b"][0] + dx, datos["b"][1] + dy)
    comandos = comandos_extremos(entidad, inicial, final, 1)
    tocados = {getattr(c, "new_record", {}).get("id") for c in comandos}
    spec = _spec(datos)
    for otra in entidad.doc.modelspace():
        registro = metadata(otra) or {}
        if (otra is entidad or registro.get("kind") != "wall" or registro["id"] in tocados
                or registro["id"] in (mover or ()) or not _misma_planta(datos, registro)):
            continue
        extremos = [tuple(registro["a"]), tuple(registro["b"])]
        movido = None
        for indice, punto in enumerate(extremos):
            s, lateral = spec.local(punto)
            if (TOLERANCIA < s < spec.length - TOLERANCIA
                    and spec.lo - TOLERANCIA <= lateral <= spec.hi + TOLERANCIA):
                extremos[indice] = (punto[0] + dx, punto[1] + dy)
                movido = indice
        if movido is None:
            continue
        if registro.get("bulge"):
            raise ValueError("Un muro curvo acomete a este muro; muévalo con sus agarres")
        if not disponible(otra):
            raise ValueError("Un muro que acomete a este está bloqueado o no es editable")
        comandos.extend(reshape_wall(otra, *extremos, movido))
    return comandos


def desplazamiento(registro, rol, valor, actual):
    """Vector que lleva la distancia libre de ``actual`` a ``valor`` hacia el lado del rol."""
    spec = _spec(registro)
    paso = (actual - valor) * LADOS[rol]
    return (spec.n[0] * paso, spec.n[1] * paso)


# ----------------------------------------------------------------------- candados

def poner_candado(registro, rol, vecino, distancia):
    nuevo = copy.deepcopy(registro)
    lado = LADOS[rol]
    resto = [c for c in candados(registro) if c["lado"] != lado]
    nuevo["candados"] = resto + [{"vecino": vecino, "lado": lado, "distancia": float(distancia)}]
    return nuevo


def quitar_candado(registro, rol):
    nuevo = copy.deepcopy(registro)
    resto = [c for c in candados(registro) if c["lado"] != LADOS[rol]]
    if resto:
        nuevo["candados"] = resto
    else:
        nuevo.pop("candados", None)
    return nuevo


def pendientes(dibujo):
    """[(entidad del muro, desplazamiento)] de los muros cuyo candado ya no se cumple.

    Se resuelven en orden: si el vecino también está bloqueado a otro, primero ese."""
    entidades = {}
    registros = {}
    for e in dibujo.modelspace():
        datos = metadata(e) or {}
        if datos.get("kind") == "wall":
            entidades[datos["id"]] = e
            registros[datos["id"]] = datos
    salida = []
    for identidad, registro in registros.items():
        for c in candados(registro):
            vecino = registros.get(c["vecino"])
            if vecino is None:
                continue                      # el vecino ya no existe: ARQVALIDAR lo dice
            medida = medir(registro, vecino)
            if medida is None or medida["lado"] != c["lado"]:
                continue                      # ya no son paralelos o se cruzan: no se fuerza
            if abs(medida["distancia"] - c["distancia"]) > TOLERANCIA:
                salida.append((entidades[identidad],
                               desplazamiento(registro, ROLES[c["lado"]], c["distancia"], medida["distancia"])))
    return salida


class SeguirCandados(Command):
    """Después de una regeneración, traslada los muros con candado cuyo vecino se movió.

    Va dentro del mismo paso de Deshacer que la edición; si traslada algo, vuelve a
    regenerar los encuentros. Rehacer repite las mismas órdenes."""

    name = "ARQ candados de cotas"
    needs_regen = True
    PASADAS = 8

    def __init__(self):
        self.hechos = None

    def do(self, document):
        from .wall_network import RegenerateContoursCommand
        from .transactions import deshacer_todos

        rehacer = self.hechos is not None
        diario = self.hechos
        aplicados = []
        completado = False
        try:
            if rehacer:
                for comando in diario:
                    comando.do(document)
                    aplicados.append(comando)
                completado = True
                return
            self.hechos = aplicados
            for _pasada in range(self.PASADAS):
                faltan = pendientes(document.doc)
                if not faltan:
                    break
                for entidad, vector in faltan:
                    for comando in comandos_traslado(entidad, vector):
                        comando.do(document)
                        aplicados.append(comando)
                regeneracion = RegenerateContoursCommand()
                regeneracion.do(document)
                aplicados.append(regeneracion)
            else:
                raise ValueError("Los candados de cotas se contradicen; quite alguno")
            completado = True
        finally:
            if not completado:
                try:
                    deshacer_todos(aplicados, document)
                finally:
                    self.hechos = diario if rehacer else None

    def undo(self, document):
        from .transactions import deshacer_todos

        deshacer_todos(self.hechos or (), document)
