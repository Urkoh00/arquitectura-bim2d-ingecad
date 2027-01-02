# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contextos de dependencias de las operaciones; los controles conservan su nombre de origen.
from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class ContextoActualizarCarpinteria:
    """Controles y servicios de la actualización de la ficha y su vista previa."""

    typ: object
    regla_tapajuntas: object
    tapajuntas_ancho: object
    facet: object
    curve_mode: object
    show: object
    operation: object
    editing: object
    hinge: object
    leaves: object
    principal: object
    angulo_apertura: object
    altura_manilla: object
    hojas_manillas: object
    cantidad_manillas: object
    m_manilla: object
    mf: object
    preset: object
    leaf: object
    leaf2: object
    width: object
    hole: object
    sill_kind: object
    ff: object
    frame_w: object
    frame_d: object
    face: object
    setback: object
    setback_from: object
    frame_box: object
    mats: object
    grupo_fijos: object
    grupo_sf: object
    grupo_db: object
    db: object
    sf: object
    m_glass: object
    fijos: object
    m_sill: object
    ifc: object
    OP: object
    pt_tipo: object
    caja_dibujos: object
    caja_protecciones: object
    grupo_pt: object
    pt_apertura: object
    pt_hojas: object
    pt_estado: object
    fp: object
    pt_bajada: object
    pt_cajon: object
    pt_alto: object
    pt_material: object
    laminas: object
    mostrar_aperturas: object
    LA: object
    mostrar_protecciones: object
    panel_he: object
    ultima: object
    PT: object
    read: object
    invalidar: object
    evaluar: object
    _sample_spec: object
    status: object
    record: object
    buttons: object
    preview: object


@dataclass(frozen=True, kw_only=True)
class ContextoLeerCarpinteria:
    """Controles de los que sale el registro, con la validación compartida de la ficha."""

    typ: object
    operation: object
    height: object
    curve_mode: object
    width_reference: object
    facet: object
    sill: object
    face: object
    setback: object
    setback_from: object
    frame_w: object
    frame_d: object
    name: object
    mark: object
    type_name: object
    material: object
    leaves: object
    principal: object
    altura_manilla: object
    angulo_apertura: object
    hojas_manillas: object
    cantidad_manillas: object
    m_manilla: object
    leaf: object
    leaf2: object
    width: object
    sill_kind: object
    m_frame: object
    m_leaf: object
    m_glass: object
    m_sill: object
    tapajuntas_umbral: object
    tapajuntas_ancho: object
    tapajuntas_espesor: object
    tapajuntas_caras: object
    fijos: object
    leer_sombras: object
    leer_doble: object
    hinge: object
    place: object
    offset: object
    side: object
    panel_he: object
    validar_he: object
    d: object
    pt_tipo: object
    pt_apertura: object
    pt_hojas: object
    pt_bajada: object
    pt_estado: object
    pt_cajon: object
    pt_alto: object
    pt_material: object
    PT: object
    valores_pt: object


@dataclass(frozen=True, kw_only=True)
class ContextoCambiarClaseCarpinteria:
    """Campos afectados al escoger puerta, ventana u otra clase de carpintería."""

    last: object
    typ: object
    armario: object
    dlg: object
    editing: object
    ctx: object
    OP: object
    width: object
    height: object
    sill: object
    m_frame: object
    m_leaf: object
    m_glass: object
    m_sill: object
    fill_operations: object
    refresh: object


@dataclass(frozen=True, kw_only=True)
class ContextoCambiarReferenciaCarpinteria:
    """Ancho, cerco y referencia que deben permanecer coherentes al cambiar de cara."""

    record: object
    curve_mode: object
    width_reference: object
    width: object
    typ: object
    ref_state: object
    OP: object
    leaf: object
    leaves: object
    leaf2: object
    frame_w: object
    fijos: object
    place: object
    side: object
    d: object


@dataclass(frozen=True, kw_only=True)
class ContextoElegirTipoCarpinteria:
    """Destino de los valores del catálogo, sin una segunda definición del tipo."""

    catalog_choice: object
    OP: object
    typ: object
    height: object
    sill: object
    leaves: object
    leaf: object
    leaf2: object
    width: object
    frame_w: object
    frame_d: object
    setback: object
    altura_manilla: object
    angulo_apertura: object
    cantidad_manillas: object
    tapajuntas_ancho: object
    tapajuntas_espesor: object
    tapajuntas_umbral: object
    operation: object
    principal: object
    hojas_manillas: object
    face: object
    sill_kind: object
    setback_from: object
    curve_mode: object
    width_reference: object
    tapajuntas_caras: object
    m_frame: object
    m_leaf: object
    m_glass: object
    m_sill: object
    m_manilla: object
    pt_material: object
    pt_tipo: object
    pt_apertura: object
    pt_cajon: object
    fijos: object
    poner_sombras: object
    poner_doble: object
    pt_hojas: object
    pt_alto: object
    panel_he: object
    d: object
    validar_he: object
    type_name: object
    material: object
    refresh: object
