# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: EXPEDIENTEARQ y -EXPEDIENTEARQ: exportan el expediente .arqexp que lee MEMORIAS-CTEX.
"""Órdenes EXPEDIENTEARQ y -EXPEDIENTEARQ.

Escriben el expediente junto al dibujo (``casa.dxf`` → ``casa.arqexp``) o en
la ruta indicada. No cambian el dibujo: no hay nada que deshacer.
"""
from __future__ import annotations
from . import calculos_orden

from . import expediente as E
from .compat import require_document
from .incidencias_ejecucion import ERRORES_ORDEN


def _exportar(ctx, ruta, nombre):
    try:
        hecho = calculos_orden.escribir_expediente(require_document(ctx), ruta)
    except ERRORES_ORDEN as error:
        ctx.echo(f"{nombre}: no se exporta ({error})")
        return None
    exp = hecho["expediente"]
    cuenta = exp["resumen"]["por_estado"]
    ctx.echo(f"{nombre}: expediente en {hecho['ruta']}")
    ctx.echo("    Comprobaciones: " + ", ".join(f"{n} {e}" for e, n in sorted(cuenta.items())))
    for falta in exp["incompletos"]:
        ctx.echo(f"    · Sin {falta['bloque']}: {falta['motivo']}")
    for texto in (exp["proyecto"] or {}).get("pendientes", []):
        ctx.echo("    · Pendiente: " + texto)
    ctx.echo("    El expediente no certifica el proyecto: lo no comprobado va como NO COMPROBADO.")
    return hecho["ruta"]


def orden(ctx, *args):
    """EXPEDIENTEARQ [ruta]: junto al dibujo si no se indica la ruta."""
    ruta = " ".join(map(str, args)).strip() or None
    return _exportar(ctx, ruta, "EXPEDIENTEARQ")


def orden_texto(ctx, *args):
    """-EXPEDIENTEARQ ruta: la misma exportación, con la ruta escrita en la línea de órdenes."""
    ruta = " ".join(map(str, args)).strip() or None
    return _exportar(ctx, ruta, "-EXPEDIENTEARQ")
