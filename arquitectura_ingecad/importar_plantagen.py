# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: importa un contrato por ejes en una única operación arquitectónica reversible.
from core.actions import EraseCommand
from core.layers import NewLayerCommand

from .compat import require_document
from .levels import StoreCatalog
from .particiones_virtuales import LAYER as CAPA_SEPARACIONES
from .plantagen_elementos import (
    preparar_huecos,
    preparar_recintos,
    preparar_separaciones,
)
from .plantagen_lectura import SECCIONES, leer, validar
from .plantagen_modelo import (
    ContextoImportacion,
    ExigirElementos,
    FaseImportacion,
    Informe,
    preparar_muros,
)
from .transactions import SafeArchitecturalCommand, apply_architectural_change
from .incidencias_ejecucion import ERRORES_ORDEN


def importar_datos(ctx, datos):
    return _importar_lectura(ctx, validar(datos))


def _importar_lectura(ctx, lectura):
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
        for seccion, capa, color in (('recintos', 'ARQ-RECINTOS', 3),
                                     ('separaciones_virtuales', CAPA_SEPARACIONES, 6)):
            if getattr(contexto.datos, seccion) and capa not in documento.doc.layers:
                pasos.append(NewLayerCommand(capa, color=color))
        pasos.extend([
            FaseImportacion(contexto, 'muros', preparar_muros),
            FaseImportacion(contexto, 'separaciones_virtuales', preparar_separaciones),
            FaseImportacion(contexto, 'huecos', preparar_huecos),
            FaseImportacion(contexto, 'recintos', preparar_recintos),
        ])
        pasos.append(ExigirElementos(informe))
        cambio = SafeArchitecturalCommand('ARQ importar contrato por ejes', pasos)
        apply_architectural_change(ctx, cambio, kind='opening')
    except ValueError as error:
        informe.creados = dict.fromkeys(SECCIONES, 0)
        informe.avisos.append('No se aplicó la importación: ' + str(error))
        return informe
    informe.aplicado = True
    return informe


def importar_archivo(ctx, ruta):
    ruta = str(ruta).strip()
    if len(ruta) > 1 and ruta[0] == ruta[-1] and ruta[0] in ('"', "'"):
        ruta = ruta[1:-1]
    try:
        informe = _importar_lectura(ctx, leer(ruta))
    except ERRORES_ORDEN as error:  # la transacción ya ha revertido sus pasos.
        informe = Informe(avisos=['No se pudo completar la importación: ' + str(error)])
    estado = 'aplicada' if informe.aplicado else 'no aplicada'
    ctx.echo('ARQIMPORTAPLANTAGEN: importación ' + estado + '.')
    if informe.aplicado:
        cantidades = informe.creados
        ctx.echo(f"{cantidades['muros']} muros, {cantidades['huecos']} huecos, "
                 f"{cantidades['recintos']} recintos y "
                 f"{cantidades['separaciones_virtuales']} separaciones virtuales.")
    for aviso in informe.avisos:
        ctx.echo('Aviso: ' + aviso)
    return informe


def orden(ctx, *args):
    from . import perfiles

    if not perfiles.disponible('ARQIMPORTAPLANTAGEN'):
        ctx.echo(perfiles.mensaje_no_disponible('ARQIMPORTAPLANTAGEN'))
        return None
    if args:
        return importar_archivo(ctx, ' '.join(map(str, args)))
    from .bim_dialogs import available
    if not available(ctx):
        ctx.echo('ARQIMPORTAPLANTAGEN: indique la ruta del JSON o use -ARQIMPORTAPLANTAGEN.')
        return None
    from PySide6.QtWidgets import QFileDialog

    from .compat import dialog_parent

    ruta, _filtro = QFileDialog.getOpenFileName(
        dialog_parent(ctx), 'Importar planta', '', 'Contrato de planta (*.json)')
    return importar_archivo(ctx, ruta) if ruta else None
