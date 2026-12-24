# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: bim dialogs; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

import math
from .incidencias_ejecucion import ERRORES_ORDEN, primero
from .fichas_controles import (_parent)


def available(ctx):
    """True only for a real Qt application, never for a headless test harness."""
    if getattr(ctx, "sin_dialogos", False):
        return False
    try:
        from PySide6.QtWidgets import QApplication

        return QApplication.instance() is not None and _parent(ctx) is not None
    except ImportError:
        return False

from .fichas_controles import (
    ARMARIO,
    _parent,
    _widgets,
    _spin,
    _choice,
    _dialog,
    _types_of,
    _layers_table,
    _read_layers,
    _ocultar_identificacion_bim,
    _nivel_carpinteria,
    _int_spin,
)

from .fichas_muros import (
    wall_form,
    wall_properties,
    wall_types_form,
    wall_types_dialog,
    parallel_walls_form,
    parallel_walls_dialog,
)

from .fichas_proyecto import (
    USOS_DBSI,
    CEE_NAMES,
    _grupos_usos,
    usos_form,
    usos_dialog,
    architectural_defaults_dialog,
    read_defaults_dialog,
    proyecto_form,
    proyecto_dialog,
)

from .fichas_hueco_simple import (
    opening_properties,
)

from .fichas_pilares import (
    ANCHORS,
    anchor_picker,
    column_form,
    column_properties,
)

from .fichas_carpinteria_vista import (
    CARPENTRY_MATERIALS,
    PREVIEW_COLORS,
    PREVIEW_PARTS,
    _papeles_carpinteria,
    MATERIAL_COLORS,
    _material_color,
    carpentry_preview,
)

from .fichas_carpinteria_lectura import (
    _carpinteria_elegir,
    _carpinteria_leer_doble,
    _carpinteria_poner_doble,
    _carpinteria_leer_sombras,
    _carpinteria_poner_sombras,
    _carpinteria_material,
    _carpinteria_mostrar,
    _carpinteria_llenar_aperturas,
    _carpinteria_evaluar,
    _carpinteria_problemas,
    _carpinteria_invalidar,
    _carpinteria_actualizar,
    _carpinteria_especificacion_muestra,
    _carpinteria_aplicar_medida,
    _carpinteria_leer,
    _carpinteria_proteccion_cambia,
    _carpinteria_cambiar_clase,
    _carpinteria_cambiar_referencia,
    _carpinteria_elegir_tipo,
    _carpinteria_aceptar,
    _carpinteria_resultado,
)

from .fichas_carpinteria_campos import (
    _carpinteria_campos_sombras,
    _carpinteria_campos_medidas,
)

from .fichas_carpinteria import (
    carpentry_form,
    carpentry_properties,
)

from .fichas_recintos import (
    ROOM_USES,
    space_form,
    space_properties,
    problems_form,
    problems_dialog,
)

from .validacion_muros import (
    MAX_PARALELOS,
    validar_muros_paralelos,
)

__all__ = ['ARMARIO', '_parent', '_widgets', '_spin', '_choice', '_dialog', '_types_of', '_layers_table', '_read_layers', '_ocultar_identificacion_bim', '_nivel_carpinteria', 'wall_form', 'wall_properties', 'wall_types_form', 'wall_types_dialog', 'USOS_DBSI', 'CEE_NAMES', '_grupos_usos', 'usos_form', 'usos_dialog', 'opening_properties', 'available', 'ANCHORS', 'anchor_picker', 'column_form', 'column_properties', 'architectural_defaults_dialog', 'read_defaults_dialog', '_int_spin', 'CARPENTRY_MATERIALS', 'PREVIEW_COLORS', 'PREVIEW_PARTS', '_papeles_carpinteria', 'MATERIAL_COLORS', '_material_color', 'carpentry_preview', '_carpinteria_elegir', '_carpinteria_leer_doble', '_carpinteria_poner_doble', '_carpinteria_leer_sombras', '_carpinteria_poner_sombras', '_carpinteria_material', '_carpinteria_mostrar', '_carpinteria_llenar_aperturas', '_carpinteria_evaluar', '_carpinteria_problemas', '_carpinteria_invalidar', '_carpinteria_actualizar', '_carpinteria_especificacion_muestra', '_carpinteria_aplicar_medida', '_carpinteria_leer', '_carpinteria_proteccion_cambia', '_carpinteria_cambiar_clase', '_carpinteria_cambiar_referencia', '_carpinteria_elegir_tipo', '_carpinteria_aceptar', '_carpinteria_resultado', '_carpinteria_campos_sombras', '_carpinteria_campos_medidas', 'carpentry_form', 'carpentry_properties', 'ROOM_USES', 'space_form', 'space_properties', 'problems_form', 'problems_dialog', 'MAX_PARALELOS', 'validar_muros_paralelos', 'parallel_walls_form', 'parallel_walls_dialog', 'proyecto_form', 'proyecto_dialog']
