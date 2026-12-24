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

_VERSION = "1.49.71-dev"

# Las reexportaciones conservan la API del paquete; las tablas viven en el registro.
from .registro_ordenes import (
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
    _ContextoPregunta,
    _add_arc_approx,
    _add_circle,
    _add_line,
    _add_rect,
    _add_text,
    _angle,
    _centroid,
    _dist,
    _ensure_layers,
    _execute_entity,
    _layer_name,
    _mid,
    _offset_point,
    _perp,
    _rotate,
    _set_layer,
    _spec_kwargs,
    _unit,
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
