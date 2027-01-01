# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: API de las primitivas compartidas; su implementación vive en la capa pura.
from .geom.vistas_quebrada import (
    CLAVE,
    leer,
    mostrar,
    validar,
    tramos,
    vertices,
    en_planta,
    Trazo,
    agarres,
    mover_agarre,
)

__all__ = ['CLAVE', 'leer', 'mostrar', 'validar', 'tramos', 'vertices', 'en_planta', 'Trazo', 'agarres', 'mover_agarre']
