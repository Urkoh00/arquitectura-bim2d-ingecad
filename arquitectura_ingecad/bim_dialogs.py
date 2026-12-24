# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: bim dialogs; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

import math
from .incidencias_ejecucion import ERRORES_ORDEN, primero
from .fichas_controles import (padre_dialogo as _parent)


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
    padre_dialogo as _parent,
    controles_qt as _widgets,
    campo_longitud as _spin,
    selector as _choice,
    crear_dialogo as _dialog,
    tipos_de_contexto as _types_of,
    tabla_capas as _layers_table,
    leer_capas as _read_layers,
    ocultar_identificacion_bim as _ocultar_identificacion_bim,
    nivel_carpinteria as _nivel_carpinteria,
    campo_entero as _int_spin,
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
    grupos_usos as _grupos_usos,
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
    papeles_carpinteria as _papeles_carpinteria,
    MATERIAL_COLORS,
    material_color as _material_color,
    carpentry_preview,
)

from .fichas_carpinteria_lectura import (
    elegir_carpinteria as _carpinteria_elegir,
    leer_doble_carpinteria as _carpinteria_leer_doble,
    poner_doble_carpinteria as _carpinteria_poner_doble,
    leer_sombras_carpinteria as _carpinteria_leer_sombras,
    poner_sombras_carpinteria as _carpinteria_poner_sombras,
    material_carpinteria as _carpinteria_material,
    mostrar_carpinteria as _carpinteria_mostrar,
    llenar_aperturas_carpinteria as _carpinteria_llenar_aperturas,
    evaluar_carpinteria as _carpinteria_evaluar,
    problemas_carpinteria as _carpinteria_problemas,
    invalidar_carpinteria as _carpinteria_invalidar,
    actualizar_carpinteria as _carpinteria_actualizar,
    especificacion_muestra_carpinteria as _carpinteria_especificacion_muestra,
    aplicar_medida_carpinteria as _carpinteria_aplicar_medida,
    leer_carpinteria as _carpinteria_leer,
    proteccion_cambia_carpinteria as _carpinteria_proteccion_cambia,
    cambiar_clase_carpinteria as _carpinteria_cambiar_clase,
    cambiar_referencia_carpinteria as _carpinteria_cambiar_referencia,
    elegir_tipo_carpinteria as _carpinteria_elegir_tipo,
    aceptar_carpinteria as _carpinteria_aceptar,
    resultado_carpinteria as _carpinteria_resultado,
)

from .fichas_carpinteria_campos import (
    campos_sombras_carpinteria as _carpinteria_campos_sombras,
    campos_medidas_carpinteria as _carpinteria_campos_medidas,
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

padre_dialogo = _parent

controles_qt = _widgets

campo_longitud = _spin

selector = _choice

crear_dialogo = _dialog

tipos_de_contexto = _types_of

tabla_capas = _layers_table

leer_capas = _read_layers

ocultar_identificacion_bim = _ocultar_identificacion_bim

nivel_carpinteria = _nivel_carpinteria

campo_entero = _int_spin

grupos_usos = _grupos_usos

papeles_carpinteria = _papeles_carpinteria

material_color = _material_color

elegir_carpinteria = _carpinteria_elegir

leer_doble_carpinteria = _carpinteria_leer_doble

poner_doble_carpinteria = _carpinteria_poner_doble

leer_sombras_carpinteria = _carpinteria_leer_sombras

poner_sombras_carpinteria = _carpinteria_poner_sombras

material_carpinteria = _carpinteria_material

mostrar_carpinteria = _carpinteria_mostrar

llenar_aperturas_carpinteria = _carpinteria_llenar_aperturas

evaluar_carpinteria = _carpinteria_evaluar

problemas_carpinteria = _carpinteria_problemas

invalidar_carpinteria = _carpinteria_invalidar

actualizar_carpinteria = _carpinteria_actualizar

especificacion_muestra_carpinteria = _carpinteria_especificacion_muestra

aplicar_medida_carpinteria = _carpinteria_aplicar_medida

leer_carpinteria = _carpinteria_leer

proteccion_cambia_carpinteria = _carpinteria_proteccion_cambia

cambiar_clase_carpinteria = _carpinteria_cambiar_clase

cambiar_referencia_carpinteria = _carpinteria_cambiar_referencia

elegir_tipo_carpinteria = _carpinteria_elegir_tipo

aceptar_carpinteria = _carpinteria_aceptar

resultado_carpinteria = _carpinteria_resultado

campos_sombras_carpinteria = _carpinteria_campos_sombras

campos_medidas_carpinteria = _carpinteria_campos_medidas
