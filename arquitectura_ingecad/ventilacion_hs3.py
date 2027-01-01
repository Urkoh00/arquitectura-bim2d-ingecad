# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: caudales de ventilación de las viviendas y sus aberturas (DB-HS 3).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-HS 3: caudales mínimos, equilibrado, aberturas y ventilación complementaria.

``caudales`` calcula los de la tabla 2.1 y sube el menor de los dos totales
(admisión o extracción) hasta igualarlos. El proyecto los adopta con la orden
VENTILACIONARQ, que los guarda en cada recinto: desde entonces el panel
compara lo guardado con lo exigible. Sin dependencias de Qt.
"""
from __future__ import annotations

import math

from . import planta_recintos as PR
from .cumplimiento import numero_comprobado as _num, detalle, fila, peor
from .incidencias_ejecucion import primero

#: número de dormitorios → (principal, otros dormitorios, estar, total húmedos, por húmedo), l/s (tabla 2.1)
TABLA = ((1, (8.0, 4.0, 6.0, 12.0, 6.0)), (2, (8.0, 4.0, 8.0, 24.0, 7.0)), (math.inf, (8.0, 4.0, 10.0, 33.0, 8.0)))
TRASTERO, GARAJE, COCINA = 0.7, 120.0, 50.0        # l/s·m², l/s·plaza y l/s de la campana
SECOS, HUMEDOS = {"estar", "dormitorio", "despacho"}, {"baño", "cocina", "lavadero"}
COMPLEMENTARIA = {"estar", "dormitorio", "cocina"}


def _clase(recinto):
    return (recinto["registro"].get("cte") or {}).get("HS3", "")


def papeles(recinto):
    """{'admision', 'extraccion'} según la clasificación HS 3 del recinto o, si falta, su uso."""
    clase = _clase(recinto)
    if clase:
        salida = set()
        if clase in ("Salas de estar y comedores", "Dormitorio principal", "Resto de dormitorios"):
            salida.add("admision")
        if clase == "Locales húmedos" or "cocina" in recinto["grupos"]:
            salida.add("extraccion")
        return salida
    return ({"admision"} if recinto["grupos"] & SECOS else set()) | (
        {"extraccion"} if recinto["grupos"] & HUMEDOS else set())


def caudales(recintos):
    """({id: {'admision', 'extraccion'}} equilibrados, {id: mínimos}, resumen) de una vivienda."""
    secos = [r for r in recintos if r["interior"] and "admision" in papeles(r)]
    humedos = [r for r in recintos if r["interior"] and "extraccion" in papeles(r)]
    dormitorios = [r for r in secos if "dormitorio" in r["grupos"]]
    principal, otros, estar, total, local = primero((v for n, v in TABLA if max(1, len(dormitorios)) <= n), "el valor queda fuera de la tabla")
    jefe = next((r for r in dormitorios if _clase(r) == "Dormitorio principal" or "principal" in
                 PR.llano(f"{r['registro'].get('use')} {r['nombre']}")), None)
    jefe = jefe or max(dormitorios, key=lambda r: r["util"]["area"], default=None)
    minimos = {r["id"]: {} for r in (*secos, *humedos)}
    for r in secos:
        minimos[r["id"]]["admision"] = (principal if r is jefe else otros) if r in dormitorios else estar
    for r in humedos:
        minimos[r["id"]]["extraccion"] = local
    entra = sum(m.get("admision", 0.0) for m in minimos.values())
    sale = max(total if humedos else 0.0, local * len(humedos))
    caudal = max(entra, sale)
    salida = {}
    for ident, m in minimos.items():
        salida[ident] = {}
        if "admision" in m:
            salida[ident]["admision"] = m["admision"] * caudal / entra
        if "extraccion" in m:
            salida[ident]["extraccion"] = caudal / len(humedos)
    return salida, minimos, {"dormitorios": len(dormitorios), "admision": entra, "extraccion": sale,
                             "caudal": caudal, "total_humedos": total if humedos else 0.0}


def aberturas(q):
    """Áreas efectivas mínimas (cm²) de la tabla 4.1 para los caudales de un recinto."""
    salida = {f"abertura_{k}": 4.0 * v for k, v in q.items()}
    paso = max(q.values(), default=0.0)
    salida["abertura_paso"] = max(70.0, 8.0 * paso)
    return salida


def texto_recinto(nombre, q):
    """«Baño: extracción 12 l/s; aberturas de 48 cm² y de paso 96 cm²»."""
    nombres = {"admision": "admisión", "extraccion": "extracción"}
    areas = aberturas(q)
    return (f"{nombre}: " + " y ".join(f"{nombres[k]} {_num(v, 1)} l/s" for k, v in q.items())
            + "; aberturas de " + " y ".join(f"{_num(areas['abertura_' + k], 0)}" for k in q)
            + f" cm² y de paso {_num(areas['abertura_paso'], 0)} cm²")


def filas(modelo, tipo_edificio):
    articulo = "DB-HS 3, 2 y tablas 2.1 y 4.1"
    unidades = PR.unidades(modelo, tipo_edificio)
    viviendas = {k: u for k, u in unidades.items() if u["tipo"] == "vivienda"}
    residencial = tipo_edificio in ("ViviendaUnifamiliar", "BloqueDeViviendaCompleto", "ViviendaIndividualEnBloque")
    alcance = (f"Caudal constante. La cocina necesita además extracción propia de {COCINA:.0f} l/s; "
               "los conductos y extractores no se comprueban")
    if not viviendas:
        estado = "PENDIENTE" if residencial else "NO APLICA"
        aviso = [detalle("Asigne los recintos a sus viviendas (UNIDADUSO)", "PENDIENTE")] if residencial else []
        return [fila("hs3", "DB-HS", "HS 3 · Caudales de ventilación", articulo, estado, detalle=aviso,
                     alcance=alcance if residencial else "En otros usos se aplica el RITE, salvo garajes")]
    lineas, estados, valores = [], [], []
    for nombre, unidad in viviendas.items():
        propuesto, minimos, total = caudales(unidad["recintos"])
        if not minimos:
            continue
        valores.append(f"{nombre}: {_num(total['caudal'], 0)} l/s")
        guardados = {r["id"]: r["registro"].get("ventilacion") or {} for r in unidad["recintos"]}
        if not any(guardados.values()):
            estados.append("PENDIENTE")
            lineas.append(detalle(
                f"{nombre}: {total['dormitorios']} dormitorios; admisión {_num(total['admision'], 0)} y extracción "
                f"{_num(total['extraccion'], 0)} l/s; caudal equilibrado {_num(total['caudal'], 0)} l/s. "
                "Adóptelo con VENTILACIONARQ", "PENDIENTE"))
            continue
        for r in unidad["recintos"]:
            for clave, minimo in minimos.get(r["id"], {}).items():
                tiene = float(guardados[r["id"]].get(clave) or 0.0)
                if tiene + 1e-6 < minimo:
                    estados.append("INCUMPLE")
                    lineas.append(detalle(f"{nombre}, {r['nombre']}: {'admisión' if clave == 'admision' else 'extracción'}"
                                          f" de {_num(tiene, 1)} l/s, mínimo {_num(minimo, 1)}", "INCUMPLE", [r["handle"]]))
        entra, sale = (sum(float(g.get(k) or 0.0) for g in guardados.values()) for k in ("admision", "extraccion"))
        if abs(entra - sale) > 0.05 or sale + 1e-6 < total["total_humedos"]:
            estados.append("INCUMPLE")
            lineas.append(detalle(f"{nombre}: admisión {_num(entra, 1)} y extracción {_num(sale, 1)} l/s; deben ser "
                                  f"iguales y de {_num(total['caudal'], 0)} l/s como mínimo", "INCUMPLE"))
        else:
            estados.append("CUMPLE")
        lineas += [detalle(f"{nombre}, " + texto_recinto(r["nombre"], guardados[r["id"]]), "CUMPLE", [r["handle"]])
                   for r in unidad["recintos"] if guardados[r["id"]]]
    salida = [fila("hs3", "DB-HS", "HS 3 · Caudales de ventilación", articulo, peor(estados),
                   valor="; ".join(valores[:3]) + ("…" if len(valores) > 3 else ""), detalle=lineas, alcance=alcance)]
    salida.append(_complementaria(viviendas))
    otros = [(k, r) for k, u in unidades.items() for r in u["recintos"] if r["grupos"] & {"garaje", "trastero"}
             and not (r["grupos"] & {"trastero"} and "despensa" in PR.llano(r["nombre"]))]
    if otros:
        lineas = [detalle(f"{r['nombre']}: " + (f"{GARAJE:.0f} l/s por plaza" if "garaje" in r["grupos"] else
                  f"{_num(TRASTERO * r['util']['area'], 1)} l/s ({_num(r['util']['area'])} m²)"), "REVISAR",
                  [r["handle"]]) for _k, r in otros]
        salida.append(fila("hs3_otros", "DB-HS", "HS 3 · Garajes y trasteros", "DB-HS 3, tabla 2.2", "REVISAR",
                           valor=f"{len(otros)} recintos", detalle=lineas,
                           alcance="Da el caudal exigible; también vale la ventilación natural del apartado 3.1"))
    return salida


def _complementaria(viviendas):
    from .habitabilidad import luz_y_aire

    lineas, estados = [], []
    for nombre, unidad in viviendas.items():
        for r in unidad["recintos"]:
            if not r["interior"] or not r["grupos"] & COMPLEMENTARIA:
                continue
            aire, exige = luz_y_aire(r)[1], r["util"]["area"] / 20
            estados.append("CUMPLE" if aire + 1e-6 >= exige else "INCUMPLE")
            if estados[-1] == "INCUMPLE":
                lineas.append(detalle(f"{nombre}, {r['nombre']}: {_num(aire)} m² practicables, mínimo {_num(exige)}",
                                      "INCUMPLE", [r["handle"]]))
    return fila("hs3_ventanas", "DB-HS", "HS 3 · Ventilación natural complementaria", "DB-HS 3, 3.1.1 y 4.4",
                peor(estados), valor=f"{len(estados)} locales" if estados else "", limite="1/20 de la superficie útil",
                detalle=lineas, alcance="Cocinas, comedores, dormitorios y salas; una corredera de dos hojas abre la mitad")
