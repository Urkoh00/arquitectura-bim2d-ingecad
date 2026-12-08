# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: EXPORTARBIM: escribe el fichero .arqbim (el contrato que lee la extensión de IngeTrazo).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""EXPORTARBIM: write the ``.arqbim`` contract for IngeTrazo.

Replaces the IGZ bridge for end users: no IngeTrazo sources, no external
Python. The file is opened in IngeTrazo by the ``arquitectura_bim``
extension (double-click, Open, or Extensions menu), which builds the model
with IngeTrazo's own classes; IngeTrazo then saves IGZ and exports IFC.
"""
from __future__ import annotations

from pathlib import Path


def aviso_ifc(version):
    from .version_ingetrazo import VERSION_ENSAYADA, admite_cadena_actual

    if version is None:
        return (
            'EXPORTARBIM: versión de IngeTrazo no determinada. No se presupone '
            'la capacidad de su escritor IFC. Contraste plantas, materiales y '
            'cantidades con SUPERFICIES, los CSV del plugin y get_takeoff; '
            'compruebe las relaciones de huecos y las fronteras de espacio.'
        )
    if admite_cadena_actual(version):
        return (
            f'IngeTrazo {version.texto}: el IFC mide por eje/lado/losa y escribe '
            'una planta por cada nombre de planta del proyecto. Puede asociar '
            'material y los Psets admitidos para cada clase. Contraste las '
            'cantidades del plugin, get_takeoff y el IFC. Limitaciones comprobadas en '
            f'{VERSION_ENSAYADA}: relaciones IFC de huecos (IfcOpeningElement, RelVoids y '
            'RelFills) y fronteras de espacio pendientes. El validador de capas '
            'todavía rechaza IfcWall: las capas se conservan en el IGZ. '
            'Las clases de pluviales no admitidas se exportan como proxy.'
        )
    return (
        f'El IFC de IngeTrazo {version.texto} no es la medición defendible: escribe una sola '
        'planta, mide la barra inclinada desde su caja (una lima de 4,5 m sale como '
        '~3,10 m) y la red de pluviales pierde tipo/material/Pset. La medición es la '
        'del propio plugin: el cuadro de SUPERFICIES y los CSV de cubierta, estructura '
        'y pluviales.'
    )


def _choose_path(ctx):
    from .compat import dialog_parent
    from .bim_dialogs import available
    if not available(ctx):
        ctx.echo('EXPORTARBIM: el selector requiere una ventana; indique una ruta o use -EXPORTARBIM.')
        return None
    window = dialog_parent(ctx)
    try:
        from PySide6.QtWidgets import QFileDialog
        suggested = 'arquitectura.arqbim'
        doc_path = getattr(getattr(ctx, 'document', None), 'path', None)
        if doc_path:
            suggested = str(Path(doc_path).with_suffix('.arqbim'))
        name, _f = QFileDialog.getSaveFileName(window, 'Exportar modelo BIM para IngeTrazo',
                                               suggested, 'Arquitectura BIM (*.arqbim)')
        return Path(name).expanduser().resolve() if name else None
    except (ImportError, RuntimeError, TypeError) as exc:
        ctx.echo('No se puede abrir el selector de archivos: ' + str(exc))
        return None


def avisos_limitaciones(datos):
    """Describe la capacidad efectiva del contrato sin modificar los elementos."""
    avisos = []
    virtuales = datos.get("virtual_partitions") or []
    if virtuales:
        avisos.append(f"{len(virtuales)} límites virtuales viajan como referencia: si se "
                      "mueven en IngeTrazo, el cambio no vuelve por SINCRONIZARARQ.")
    declarados = [
        elemento for elemento in datos.get("elements", [])
        if elemento.get("psets", {}).get("ARQ_Mobiliario", {}).get("ClaseIFCDeclarada")
        not in (None, "", "IfcBuildingElementProxy")
    ]
    if declarados:
        clases = sorted({e["psets"]["ARQ_Mobiliario"]["ClaseIFCDeclarada"] for e in declarados})
        efectivas = sorted({e["ifc_class"] for e in declarados})
        avisos.append(
            f"{len(declarados)} piezas de mobiliario declaran {', '.join(clases)}; "
            f"en este contrato se transfieren como {', '.join(efectivas)}."
        )
    return avisos


def _confirmar_milimetros(ctx, ayuda):
    from .bim_dialogs import _dialog, available
    if not available(ctx):
        return False
    from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox
    dialogo, disposicion, botones = _dialog(ctx, 'Exportar una copia en metros', ayuda)
    aceptar = QCheckBox('Confirmo: escalar ×0,001 y exportar una copia de todo el modelo')
    disposicion.addWidget(aceptar)
    disposicion.addWidget(botones)
    botones.button(QDialogButtonBox.Ok).setEnabled(False)
    aceptar.toggled.connect(botones.button(QDialogButtonBox.Ok).setEnabled)
    return dialogo.exec() == QDialog.DialogCode.Accepted and aceptar.isChecked()


def exportar_bim(ctx, *args, escalar_mm=False):
    from .exchange import write
    document = ctx.document
    if document is None:
        ctx.echo('No hay un dibujo activo.')
        return None
    units = int(document.doc.header.get('$INSUNITS', 0))
    origen_mm = None
    if units == 0:
        ctx.echo('EXPORTARBIM: $INSUNITS=0 (sin unidades): se interpreta como metros.')
    if args and str(args[-1]).casefold() == '--escalar-mm':
        args = args[:-1]
        escalar_mm = True
    if units not in (0, 6):
        ayuda = ('El contrato exige metros. Consulte UNITS (alias UN) y la ayuda de '
                 'unidades de IngeCAD. Para milímetros puede confirmar «escalar ×0,001 '
                 'y exportar» sobre una copia; el dibujo original queda intacto.')
        ctx.echo(f'EXPORTARBIM: $INSUNITS={units}. ' + ayuda)
        if units != 4 or (not escalar_mm and not _confirmar_milimetros(ctx, ayuda)):
            return None
        from types import SimpleNamespace

        from .unidades_exportacion import copia_en_metros
        try:
            document = SimpleNamespace(doc=copia_en_metros(document.doc),
                                       path=getattr(document, 'path', None))
            origen_mm = units
        except (ValueError, TypeError, ArithmeticError) as error:
            ctx.echo('EXPORTARBIM: conversión rechazada: ' + str(error))
            return None
    dest = Path(' '.join(map(str, args))).expanduser().resolve() if args else _choose_path(ctx)
    if dest is None:
        ctx.echo('EXPORTARBIM cancelado.')
        return None
    if dest.suffix.lower() != '.arqbim':
        dest = dest.with_suffix('.arqbim')
    from . import integrity as IG
    problems = IG.audit(document.doc)
    problemas_documento = IG.document_problems(problems)
    if problemas_documento:
        ctx.echo('EXPORTARBIM cancelado: ' + problemas_documento[0]['text'])
        IG.highlight(ctx, [h for p in problemas_documento for h in p['handles']])
        return None
    if problems:
        # never blocked, never silent: the operator sees them and decides
        from . import bim_dialogs as BD
        if BD.available(ctx):
            if not BD.problems_dialog(ctx, problems):
                IG.highlight(ctx, [h for p in problems for h in p['handles']])
                ctx.echo(f'EXPORTARBIM cancelado: {len(problems)} problemas por corregir '
                         f'({IG.summary(problems)}); quedan seleccionados en el dibujo.')
                return None
        else:
            ctx.echo(f'EXPORTARBIM: {len(problems)} problemas ({IG.summary(problems)}); '
                     'se exporta sin los elementos afectados:')
            for p in problems:
                ctx.echo('  · ' + p['text'])
    try:
        name = Path(getattr(document, 'path', '') or 'Proyecto').stem
        data = write(
            document.doc, dest, exigir_elementos=True,
            project=name, problems=problems, source_insunits=origen_mm,
        )
    except (ValueError, OSError) as exc:
        ctx.echo(f'EXPORTARBIM: {exc}')
        return None
    walls = sum(1 for e in data['elements'] if e['ifc_class'] == 'IfcWall')
    cols = sum(1 for e in data['elements'] if e['ifc_class'] == 'IfcColumn')
    spaces = sum(1 for e in data['elements'] if e['ifc_class'] == 'IfcSpace')
    doors = sum(1 for e in data['elements'] if e['ifc_class'] == 'IfcDoor')
    windows = sum(1 for e in data['elements'] if e['ifc_class'] == 'IfcWindow')
    gaps = sum(1 for e in data['elements'] for o in e.get('openings', []) if o.get('kind') == 'gap')
    vol = sum(e['volume'] for e in data['elements'] if e['ifc_class'] in ('IfcWall', 'IfcColumn'))
    rec = f', {spaces} recintos' if spaces else ''
    rec += f', {doors} puertas, {windows} ventanas y {gaps} huecos' if doors or windows or gaps else ''
    ctx.echo(f'EXPORTARBIM: {dest.name} — {walls} muros, {cols} pilares{rec}, '
             f'volumen construido {vol:.3f} m³. Ábralo en IngeTrazo (extensión arquitectura_bim).')
    from .version_ingetrazo import detectar
    ctx.echo(aviso_ifc(detectar()))
    for aviso in avisos_limitaciones(data):
        ctx.echo("  Aviso: " + aviso)
    shown = {p['text'] for p in problems}
    for issue in data['issues']:
        if issue not in shown:
            ctx.echo('  Aviso: ' + issue)
    if problems:
        ctx.echo(f'  Omitidos {len(IG.omitted_handles(problems))} elementos con problemas (ver arriba).')
    return data
