# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: reúne las filas del panel de suelos, vidrios, plazas accesibles, recarga, rayo, aguas residuales, iluminación, agua caliente y fotovoltaica.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Prepara una vez lo que comparten esas comprobaciones: unidades, usos y cota de acceso. Sin interfaz."""
from __future__ import annotations


def filas(dibujo, modelo, valores, datos, manejadores, *, datos_calculo=None):
    from . import (
        acs_he4,
        aparcamiento_cte,
        fotovoltaica_he5,
        iluminacion_he3,
        rayo_sua8,
        saneamiento_cte,
        seguridad_sua,
    )
    from . import planta_recintos as PR
    from .habitabilidad import RESIDENCIAL
    from .incendio_instalaciones import uso_por_unidad
    from .incendio_si import escaleras_del_modelo as _escaleras
    from .levels import load, nivel_de_referencia

    unidades = PR.unidades(modelo, valores["usos"]["tipo_edificio_cee"])
    cota = float(nivel_de_referencia(load(dibujo)["levels"])["elevation"])
    de_unidad, principal = uso_por_unidad(unidades, valores["usos"].get("uso_dbsi", ""))
    general, residencial = valores["general"], valores["usos"]["tipo_edificio_cee"] in RESIDENCIAL
    return [seguridad_sua.suelos(modelo, unidades, de_unidad, _escaleras(dibujo)),
            seguridad_sua.vidrios(modelo, valores, cota, manejadores),
            rayo_sua8.filas(dibujo, modelo, [u for u in de_unidad.values() if u], cota, datos["rayo"]),
            *aparcamiento_cte.filas(modelo, unidades, de_unidad, principal, valores["general"], datos["aparcamiento"]),
            *saneamiento_cte.filas(dibujo, modelo, unidades, datos["saneamiento"]),
            *iluminacion_he3.filas(modelo, unidades, general, residencial),
            acs_he4.filas(modelo, unidades, general, datos["acs"], residencial, datos_calculo=datos_calculo),
            fotovoltaica_he5.filas(dibujo, modelo, unidades, general, datos["fotovoltaica"], residencial)]
