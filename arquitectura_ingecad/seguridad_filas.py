# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: reúne las filas del panel de suelos, vidrios, plazas accesibles, recarga, rayo y aguas residuales.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Prepara una vez lo que comparten esas comprobaciones: unidades, usos y cota de acceso. Sin interfaz."""
from __future__ import annotations


def filas(dibujo, modelo, valores, datos, manejadores):
    from . import aparcamiento_cte, rayo_sua8, saneamiento_cte, seguridad_sua
    from . import planta_recintos as PR
    from .incendio_instalaciones import uso_por_unidad
    from .incendio_si import _escaleras
    from .levels import load, nivel_de_referencia

    unidades = PR.unidades(modelo, valores["usos"]["tipo_edificio_cee"])
    cota = float(nivel_de_referencia(load(dibujo)["levels"])["elevation"])
    de_unidad, principal = uso_por_unidad(unidades, valores["usos"].get("uso_dbsi", ""))
    return [seguridad_sua.suelos(modelo, unidades, de_unidad, _escaleras(dibujo)),
            seguridad_sua.vidrios(modelo, valores, cota, manejadores),
            rayo_sua8.filas(dibujo, modelo, [u for u in de_unidad.values() if u], cota, datos["rayo"]),
            *aparcamiento_cte.filas(modelo, unidades, de_unidad, principal, valores["general"], datos["aparcamiento"]),
            *saneamiento_cte.filas(dibujo, modelo, unidades, datos["saneamiento"])]
