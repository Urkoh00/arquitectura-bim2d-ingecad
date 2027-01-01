# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contextos de dependencias de las operaciones; los controles conservan su nombre de origen.
from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class ContextoEmitirConversion:
    """Referencias de una operación: se crea en su formulario o fase, sin copiar datos."""

    part: object
    source: object
    insert_layer: object
    forced: object
    depth: object
    role: object
    warnings: object
    emit: object
    hidden: object
    classification: object
    en_planta: object
    giro_aproximado: object
    deformados: object
    keep_manual: object
    category_of: object
    doc: object
    leaves: object
    C: object
    rechazados: object
    tmin: object
    tmax: object
    msp: object
    source_map: object


@dataclass(frozen=True, kw_only=True)
class ContextoLeerFuentesConversion:
    """Referencias de una operación: se crea en su formulario o fase, sin copiar datos."""

    C: object
    category_of: object
    classification: object
    deformados: object
    doc: object
    drawing: object
    en_planta: object
    excluded_handles: object
    giro_aproximado: object
    hidden: object
    keep_manual: object
    leaves: object
    metadata: object
    msp: object
    rechazados: object
    selected_handles: object
    skipped: object
    source_map: object
    tmax: object
    tmin: object
    warnings: object


@dataclass(frozen=True, kw_only=True)
class ContextoDetectarTramosConversion:
    """Referencias de una operación: se crea en su formulario o fase, sin copiar datos."""

    C: object
    deformados: object
    doc: object
    hi: object
    leaves: object
    lo: object
    manual_counts: object
    msp: object
    parallel: object
    rechazados: object
    selected_handles: object
    skipped: object
    tmax: object
    tmin: object
    warnings: object
