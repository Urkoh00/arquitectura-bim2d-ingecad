# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: EXPORTARBIM: escribe el .arqbim (el contrato que lee la extensión de IngeTrazo), el IFC o los dos.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""EXPORTARBIM: write the ``.arqbim`` contract for IngeTrazo.

Replaces the IGZ bridge for end users: no IngeTrazo sources, no external
Python. The file is opened in IngeTrazo by the ``arquitectura_bim``
extension (double-click, Open, or Extensions menu), which builds the model
with IngeTrazo's own classes; IngeTrazo then saves IGZ and exports IFC.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from .incidencias_ejecucion import primero
from .lectura_acotada import MAXIMO_PREFERENCIAS, leer_json

#: salida: (rótulo, extensiones que se escriben)
SALIDAS = {
    "arqbim": ("Modelo para IngeTrazo (.arqbim)", (".arqbim",)),
    "ifc": ("IFC4 (.ifc)", (".ifc",)),
    "ambos": ("Los dos ficheros", (".arqbim", ".ifc")),
}


def _ruta_preferencia():
    from .tipologias import ruta_biblioteca

    propia = os.environ.get("ARQ_CONFIG_EXPORTACION")
    return Path(propia) if propia else ruta_biblioteca().with_name("exportacion.json")


def salida_preferida():
    """Lo que se exportó la última vez; al principio, el .arqbim."""
    try:
        dato = leer_json(_ruta_preferencia(), MAXIMO_PREFERENCIAS)
    except (OSError, ValueError):
        return "arqbim"
    salida = dato.get("salida") if isinstance(dato, dict) else None
    return salida if isinstance(salida, str) and salida in SALIDAS else "arqbim"


def recordar_salida(salida):
    """Guarda la elección para la próxima vez. No poder guardarla no impide exportar."""
    from .escritura import abrir_atomico

    ruta = _ruta_preferencia()
    if salida == salida_preferida():
        return
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with abrir_atomico(ruta, modo_json=True) as fichero:
            json.dump({"salida": salida}, fichero)
    except OSError:  # no guardar la preferencia no impide exportar
        pass


def rutas_de(destino, salida):
    """{extensión: ruta} de lo que se va a escribir."""
    destino = Path(destino)
    base = destino.with_suffix("") if destino.suffix.lower() in (".arqbim", ".ifc") else destino
    return {extension: base.with_name(base.name + extension) for extension in SALIDAS[salida][1]}


def formulario(ctx, destino, salida):
    """Ficha con lo que se exporta y dónde. ``_arq``: piezas para las pruebas."""
    from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QDialogButtonBox, QFileDialog, QGridLayout,
                                   QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QRadioButton)

    from .familias_exportacion import FAMILIAS

    from .bim_dialogs import crear_dialogo as _dialog
    ficha, disposicion, botones = _dialog(
        ctx, "Exportar modelo BIM", "El .arqbim se abre en IngeTrazo con la extensión de ARQBIM-CTEX. "
        "El IFC se abre directamente en otros programas BIM. Los dos llevan los mismos elementos.")
    ficha.setMinimumWidth(560)
    grupo, opciones = QButtonGroup(ficha), {}
    for clave, (rotulo, _extensiones) in SALIDAS.items():
        opciones[clave] = QRadioButton(rotulo)
        grupo.addButton(opciones[clave])
        disposicion.addWidget(opciones[clave])
    opciones[salida].setChecked(True)
    ruta, examinar, resumen = QLineEdit(str(destino)), QPushButton("Examinar…"), QLabel()
    resumen.setWordWrap(True)
    fila = QHBoxLayout()
    for pieza in (QLabel("Fichero:"), ruta, examinar):
        fila.addWidget(pieza)
    disposicion.addLayout(fila)
    # Revisión parcial (v1.49.56): qué familias se exportan.
    caja = QGroupBox("Familias que se exportan")
    rejilla = QGridLayout(caja)
    familias = {}
    for indice, (clave, rotulo) in enumerate(FAMILIAS):
        familias[clave] = QCheckBox(rotulo)
        familias[clave].setChecked(True)
        rejilla.addWidget(familias[clave], indice // 2, indice % 2)
    disposicion.addWidget(caja)
    from . import perfiles

    energia = QCheckBox("Límites de espacio y datos térmicos IFC (experimental)")
    energia.setVisible(perfiles.incluye(perfiles.perfil_activo(), perfiles.TERMICO))
    energia.setChecked(False)
    disposicion.addWidget(energia)
    disposicion.addWidget(resumen)
    disposicion.addWidget(botones)

    def marcadas():
        return [clave for clave, caja_familia in familias.items() if caja_familia.isChecked()]

    def elegida():
        return primero((clave for clave, boton in opciones.items() if boton.isChecked()), "no hay ninguna opción marcada")

    def mostrar(*_):
        energia.setEnabled(elegida() != 'arqbim')
        texto = ruta.text().strip()
        botones.button(QDialogButtonBox.Ok).setEnabled(bool(texto) and bool(marcadas()))
        if texto:
            rutas = rutas_de(texto, elegida()).values()
            existe = [r.name for r in rutas if r.is_file()]
            parcial = len(marcadas()) < len(familias)
            resumen.setText("Se escribirá " + " y ".join(r.name for r in rutas) + "."
                            + (f" Se reemplaza {' y '.join(existe)}." if existe else "")
                            + (" Exportación parcial: reimpórtela en IngeTrazo con otro nombre que el "
                               "del modelo completo, o se retiraría lo que falta." if parcial else ""))

    def buscar():
        extension = SALIDAS[elegida()][1][0]
        nombre, _f = QFileDialog.getSaveFileName(ficha, "Exportar modelo BIM", str(rutas_de(ruta.text() or "arquitectura", elegida())[extension]),
                                                 f"{SALIDAS[elegida()][0]} (*{extension})")
        if nombre:
            ruta.setText(nombre)
    for boton in opciones.values():
        boton.toggled.connect(mostrar)
    for caja_familia in familias.values():
        caja_familia.toggled.connect(mostrar)
    ruta.textChanged.connect(mostrar)
    examinar.clicked.connect(buscar)
    mostrar()
    ficha._arq = {"opciones": opciones, "ruta": ruta, "resumen": resumen, "familias": familias,
                  "ifc_energia": energia,
                  "leer": lambda: (ruta.text().strip(), elegida(), marcadas())}
    return ficha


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
    from .bim_dialogs import available
    if not available(ctx):
        ctx.echo('EXPORTARBIM: el selector requiere una ventana; indique una ruta o use -EXPORTARBIM.')
        return None
    try:
        doc_path = getattr(getattr(ctx, 'document', None), 'path', None)
        ficha = formulario(ctx, Path(doc_path).with_suffix('') if doc_path else 'arquitectura', salida_preferida())
        if ficha.exec() != ficha.DialogCode.Accepted:
            return None
        ruta, salida, familias = ficha._arq["leer"]()
        return Path(ruta).expanduser().resolve(), salida, familias, bool(
            ficha._arq['ifc_energia'].isEnabled() and ficha._arq['ifc_energia'].isChecked())
    except (ImportError, RuntimeError, TypeError) as exc:
        ctx.echo('No se puede abrir la ficha de exportación: ' + str(exc))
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
        not in (None, "", elemento.get("ifc_class"))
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
    from .bim_dialogs import crear_dialogo as _dialog, available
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


def exportar_bim(ctx, *args, escalar_mm=False, salida=None, familias=None, ifc_energia=False):
    """EXPORTARBIM [arqbim|ifc|ambos] [familias=muros,cubiertas] [ruta]. Sin palabra, manda la
    extensión de la ruta; sin familias, se exportan todas."""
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
    if args and str(args[0]).casefold() in SALIDAS:
        salida, args = str(args[0]).casefold(), args[1:]
    if args and str(args[0]).casefold().startswith('familias='):
        from .familias_exportacion import leer as leer_familias
        try:
            familias = leer_familias(str(args[0]).split('=', 1)[1])
        except ValueError as error:
            ctx.echo('EXPORTARBIM: ' + str(error))
            return None
        args = args[1:]
    if args and str(args[0]).casefold().startswith('energia='):
        valor = str(args[0]).partition('=')[2].casefold()
        if valor not in ('si', 'sí', 'no'):
            ctx.echo('EXPORTARBIM: energía debe ser si o no')
            return None
        ifc_energia = valor in ('si', 'sí')
        args = args[1:]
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
    if args:
        dest = Path(' '.join(map(str, args))).expanduser().resolve()
        salida = salida or {'.ifc': 'ifc', '.arqbim': 'arqbim'}.get(dest.suffix.lower()) or salida_preferida()
    elif salida is not None and getattr(document, 'path', None):
        dest = Path(document.path).expanduser().resolve().with_suffix('')
    else:
        elegido = _choose_path(ctx)
        if elegido is None:
            ctx.echo('EXPORTARBIM cancelado.')
            return None
        if isinstance(elegido, tuple) and len(elegido) == 4:
            dest, salida, elegidas, ifc_energia = elegido
        else:
            dest, salida, elegidas = elegido if isinstance(elegido, tuple) else (elegido, 'arqbim', None)
        familias = familias if familias is not None else elegidas
        recordar_salida(salida)
    rutas = rutas_de(dest, salida)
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
            document.doc, rutas.get('.arqbim'), exigir_elementos=True,
            **({'ifc': rutas['.ifc']} if '.ifc' in rutas else {}),
            project=name, problems=problems, source_insunits=origen_mm,
            ifc_energia=ifc_energia,
            **({'familias': familias} if familias is not None else {}),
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
    nombres = ' y '.join(r.name for r in rutas.values())
    ctx.echo(f'EXPORTARBIM: {nombres} — {walls} muros, {cols} pilares{rec}, '
             f'volumen construido {vol:.3f} m³.'
             + (' Ábralo en IngeTrazo (extensión arquitectura_bim).' if '.arqbim' in rutas else ''))
    if '.arqbim' in rutas:
        from .version_ingetrazo import detectar
        if '.ifc' not in rutas:
            ctx.echo(aviso_ifc(detectar()))
        for aviso in avisos_limitaciones(data):
            ctx.echo("  Aviso: " + aviso)
    for aviso in data.get('ifc_avisos', ()):
        ctx.echo("  Aviso: " + aviso)
    shown = {p['text'] for p in problems}
    for issue in data['issues']:
        if issue not in shown and ('.arqbim' in rutas or not issue.startswith('IFC:')):
            ctx.echo('  Aviso: ' + issue)
    if problems:
        ctx.echo(f'  Omitidos {len(IG.omitted_handles(problems))} elementos con problemas (ver arriba).')
    return data
