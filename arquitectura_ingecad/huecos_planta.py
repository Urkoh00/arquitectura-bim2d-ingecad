# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: suelo que no computa en la superficie útil: la escalera y los huecos del forjado.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Escaleras y huecos de forjado dentro de los recintos, sin interfaz.

Decreto 10/2019 de Extremadura, art. 2.3.a.4: se descuenta la superficie que
ocupa la escalera interior, del primer al último peldaño. Es toda su
proyección, aunque debajo quede suelo libre:

- en la planta de arranque, tramos y mesetas intermedias;
- en la planta de llegada, el mismo hueco. El desembarco queda fuera de la
  huella de la escalera y sí computa.

Los huecos dibujados en el forjado que pisa el recinto se descuentan también:
no hay suelo. Escalera y hueco se restan juntos, sin contar dos veces.
"""
from __future__ import annotations
from .indice_orden import entidades as entidades_de_orden

from .incidencias_ejecucion import registrar

#: diferencia de cota admitida entre el suelo del recinto y la escalera o el forjado (m)
TOL_COTA = 0.30


def leer(dibujo):
    """[{'id', 'cotas', 'contornos'}] de las escaleras, los ascensores y los huecos de forjado."""
    from . import ascensores, escaleras
    from .architectural import metadata
    from .slabs import read

    salida = []
    for entidad in entidades_de_orden(dibujo):
        datos = metadata(entidad) or {}
        try:
            if datos.get("kind") == escaleras.KIND:
                datos = escaleras.leer(entidad)
                salida.append({"id": datos["id"],
                               "cotas": [datos["base"], datos["base"] + datos["rise"]],
                               "contornos": [[list(p) for p in c] for c in escaleras.huella_planta(datos)]})
            elif datos.get("kind") == ascensores.KIND:
                datos = ascensores.leer(entidad)
                salida.append({"id": datos["id"], "cotas": ascensores.paradas_del_dibujo(dibujo, datos),
                               "contornos": [[list(p) for p in c] for c in ascensores.huella_planta(datos)]})
            elif datos.get("kind") == "slab":
                datos = read(entidad)
                if datos["holes"]:
                    salida.append({"id": datos["id"],
                                   "cotas": [float(datos["base"]) + float(datos["thickness"])],
                                   "contornos": [[list(p) for p in h] for h in datos["holes"]]})
        except ValueError as error:          # ARQVALIDAR ya señala el elemento
            registrar("huecos_planta.leer", error, identificador=datos.get("id"))
    return salida


def en_recinto(registro, sala, huecos):
    """Contornos de ``huecos`` que pisan el recinto, en la forma que usa ``cabinets``."""
    from .geom import polygon as P

    cota = float(registro.get("base", 0.0))
    return [(contorno, cota, cota, hueco["id"])
            for hueco in huecos if any(abs(cota - c) <= TOL_COTA for c in hueco["cotas"])
            for contorno in hueco["contornos"]
            if P.overlap_area(sala["pieces"], P.convex_parts(contorno)) > 1e-9]


def descontar(registro, sala, huecos):
    """(recinto sin escalera ni huecos, m² descontados)."""
    from .cabinets import useful_room

    dentro = en_recinto(registro, sala, huecos) if huecos else []
    if not dentro:
        return sala, 0.0
    libre = useful_room(sala, dentro)
    return libre, sala["area"] - libre["area"]
