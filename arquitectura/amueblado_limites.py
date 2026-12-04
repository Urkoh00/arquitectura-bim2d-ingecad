# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comparte planta, altura real de puertas y envolventes de barrido para el amueblado.
import math

from .geom.soldadura import TOLERANCIA


def nivel_id(dibujo, registro, catalogo=None):
    """La identidad manda; una cota solo resuelve una planta si es inequívoca."""
    from .levels import load

    catalogo = catalogo or load(dibujo)
    identificador = registro.get("level_id")
    if identificador:
        if not any(n["id"] == identificador for n in catalogo["levels"]):
            raise ValueError("El elemento referencia una planta inexistente")
        return identificador
    nombre = str(registro.get("level") or "").strip().casefold()
    if nombre:
        coincidencias = [
            n for n in catalogo["levels"] if n["name"].casefold() == nombre
        ]
    else:
        coincidencias = [
            n
            for n in catalogo["levels"]
            if abs(n["elevation"] - float(registro.get("base", 0))) <= TOLERANCIA
        ]
    return coincidencias[0]["id"] if len(coincidencias) == 1 else None


def solapa_altura(base, altura, otra_base, otra_altura):
    """El contacto de dos planos no es una intersección de volumen."""
    return (
        base < otra_base + otra_altura - TOLERANCIA
        and otra_base < base + altura - TOLERANCIA
    )


def nivel_hueco(dibujo, pared, cota, catalogo):
    candidatas = [n for n in catalogo["levels"] if n["elevation"] <= cota + TOLERANCIA]
    if not candidatas:
        candidatas = [min(catalogo["levels"], key=lambda n: n["elevation"])]
    mayor = max(n["elevation"] for n in candidatas)
    candidatas = [n for n in candidatas if abs(n["elevation"] - mayor) <= TOLERANCIA]
    origen = nivel_id(dibujo, pared, catalogo)
    propio = next((n for n in candidatas if n["id"] == origen), None)
    if propio is not None:
        return propio
    if len(candidatas) != 1:
        raise ValueError(
            "La planta del hueco es ambigua; revise su muro y sus niveles"
        )
    return candidatas[0]


def _caja_arco(figura, circulo_completo):
    _tipo, centro, radio, inicio, final = figura
    if circulo_completo:
        return [
            (centro[0] - radio, centro[1] - radio),
            (centro[0] + radio, centro[1] + radio),
        ]
    amplitud = (final - inicio) % 360
    angulos = [
        inicio,
        final,
        *[a for a in (0, 90, 180, 270) if (a - inicio) % 360 <= amplitud],
    ]
    return [
        centro,
        *[
            (
                centro[0] + radio * math.cos(math.radians(a)),
                centro[1] + radio * math.sin(math.radians(a)),
            )
            for a in angulos
        ],
    ]


def cajas_puertas(
    dibujo, registros, base, planta=None, altura=0, incluir_polilineas=False, margen=0
):
    """Una lectura geométrica común; cada consumidor conserva su reserva conservadora."""
    from . import openings
    from .geom.junctions import walls_from_records
    from .levels import load
    from .wall_constraints import resolve

    catalogo = load(dibujo)
    paredes = {
        r["id"]: resolve(r, catalogo, dibujo)
        for r in registros
        if r.get("kind") == "wall"
    }
    especificaciones = {m.id: m for m in walls_from_records(list(paredes.items()))}
    cajas = []
    for registro in registros:
        if registro.get("kind") != "opening" or registro.get("type") != "door":
            continue
        pared = paredes.get(registro.get("wall_id"))
        if pared is None:
            raise ValueError(
                "Hay una puerta sin muro: revise el modelo antes de amueblar"
            )
        suelo = float(pared.get("base", 0)) + float(registro.get("sill", 0))
        alto = float(registro["height"])
        if altura:
            relevante = solapa_altura(base, altura, suelo, alto)
        else:
            relevante = suelo - TOLERANCIA <= base < suelo + alto - TOLERANCIA
        if not relevante:
            continue
        if (
            planta is not None
            and nivel_hueco(dibujo, pared, suelo, catalogo)["id"] != planta
        ):
            continue
        for figura in openings.plan_symbol(especificaciones[pared["id"]], registro):
            if figura[0] == "arc":
                puntos = _caja_arco(figura, incluir_polilineas)
            elif incluir_polilineas and figura[0] == "poly":
                puntos = figura[1]
            else:
                continue
            xs, ys = zip(*puntos)
            x0, x1 = min(xs) - margen, max(xs) + margen
            y0, y1 = min(ys) - margen, max(ys) + margen
            if x1 - x0 > TOLERANCIA and y1 - y0 > TOLERANCIA:
                cajas.append([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    return cajas
