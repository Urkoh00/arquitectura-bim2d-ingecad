# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: plazas de aparcamiento accesibles (DB-SUA 9, 1.2.3) y recarga de vehículos eléctricos (DB-HE 6).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Dotaciones del aparcamiento, sin interfaz.

El uso, la superficie y las viviendas accesibles salen del modelo. El número de
plazas y lo previsto en cada una se declaran en DATOSCTE.
"""
from __future__ import annotations

import math

from .cumplimiento import cantidad_comprobada as _cuantos, numero_comprobado as _num, detalle, fila, peor
from .incendio_instalaciones import COMERCIAL, GARAJE, HOTEL, PUBLICO, VIVIENDA

USOS = (("Sin declarar", ""), ("Las viviendas del edificio", "vivienda"), ("Alojamientos (residencial público)", "alojamiento"),
        ("Comercial, pública concurrencia o aparcamiento de uso público", "publico"), ("Otro uso", "otro"))
DEFECTOS = {"plazas": None, "uso": "", "accesibles": None, "reservadas": None, "alojamientos": None,
            "conduccion": None, "estaciones": None, "estado_titular": False}
ENTEROS = ("plazas", "accesibles", "reservadas", "alojamientos", "conduccion", "estaciones")

#: tabla 1.1 de SUA 9: alojamientos hasta los que vale cada número de accesibles
ALOJAMIENTOS_DESDE = 5
ALOJAMIENTOS = ((50, 1), (100, 2), (150, 4), (200, 6), (250, 8))
ALOJAMIENTOS_MAS = 50                                    # uno más por cada 50 o fracción a partir de 250
SUPERFICIE = 100.0                                       # 1.2.3.2
PUBLICAS, OTRAS, OTRAS_HASTA, OTRAS_MAS = 33, 50, 200, 100
#: HE 6: plazas con las que se excluyen los otros usos, parte con conducción, plazas por estación (general, Estado)
EXCLUIDAS, CONDUCCION, ESTACION, ACCESIBLES_ESTACION = 10, 0.20, (40, 20), 5


def alojamientos_accesibles(total):
    if total < ALOJAMIENTOS_DESDE:
        return 0
    for hasta, cuantos in ALOJAMIENTOS:
        if total <= hasta:
            return cuantos
    return ALOJAMIENTOS[-1][1] + math.ceil((total - ALOJAMIENTOS[-1][0]) / ALOJAMIENTOS_MAS)


def plazas_accesibles(uso, plazas, *, viviendas=0, alojamientos=0, reservadas=0):
    """Plazas accesibles mínimas de un aparcamiento (SUA 9, 1.2.3)."""
    if uso == "vivienda":
        return viviendas
    if uso == "alojamiento":
        pide = alojamientos_accesibles(alojamientos)
    elif uso == "publico":
        pide = math.ceil(plazas / PUBLICAS)
    else:
        pide = math.ceil(min(plazas, OTRAS_HASTA) / OTRAS) + max(0, math.ceil((plazas - OTRAS_HASTA) / OTRAS_MAS))
    return max(pide, reservadas)


def recarga(residencial, plazas, accesibles=0, estado=False):
    """(plazas con conducción de cables, estaciones de recarga) mínimas, o None si está excluido (HE 6)."""
    if residencial:
        return plazas, 0
    if plazas <= EXCLUIDAS:
        return None
    # 20 % «al menos»: se redondea hacia arriba con enteros, sin error de coma flotante.
    return math.ceil(plazas / round(1 / CONDUCCION)), max(math.ceil(plazas / ESTACION[1 if estado else 0]),
                                                           accesibles // ACCESIBLES_ESTACION)


def uso_deducido(de_unidad, principal):
    """Uso al que sirve el aparcamiento si el edificio tiene uno solo; con varios hay que declararlo."""
    usos = {u for u in de_unidad.values() if u != GARAJE}
    if None in usos or len(usos) > 1 or not (usos or principal):
        return ""
    uso = next(iter(usos), principal)
    return {VIVIENDA: "vivienda", HOTEL: "alojamiento", COMERCIAL: "publico", PUBLICO: "publico", GARAJE: "publico"}.get(
        uso, "otro")


def filas(modelo, unidades, de_unidad, principal, general, datos):
    """Las filas de SUA 9 (plazas) y HE 6."""
    uno = ("sua9_plazas", "DB-SUA", "SUA 9 · Plazas de aparcamiento accesibles", "DB-SUA 9, 1.2.3")
    dos = ("he6", "DB-HE", "HE 6 · Recarga de vehículos eléctricos", "DB-HE 6, 3")
    garaje = [r for r in modelo["recintos"] if r["interior"] and "garaje" in r["grupos"]]
    plazas = datos["plazas"]
    if plazas is None and not garaje:
        nota = "No hay garaje en el modelo. Si el edificio tiene aparcamiento exterior, declare sus plazas en DATOSCTE"
        return [fila(*uno, "NO APLICA", alcance=nota), fila(*dos, "NO APLICA", alcance=nota)]
    if plazas == 0 and not garaje:
        return [fila(*f, "NO APLICA", valor="sin aparcamiento") for f in (uno, dos)]
    faltan = []
    uso = datos["uso"] or uso_deducido(de_unidad, principal)
    if not plazas:
        faltan.append("Declare el número de plazas en DATOSCTE" + (": el modelo tiene un garaje" if plazas == 0 else ""))
    if not uso:
        faltan.append("El edificio tiene varios usos, o falta alguno: diga en DATOSCTE a cuál sirve el aparcamiento")
    if faltan:
        lineas = [detalle(t, "PENDIENTE", [r["handle"] for r in garaje]) for t in faltan]
        return [fila(*uno, "PENDIENTE", detalle=lineas), fila(*dos, "PENDIENTE", detalle=lineas)]
    return [_accesibles(uno, unidades, uso, plazas, garaje, datos), _recarga(dos, uso, plazas, general, datos)]


def _contraste(nombre, declarado, pide, unidad=("plaza", "plazas")):
    """Línea que compara un número declarado con el exigido."""
    if pide == 0:
        return detalle(f"{nombre}: no se exige ninguna", "CUMPLE")
    if declarado is None:
        return detalle(f"{nombre}: sin declarar; exige {_cuantos(pide, *unidad)}", "PENDIENTE")
    return detalle(f"{nombre}: {declarado}; exige {_cuantos(pide, *unidad)}", "CUMPLE" if declarado >= pide else "INCUMPLE")


def _accesibles(comun, unidades, uso, plazas, garaje, datos):
    alcance = ("Solo el número. Cada plaza accesible necesita además 1,20 m al lado si va en batería, o 3,00 m detrás si va en "
               "línea, y un itinerario accesible")
    valor = _cuantos(plazas, "plaza", "plazas")
    if uso == "vivienda":
        viviendas = sum(1 for u in unidades.values() if u["tipo"] == "vivienda" and u["accesible"])
        if not viviendas:
            return fila(*comun, "NO APLICA", valor=valor, alcance="Una por vivienda accesible, y ninguna está marcada como "
                        "accesible en UNIDADUSO. Cuántas debe haber lo fija la reglamentación autonómica")
        linea = _contraste("Plazas accesibles", datos["accesibles"], viviendas)
        return fila(*comun, linea["estado"], valor=valor, limite=f"al menos {viviendas}", detalle=[linea],
                    alcance="Una por vivienda accesible. " + alcance)
    area = sum(r["sala"]["area"] for r in garaje)
    if garaje and area <= SUPERFICIE * 0.90 and not datos["reservadas"]:
        return fila(*comun, "NO APLICA", valor=valor, limite="más de 100 m² construidos",
                    alcance=f"Garaje de {_num(area)} m² entre muros")
    if uso == "alojamiento" and datos["alojamientos"] is None:
        return fila(*comun, "PENDIENTE", valor=valor, detalle=[detalle("Declare el número de alojamientos", "PENDIENTE")],
                    alcance=alcance)
    pide = plazas_accesibles(uso, plazas, alojamientos=datos["alojamientos"] or 0, reservadas=datos["reservadas"] or 0)
    linea = _contraste("Plazas accesibles", datos["accesibles"], pide)
    return fila(*comun, linea["estado"], valor=valor, limite=f"al menos {pide}", detalle=[linea],
                alcance=alcance + (". Superficie del aparcamiento próxima a 100 m²: compruebe la construida"
                                   if garaje and area <= SUPERFICIE else ""))


def _recarga(comun, uso, plazas, general, datos):
    alcance = ("Plazas y estaciones previstas. La instalación se rige por la ITC-BT-52")
    existente = general["he_global"].get("intervencion", "nueva") != "nueva"
    pide = recarga(uso == "vivienda", plazas, datos["accesibles"] or 0, datos["estado_titular"])
    valor = _cuantos(plazas, "plaza", "plazas")
    if pide is None:
        return fila(*comun, "NO APLICA", valor=valor, limite="más de 10 plazas", alcance="Excluido por el apartado 1.2.a")
    lineas = [_contraste("Plazas con conducción de cables", datos["conduccion"], pide[0])]
    if pide[1]:
        lineas.append(_contraste("Estaciones de recarga", datos["estaciones"], pide[1], ("estación", "estaciones")))
        if datos["accesibles"] is None:
            lineas.append(detalle("Faltan las plazas accesibles: cada 5 piden una estación", "PENDIENTE"))
    estado = peor([d["estado"] for d in lineas])
    if existente and estado == "INCUMPLE":
        estado = "REVISAR"
        lineas.append(detalle("En un edificio existente solo se exige si la obra alcanza los supuestos del apartado 1.1.b, y "
                              "con 20 plazas o menos o en viviendas hay un límite de coste del 7 %", "REVISAR"))
    return fila(*comun, estado, valor=valor, limite=f"{_cuantos(pide[0], 'plaza', 'plazas')} con conducción"
                + (f" y {_cuantos(pide[1], 'estación', 'estaciones')}" if pide[1] else ""), detalle=lineas, alcance=alcance)
