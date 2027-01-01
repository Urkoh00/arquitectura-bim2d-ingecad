# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: transmitancia de las particiones entre unidades de uso y con zonas comunes (DB-HE 1, 3.2).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-HE 1, apartado 3.2: limitación de descompensaciones (tabla 3.2).

Los muros que separan dos unidades de uso salen del modelo; su U se calcula
con aire interior a los dos lados. Entre plantas se usa la de cada forjado, por
las capas de su tipología, con el flujo ascendente, que es el desfavorable. La
declarada en HEGLOBAL solo suple a los forjados sin capas. Sin Qt.
"""
from __future__ import annotations

from . import planta_recintos as PR
from .cumplimiento import numero_comprobado as _num, detalle, fila, peor

ZONAS = ("alfa", "A", "B", "C", "D", "E")
#: U límite (W/m²K) por zona de invierno
MISMO_USO = {"horizontal": (1.90, 1.80, 1.55, 1.35, 1.20, 1.00), "vertical": (1.40, 1.40, 1.20, 1.20, 1.20, 1.00)}
#: resistencia superficial interior con flujo ascendente (m²K/W), a los dos lados
RSI_ASCENDENTE = 0.10
DISTINTO_USO = (1.35, 1.25, 1.10, 0.95, 0.85, 0.70)


def limite(zona, direccion, mismo_uso):
    if zona not in ZONAS:
        raise ValueError("zona de invierno sin fijar")
    return (MISMO_USO[direccion] if mismo_uso else DISTINTO_USO)[ZONAS.index(zona)]


def _entre_plantas(modelo, unidades):
    """{(unidad de abajo, unidad de arriba): {id de forjado o "": [forjado, m²]}}."""
    de = {r["id"]: nombre for nombre, u in unidades.items() for r in u["recintos"]}
    salida = {}
    for abajo, encima, forjado, area in PR.superpuestos(modelo):
        a, b = de[abajo["id"]], de[encima["id"]]
        if a == b:
            continue
        celda = salida.setdefault((a, b), {}).setdefault(forjado["registro"]["id"] if forjado else "", [forjado, 0.0])
        celda[1] += area
    return salida


def u_forjado(registro, biblioteca):
    """(U, motivo) de un forjado entre dos espacios interiores, por sus capas (DA DB-HE/1, flujo ascendente)."""
    from .biblioteca_termica import resistencia_capa, resolver_capas

    if registro is None:
        return None, "no hay forjado dibujado: dibújelo con FORJADO o declare la U en HEGLOBAL"
    if not registro.get("layers"):
        return None, "sin composición por capas: elija su tipología (TIPOLOGIAS) o declare la U en HEGLOBAL"
    if biblioteca is None:
        return None, "biblioteca térmica no instalada"
    capas, motivo = resolver_capas(biblioteca, registro["layers"])
    if motivo:
        return None, motivo
    try:
        resistencia = sum(resistencia_capa(biblioteca, material, float(espesor)) for espesor, material in capas)
    except (KeyError, ValueError) as error:
        return None, str(error).strip("'")
    return 1.0 / (2 * RSI_ASCENDENTE + resistencia), ""


def filas(modelo, general, biblioteca, tipo_edificio, manejadores):
    from .he_global import config
    from .he_global_modelo import transmitancia_capas as _u_capas
    from .incendio_si import separaciones

    unidades = PR.unidades(modelo, tipo_edificio)
    comun = dict(clave="he1_particiones", documento="DB-HE",
                 exigencia="HE 1 · Particiones entre unidades de uso y con zonas comunes",
                 articulo="DB-HE 1, 3.2 y tabla 3.2")
    alcance = ("Muros entre unidades (UNIDADUSO) y forjados entre plantas, por las capas de su tipología; sin capas, "
               "la U declarada en HEGLOBAL")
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
    declarada = config(general)["u_forjado_unidades"]
    calculadas = {}
    for (a, b), forjados in sorted(_entre_plantas(modelo, unidades).items()):
        if unidades[a]["tipo"] == unidades[b]["tipo"] == "comun":
            continue
        for ident, (forjado, area) in forjados.items():
            if ident not in calculadas:
                calculadas[ident] = u_forjado(forjado["registro"] if forjado else None, biblioteca)
            u, motivo = calculadas[ident]
            nombre = (forjado["registro"].get("type_name") or forjado["registro"].get("name")) if forjado else "sin dibujar"
            if u is None and declarada is not None:
                u, motivo, nombre = declarada, "", f"{nombre}, U declarada en HEGLOBAL"
            juzga(f"Forjado entre {a} y {b} ({nombre}, {_num(area, 1)} m²)", u, motivo, tope("horizontal", a, b),
                  [forjado["handle"]] if forjado else ())
    return [fila(estado=peor(estados), valor=_num(peor_caso[0]) if peor_caso else "",
                 limite=_num(peor_caso[1]) if peor_caso else "", detalle=lineas,
                 alcance=alcance if estados else "No hay unidades de uso distintas en contacto", **comun)]
