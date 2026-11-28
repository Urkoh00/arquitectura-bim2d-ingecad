# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: importa un contrato por ejes en una única operación arquitectónica reversible.
from core.actions import EraseCommand

from .compat import require_document
from .levels import StoreCatalog
from .plantagen_lectura import SECCIONES, validar
from .plantagen_modelo import (
    ContextoImportacion,
    ExigirElementos,
    FaseImportacion,
    Informe,
    preparar_muros,
)
from .transactions import SafeArchitecturalCommand, apply_architectural_change


def importar_datos(ctx, datos):
    lectura = validar(datos)
    informe = Informe(avisos=list(lectura.avisos), omitidos=dict(lectura.omitidos))
    if not lectura.valido:
        return informe
    if not any(getattr(lectura, seccion) for seccion in SECCIONES):
        informe.avisos.append('No hay elementos válidos; se conserva el dibujo.')
        return informe
    documento = require_document(ctx)
    if int(documento.doc.header.get('$INSUNITS', 0)) not in (0, 6):
        informe.avisos.append('El dibujo debe trabajar en metros antes de importar.')
        return informe
    try:
        contexto = ContextoImportacion(documento, lectura, informe)
        pasos = []
        if contexto.anteriores:
            pasos.append(EraseCommand(contexto.anteriores))
        pasos.append(StoreCatalog(contexto.catalogo))
        pasos.append(FaseImportacion(contexto, 'muros', preparar_muros))
        pasos.append(ExigirElementos(informe))
        cambio = SafeArchitecturalCommand('ARQ importar contrato por ejes', pasos)
        apply_architectural_change(ctx, cambio, kind='opening')
    except ValueError as error:
        informe.creados = dict.fromkeys(SECCIONES, 0)
        informe.avisos.append('No se aplicó la importación: ' + str(error))
        return informe
    informe.aplicado = True
    return informe
