# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: transmitancia de las particiones entre unidades de uso y con zonas comunes (DB-HE 1, 3.2).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-HE 1, apartado 3.2: limitación de descompensaciones (tabla 3.2).

Los muros que separan dos unidades de uso salen del modelo; su U se calcula
con aire interior a los dos lados. Entre plantas, la U del forjado se declara
en HEGLOBAL, porque sus capas no están en el modelo. Sin dependencias de Qt.
"""
from __future__ import annotations

from . import planta_recintos as PR
from .cumplimiento import _num, detalle, fila, peor

ZONAS = ("alfa", "A", "B", "C", "D", "E")
#: U límite (W/m²K) por zona de invierno
MISMO_USO = {"horizontal": (1.90, 1.80, 1.55, 1.35, 1.20, 1.00), "vertical": (1.40, 1.40, 1.20, 1.20, 1.20, 1.00)}
DISTINTO_USO = (1.35, 1.25, 1.10, 0.95, 0.85, 0.70)


def limite(zona, direccion, mismo_uso):
    if zona not in ZONAS:
        raise ValueError("zona de invierno sin fijar")
    return (MISMO_USO[direccion] if mismo_uso else DISTINTO_USO)[ZONAS.index(zona)]


def _entre_plantas(unidades):
    """{(unidad de abajo, unidad de arriba): m²} que se superponen."""
    from .geom import polygon as P

    lista = [(nombre, r) for nombre, u in unidades.items() for r in u["recintos"] if r["interior"]]
    salida = {}
    for a, abajo in lista:
        techo = abajo["base"] + float(abajo["registro"]["height"])
        for b, arriba in lista:
            if a == b or not techo - 0.1 <= arriba["base"] <= techo + 1.0:
                continue
            area = P.overlap_area(abajo["sala"]["pieces"], arriba["sala"]["pieces"])
            if area > 0.05:
                salida[(a, b)] = salida.get((a, b), 0.0) + area
    return salida


def filas(modelo, general, biblioteca, tipo_edificio, manejadores):
    from .he_global import config
    from .he_global_modelo import _u_capas
    from .incendio_si import separaciones

    unidades = PR.unidades(modelo, tipo_edificio)
    comun = dict(clave="he1_particiones", documento="DB-HE",
                 exigencia="HE 1 · Particiones entre unidades de uso y con zonas comunes",
                 articulo="DB-HE 1, 3.2 y tabla 3.2")
    alcance = "Muros entre unidades (UNIDADUSO); entre plantas, la U del forjado declarada en HEGLOBAL"
    if unidades.get("", {}).get("recintos"):
        return [fila(estado="PENDIENTE", alcance=alcance, **comun,
                     detalle=[detalle("Asigne las unidades de uso (UNIDADUSO)", "PENDIENTE")])]
    zona = general.get("zona_cte")
    lineas, estados, peor_caso = [], [], None

    def juzga(texto, u, motivo, tope, handles=()):
        nonlocal peor_caso
        if motivo or tope is None:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{texto}: {motivo or 'zona de invierno sin fijar'}", "PENDIENTE", handles))
            return
        estados.append("CUMPLE" if u <= tope + 1e-9 else "INCUMPLE")
        if peor_caso is None or u / tope > peor_caso[0] / peor_caso[1]:
            peor_caso = (u, tope)
        if estados[-1] == "INCUMPLE":
            lineas.append(detalle(f"{texto}: {_num(u)} frente a {_num(tope)}", "INCUMPLE", handles))

    def tope(direccion, a, b):
        mismo = unidades[a]["tipo"] == unidades[b]["tipo"] and unidades[a]["tipo"] != "otro"
        return limite(zona, direccion, mismo) if zona in ZONAS else None

    for (a, b), muros in sorted(separaciones(modelo, unidades).items()):
        if unidades[a]["tipo"] == unidades[b]["tipo"] == "comun":
            continue
        for ident in muros:
            registro = modelo["muros"][ident]
            u, motivo = _u_capas(registro.get("layers") or [], "medianera", zona, biblioteca)
            juzga(f"Entre {a} y {b}, {registro.get('type_name') or registro.get('name') or 'muro'} ({ident[:6]})",
                  u, motivo, tope("vertical", a, b), [manejadores.get(ident)])
    forjado = config(general)["u_forjado_unidades"]
    for (a, b), area in sorted(_entre_plantas(unidades).items()):
        if unidades[a]["tipo"] == unidades[b]["tipo"] == "comun":
            continue
        juzga(f"Forjado entre {a} y {b} ({_num(area, 1)} m²)", forjado,
              "" if forjado is not None else "declare la U del forjado entre unidades (HEGLOBAL)", tope("horizontal", a, b))
    return [fila(estado=peor(estados), valor=_num(peor_caso[0]) if peor_caso else "",
                 limite=_num(peor_caso[1]) if peor_caso else "", detalle=lineas,
                 alcance=alcance if estados else "No hay unidades de uso distintas en contacto", **comun)]
