# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: salidas de representación de la cubierta derivadas del modelo resuelto
#   (cuadro de superficies real/proyectada, flechas de pendiente con %, cotas de
#   cumbrera y nombres de faldón). No recalcula geometría: lee la solución del
#   motor (`cubiertas`) y nunca usa round() para identificar faldones.
import math

from . import cubiertas as C

D = C.D


def _factor_inclinacion(plano):
    """√(1+|gradiente|²): pasa de superficie proyectada a superficie real."""
    return math.sqrt(1.0 + math.fsum(v * v for v in plano["gradient"]))


def _pendiente_pct(plano):
    gx, gy = plano["gradient"]
    return math.hypot(gx, gy) * 100.0


def _facetas(modelo):
    C.validar_solucion(modelo)
    return modelo["solution"]["facets"]


def nombrar_faldones(modelo):
    """Nombre estable ``F1, F2…`` por faldón, en el orden determinista de la
    solución. La clave es el ``id`` del faldón, no su geometría redondeada."""
    return {faceta["id"]: f"F{indice}"
            for indice, faceta in enumerate(_facetas(modelo), start=1)}


def cuadro_superficies(modelo):
    """Cuadro de superficies por faldón (real inclinada y proyectada en planta)
    con sus totales. Reutiliza el factor de inclinación de ``medir``."""
    nombres = nombrar_faldones(modelo)
    filas = []
    for faceta in _facetas(modelo):
        plano = faceta["plane"]
        factor = _factor_inclinacion(plano)
        proyectada = math.fsum(D.area(pieza)
                               for pieza in D.celdas(faceta["outer"], faceta["holes"]))
        filas.append({
            "nombre": nombres[faceta["id"]],
            "faldon_id": faceta["id"],
            "area_proyectada": proyectada,
            "area_real": proyectada * factor,
            "pendiente_pct": _pendiente_pct(plano),
        })
    return {
        "faldones": filas,
        "total_proyectada": math.fsum(f["area_proyectada"] for f in filas),
        "total_real": math.fsum(f["area_real"] for f in filas),
    }


def flechas_pendiente(modelo):
    """Una flecha por faldón en la dirección de **máxima pendiente descendente**
    (hacia el alero), con el porcentaje de pendiente. Un paño horizontal no da
    flecha (dirección nula)."""
    nombres = nombrar_faldones(modelo)
    flechas = []
    for faceta in _facetas(modelo):
        base = C.base_local(faceta)
        subida = base["eje_d"]
        if math.hypot(subida[0], subida[1]) <= C.TOLERANCIA:
            continue  # faldón horizontal: sin dirección de pendiente
        flechas.append({
            "nombre": nombres[faceta["id"]],
            "faldon_id": faceta["id"],
            "origen": base["origen"],
            "direccion": [-subida[0], -subida[1]],  # descendente
            "pendiente_pct": _pendiente_pct(faceta["plane"]),
        })
    return flechas


def cotas_cumbrera(modelo, roles=("cumbrera",)):
    """Cota de las aristas de cumbrera (por defecto) u otros roles pedidos. La
    cota sale del plano del faldón incidente, no se inventa."""
    planos = {faceta["id"]: faceta["plane"] for faceta in _facetas(modelo)}
    cotas = []
    for arista in C.clasificar_aristas(modelo):
        if arista["rol"] not in roles:
            continue
        faldon = arista["facet_ids"][0]
        plano = planos[faldon]
        cota_a = C.cota(plano, arista["a"][:2])
        cota_b = C.cota(plano, arista["b"][:2])
        cotas.append({
            "rol": arista["rol"],
            "a": arista["a"],
            "b": arista["b"],
            "cota": cota_a,
            "cota_b": cota_b,
        })
    return cotas
