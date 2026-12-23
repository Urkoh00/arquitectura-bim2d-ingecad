# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comparte el índice de una orden sin modificar los motores normativo, de expediente o mediciones.
from .indice_orden import con_indice


@con_indice
def evaluar_cumplimiento(documento):
    from . import cumplimiento

    return cumplimiento.evaluar(documento)


@con_indice
def construir_expediente(documento, **opciones):
    from . import expediente

    return expediente.construir(documento, **opciones)


@con_indice
def escribir_expediente(documento, ruta=None):
    from . import expediente

    return expediente.escribir(documento, ruta)


@con_indice
def medir(dibujo):
    from . import mediciones

    return mediciones.medir(dibujo)


@con_indice
def exportar_mediciones(documento, ruta):
    from . import mediciones

    return mediciones.exportar(documento, ruta)
