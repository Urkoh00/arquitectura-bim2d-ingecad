# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Registro del plugin en IngeCAD: órdenes, menú, barra y capas estándar. Contiene además las
#   herramientas heredadas mediante legacy_tools (menú «Herramientas antiguas»). Guía:
#   docs/GUIA_DEL_CODIGO.md.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
# -*- coding: utf-8 -*-
"""
ARQBIM-CTEX — plugin de dibujo arquitectónico para IngeCAD
Origen: versión 0.9 (ampliada desde la 1.0 con identidad BIM)

Comandos:
  CAPASARQ / CAPASAUTO  — crear capas y distribuir elementos
  MURO                  — muro de doble línea (flujo continuo + puerta)
  PILAR                 — pilares rectangulares o circulares
  CARPINTERIA / ARMARIOBIM — carpinterías y armarios BIM
  BLOQUE                — insertar bloque de mobiliario
  MEMORIACARP           — memoria de carpintería
  SECCIONARQ / ALZADOARQ — secciones y alzados desde el modelo BIM
  CURVAS3D              — elevar curvas de nivel a 3D
  VERTPOLY / VERTICES   — vértices de polilínea + coordenadas (parcelas)
  FORMATO / SOLAR       — hoja DIN a escala; triangulación con cinta (Utilidades)
  AYUDAARQ              — lista de comandos

Licencia: GPL-3.0-or-later
"""

from __future__ import annotations

_VERSION = "1.49.78-dev"


def version_actual():
    """Versión del productor, consultada al usarla y no copiada al importar."""
    return _VERSION

# Las reexportaciones conservan la API del paquete; las tablas viven en el registro.
from .registro_ordenes import (
    al_desactivar as al_desactivar,
    LAYERS,
    LAYER_ALIASES,
    SEPARATOR,
    TOOL_CLASSES,
    AlzadoArqTool,
    PerspectivaTool,
    ArchitectureTool,
    ArqPropiedadesTool,
    AyudaArqTool,
    BloqueTextoTool,
    BloqueTool,
    BorraTramoTool,
    CabinetTool,
    CapasArqTool,
    CapasAutoTool,
    CarpinteriaArqTool,
    CarpinteriaTool,
    CotaMurosTool,
    CurvaMuroTool,
    Curvas3DTool,
    DefensaTool,
    DivideMuroTool,
    EditarArqTool,
    EstiraMuroTool,
    HuecoArqTool,
    LeyendaTool,
    LineasAMuroTool,
    MemoriaCarpTexto,
    MemoriaCarpTool,
    MenuItem,
    MoverCarpinteriaTool,
    MuroCarasTool,
    MuroCurvoTool,
    MuroParaleloTool,
    MuroTool,
    MuroV10Tool,
    ParteMuroTool,
    ParticionVirtualTool,
    Path,
    PilarBimTool,
    PilarPerfilesTool,
    PilarTool,
    PivotaMuroTool,
    PluginSpec,
    PuertaArqTool,
    RecintoTool,
    SeccionArqTool,
    SlabHoleTool,
    SlabTool,
    Submenu,
    SuperficiesTool,
    Tool,
    ToolbarItem,
    UnirMuroTool,
    EsquinaMuroTool,
    IsometriaTool,
    BordeForjadoTool,
    CazoletaTool,
    VentanaArqTool,
    VentanaArqTool2,
    VertPolyTool,
    VerticesTool,
    ContextoPregunta as _ContextoPregunta,
    anadir_arco_aproximado as _add_arc_approx,
    anadir_circulo as _add_circle,
    anadir_linea as _add_line,
    anadir_rectangulo as _add_rect,
    anadir_texto as _add_text,
    angulo as _angle,
    centroide as _centroid,
    distancia as _dist,
    asegurar_capas as _ensure_layers,
    ejecutar_entidad as _execute_entity,
    nombre_capa as _layer_name,
    punto_medio as _mid,
    punto_desplazado as _offset_point,
    vector_perpendicular as _perp,
    girar_punto as _rotate,
    establecer_capa as _set_layer,
    configuracion_plugin as _spec_kwargs,
    vector_unitario as _unit,
    arqdiag,
    arqdiag_texto,
    asignar_nivel,
    biblioteca_he,
    catalogo_ec,
    defaultdict,
    diagnostico_arq,
    install_level_toolbar,
    level_before_command,
    math,
    niveles,
    os,
    require_document,
    sincronizar_arq,
    unionesarq,
)


def plugin_spec() -> PluginSpec:
    return PluginSpec(id="arquitectura_ingecad", name="ARQBIM-CTEX", **_spec_kwargs())


PLUGIN = PluginSpec(id="arquitectura_ingecad", name="ARQBIM-CTEX", **_spec_kwargs())

__all__ = ['LAYERS', 'LAYER_ALIASES', 'PLUGIN', 'SEPARATOR', 'TOOL_CLASSES', '_VERSION', 'AlzadoArqTool', 'PerspectivaTool', 'ArchitectureTool', 'ArqPropiedadesTool', 'AyudaArqTool', 'BloqueTextoTool', 'BloqueTool', 'BorraTramoTool', 'CabinetTool', 'CapasArqTool', 'CapasAutoTool', 'CarpinteriaArqTool', 'CarpinteriaTool', 'CotaMurosTool', 'CurvaMuroTool', 'Curvas3DTool', 'DefensaTool', 'DivideMuroTool', 'EditarArqTool', 'EstiraMuroTool', 'HuecoArqTool', 'LeyendaTool', 'LineasAMuroTool', 'MemoriaCarpTexto', 'MemoriaCarpTool', 'MenuItem', 'MoverCarpinteriaTool', 'MuroCarasTool', 'MuroCurvoTool', 'MuroParaleloTool', 'MuroTool', 'MuroV10Tool', 'ParteMuroTool', 'ParticionVirtualTool', 'Path', 'PilarBimTool', 'PilarPerfilesTool', 'PilarTool', 'PivotaMuroTool', 'PluginSpec', 'PuertaArqTool', 'RecintoTool', 'SeccionArqTool', 'SlabHoleTool', 'SlabTool', 'Submenu', 'SuperficiesTool', 'Tool', 'ToolbarItem', 'UnirMuroTool', 'EsquinaMuroTool', 'IsometriaTool', 'BordeForjadoTool', 'CazoletaTool', 'VentanaArqTool', 'VentanaArqTool2', 'VertPolyTool', 'VerticesTool', '_ContextoPregunta', '_add_arc_approx', '_add_circle', '_add_line', '_add_rect', '_add_text', '_angle', '_centroid', '_dist', '_ensure_layers', '_execute_entity', '_layer_name', '_mid', '_offset_point', '_perp', '_rotate', '_set_layer', '_spec_kwargs', '_unit', 'arqdiag', 'arqdiag_texto', 'asignar_nivel', 'biblioteca_he', 'catalogo_ec', 'defaultdict', 'diagnostico_arq', 'install_level_toolbar', 'level_before_command', 'math', 'niveles', 'os', 'plugin_spec', 'require_document', 'sincronizar_arq', 'unionesarq']

ContextoPregunta = _ContextoPregunta

anadir_arco_aproximado = _add_arc_approx

anadir_circulo = _add_circle

anadir_linea = _add_line

anadir_rectangulo = _add_rect

anadir_texto = _add_text

angulo = _angle

centroide = _centroid

distancia = _dist

asegurar_capas = _ensure_layers

ejecutar_entidad = _execute_entity

nombre_capa = _layer_name

punto_medio = _mid

punto_desplazado = _offset_point

vector_perpendicular = _perp

girar_punto = _rotate

establecer_capa = _set_layer

configuracion_plugin = _spec_kwargs

vector_unitario = _unit
