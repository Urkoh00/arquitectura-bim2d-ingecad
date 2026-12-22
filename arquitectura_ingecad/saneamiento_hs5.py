# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: dimensionado de aguas residuales con las tablas 4.1, 4.3 a 4.5 y 4.9 a 4.11 del DB-HS 5.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Tablas de aguas residuales del DB-HS 5, sin modelo ni interfaz.

Sin interpolación: se toma la fila o la columna que queda del lado seguro. Los
pluviales de cubierta están en ``pluviales_hs5``.
"""
from __future__ import annotations

import math

from .pluviales_hs5 import CapacidadFueraDeTabla
from .incidencias_ejecucion import primero

LAVABO, BIDE, DUCHA, BANERA, INODORO, FREGADERO, LAVADERO, LAVAVAJILLAS, LAVADORA = (
    "lavabo", "bidé", "ducha", "bañera", "inodoro", "fregadero", "lavadero", "lavavajillas", "lavadora")
#: tabla 4.1: {aparato: (UD privado, UD público, desagüe privado, desagüe público en mm)}; None: no figura
APARATOS = {LAVABO: (1, 2, 32, 40), BIDE: (2, 3, 32, 40), DUCHA: (2, 3, 40, 50), BANERA: (3, 4, 40, 50),
            INODORO: (4, 5, 100, 100), FREGADERO: (3, 6, 40, 50), LAVADERO: (3, None, 40, None),
            LAVAVAJILLAS: (3, 6, 40, 50), LAVADORA: (3, 6, 40, 50)}
FLUXOMETRO = (8, 10, 100, 100)
#: tabla 4.1, cuartos completos de uso privado: (aparatos, UD con cisterna, UD con fluxómetro)
CUARTOS = ((frozenset((LAVABO, INODORO, DUCHA)), 6, 8), (frozenset((LAVABO, INODORO, BANERA, BIDE)), 7, 8))
PENDIENTES = (1.0, 2.0, 4.0)
#: tabla 4.3: (UD máximas con 1, 2 y 4 %, diámetro)
RAMALES = (((None, 1, 1), 32), ((None, 2, 3), 40), ((None, 6, 8), 50), ((None, 11, 14), 63), ((None, 21, 28), 75),
           ((47, 60, 75), 90), ((123, 151, 181), 110), ((180, 234, 280), 125), ((438, 582, 800), 160),
           ((870, 1150, 1680), 200))
#: tabla 4.4: (UD de la bajante hasta 3 plantas y más, UD de cada ramal hasta 3 plantas y más, diámetro)
BAJANTES = ((10, 25, 6, 6, 50), (19, 38, 11, 9, 63), (27, 53, 21, 13, 75), (135, 280, 70, 53, 90), (360, 740, 181, 134, 110),
            (540, 1100, 280, 200, 125), (1208, 2240, 1120, 400, 160), (2200, 3600, 1680, 600, 200),
            (3800, 5600, 2500, 1000, 250), (6000, 9240, 4320, 1650, 315))
#: tabla 4.5: (UD máximas con 1, 2 y 4 %, diámetro)
COLECTORES = (((None, 20, 25), 50), ((None, 24, 29), 63), ((None, 38, 57), 75), ((96, 130, 160), 90), ((264, 321, 382), 110),
              ((390, 480, 580), 125), ((880, 1056, 1300), 160), ((1600, 1920, 2300), 200), ((2900, 3500, 4200), 250),
              ((5710, 6920, 8290), 315), ((8300, 10000, 12000), 350))
#: tabla 4.9: (m² máximos con 1, 2 y 4 % para 100 mm/h, diámetro)
COLECTORES_PLUVIALES = (((125, 178, 253), 90), ((229, 323, 458), 110), ((310, 440, 620), 125), ((614, 862, 1228), 160),
                        ((1070, 1510, 2140), 200), ((1920, 2710, 3850), 250), ((2016, 4589, 6500), 315))
MIXTO = (250, 90, 0.36)                             # 4.3.2: UD, m² hasta ese número y m² por UD desde él
#: tabla 4.10: {bajante: ((UD, ((diámetro de la columna, longitud efectiva máxima), …)), …)}
VENTILACION = {
    32: (
        (2, ((32, 9),)),
    ),
    40: (
        (8, ((32, 15), (40, 45))),
    ),
    50: (
        (10, ((32, 9), (40, 30))),
        (24, ((32, 7), (40, 14), (50, 40))),
    ),
    63: (
        (19, ((40, 13), (50, 38), (63, 100))),
        (40, ((40, 10), (50, 32), (63, 90))),
    ),
    75: (
        (27, ((40, 10), (50, 25), (63, 68), (65, 130))),
        (54, ((40, 8), (50, 20), (63, 63), (65, 120))),
    ),
    90: (
        (65, ((50, 14), (63, 30), (65, 93), (80, 175))),
        (153, ((50, 12), (63, 26), (65, 58), (80, 145))),
    ),
    110: (
        (180, ((63, 15), (65, 56), (80, 97), (100, 290))),
        (360, ((63, 10), (65, 51), (80, 79), (100, 270))),
        (740, ((63, 8), (65, 48), (80, 73), (100, 220))),
    ),
    125: (
        (300, ((63, 6), (65, 45), (80, 65), (100, 100), (125, 300))),
        (540, ((65, 42), (80, 57), (100, 85), (125, 250))),
        (1100, ((65, 40), (80, 47), (100, 70), (125, 210))),
    ),
    160: (
        (696, ((80, 32), (100, 47), (125, 100), (150, 340))),
        (1048, ((80, 31), (100, 40), (125, 90), (150, 310))),
        (1960, ((80, 25), (100, 34), (125, 60), (150, 220))),
    ),
    200: (
        (1000, ((100, 28), (125, 37), (150, 202), (200, 380))),
        (1400, ((100, 25), (125, 30), (150, 185), (200, 360))),
        (2200, ((100, 19), (125, 22), (150, 157), (200, 330))),
        (3600, ((100, 18), (125, 20), (150, 150), (200, 250))),
    ),
    250: (
        (2500, ((100, 10), (125, 18), (150, 75), (200, 150))),
        (3800, ((125, 16), (150, 40), (200, 105))),
        (5600, ((125, 14), (150, 25), (200, 75))),
    ),
    315: (
        (4450, ((125, 7), (150, 8), (200, 15))),
        (6508, ((125, 6), (150, 7), (200, 12))),
        (9046, ((125, 5), (150, 6), (200, 10))),
    ),
}
#: tabla 4.11: columna de ventilación con uniones en cada planta, según la bajante
VENTILACION_CADA_PLANTA = {40: 32, 50: 32, 63: 40, 75: 40, 90: 50, 110: 63, 125: 75, 160: 90, 200: 110, 250: 125, 315: 160}
DIAMETROS = tuple(f[-1] for f in BAJANTES)


def aparato(tipo, publico, fluxometro=False):
    """(UD, diámetro del desagüe) de la tabla 4.1; None si no figura para ese uso."""
    fila = FLUXOMETRO if tipo == INODORO and fluxometro else APARATOS[tipo]
    ud, desague = fila[1 if publico else 0], fila[3 if publico else 2]
    return None if ud is None else (ud, desague)


def unidades(aparatos, publico, fluxometro=False):
    """UD de un cuarto. En uso privado, un baño o un aseo no pasa de lo que la tabla da al cuarto completo."""
    suma = 0
    for tipo in aparatos:
        # El lavadero solo figura para uso privado; en uso público se toma su valor, que es el único.
        suma += (aparato(tipo, publico, fluxometro) or aparato(tipo, False))[0]
    if not publico and INODORO in aparatos and len(set(aparatos)) == len(aparatos):
        for completo, cisterna, valvula in CUARTOS:
            if set(aparatos) <= completo:
                return min(suma, valvula if fluxometro else cisterna)
    return suma


def columna(pendiente):
    """Índice de la columna tabulada igual o menor que la pendiente (%)."""
    if pendiente < PENDIENTES[0]:
        raise ValueError("La pendiente mínima de las tablas es el 1 %")
    return max(i for i, p in enumerate(PENDIENTES) if p <= pendiente)


def _por_pendiente(tabla, valor, pendiente, que):
    i = columna(pendiente)
    for limites, diametro in tabla:
        if limites[i] is not None and valor <= limites[i]:
            return diametro
    raise CapacidadFueraDeTabla(f"{que}: fuera de tabla")


def ramal(ud, pendiente, minimo=0):
    """Ramal colector (tabla 4.3), no menor que la mayor derivación que recibe."""
    return max(_por_pendiente(RAMALES, ud, pendiente, "Ramal (tabla 4.3)"),
               primero((d for _l, d in RAMALES if d >= minimo), "el valor queda fuera de la tabla"))


def bajante(ud, ud_ramal, plantas, minimo=0):
    """Bajante (tabla 4.4): el mayor de los dos criterios, y no menor que los ramales."""
    alta = plantas > 3
    for fila in BAJANTES:
        if ud <= fila[1 if alta else 0] and ud_ramal <= fila[3 if alta else 2] and fila[4] >= minimo:
            return fila[4]
    raise CapacidadFueraDeTabla("Bajante (tabla 4.4): fuera de tabla; reparta los cuartos entre más bajantes")


def colector(ud, pendiente, minimo=0):
    """Colector horizontal de residuales (tabla 4.5), no menor que las bajantes que recibe."""
    return max(_por_pendiente(COLECTORES, ud, pendiente, "Colector (tabla 4.5)"),
               primero((d for _l, d in COLECTORES if d >= minimo), "el valor queda fuera de la tabla"))


def superficie_equivalente(ud):
    """m² de recogida que equivalen a las UD, para 100 mm/h (4.3.2)."""
    return MIXTO[1] if ud <= MIXTO[0] else MIXTO[2] * ud


def colector_pluvial(superficie, intensidad, pendiente, ud=0, minimo=0):
    """Colector de pluviales o, con ``ud``, mixto (tabla 4.9 y 4.3)."""
    total = (superficie + (superficie_equivalente(ud) if ud else 0.0)) * intensidad / 100.0
    diametro = _por_pendiente(COLECTORES_PLUVIALES, total, pendiente, "Colector (tabla 4.9)")
    # La tabla 4.9 acaba en 315 mm; por encima, el mínimo lo pone la mayor bajante.
    return max(diametro, next((d for _l, d in COLECTORES_PLUVIALES if d >= minimo), minimo))


def columna_de_ventilacion(diametro, ud, longitud, cada_planta=False):
    """Diámetro de la ventilación secundaria (tablas 4.10 y 4.11), al menos la mitad de la bajante."""
    if cada_planta:
        return VENTILACION_CADA_PLANTA[diametro]
    filas = VENTILACION.get(diametro, ())
    fila = next((columnas for hasta, columnas in filas if ud <= hasta), None)
    if fila is not None:
        for ventilacion, largo in fila:
            if longitud <= largo and ventilacion >= diametro / 2:
                return ventilacion
    raise CapacidadFueraDeTabla("Ventilación secundaria (tabla 4.10): fuera de tabla")


def ventilacion_necesaria(plantas, sobredimensionada, ramal_largo):
    """«primaria», «secundaria» o «terciaria» (3.3.3.1 a 3.3.3.3)."""
    if ramal_largo or plantas > 14:
        return "terciaria"
    return "primaria" if plantas < 7 or (plantas < 11 and sobredimensionada) else "secundaria"


def seguro(recta, limite):
    """Compara una distancia en línea recta con un límite de recorrido.

    «CUMPLE» si hasta un recorrido en escuadra cabe (como mucho, √2 veces la
    recta); «INCUMPLE» si ni la recta cabe; «REVISAR» entre los dos."""
    if recta > limite + 1e-6:
        return "INCUMPLE"
    return "CUMPLE" if recta * math.sqrt(2.0) <= limite + 1e-6 else "REVISAR"
