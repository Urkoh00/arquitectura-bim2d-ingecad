# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: API de las primitivas compartidas; su implementación vive en la capa pura.
from .geom.secciones_pilar import (
    SHAPES,
    local_size,
    local_footprint,
    column_geometry,
    column_points,
    anchor_offset,
    center_from_anchor,
    parse_section,
)

__all__ = ['SHAPES', 'local_size', 'local_footprint', 'column_geometry', 'column_points', 'anchor_offset', 'center_from_anchor', 'parse_section']
