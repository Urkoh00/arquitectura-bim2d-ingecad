# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha y órdenes textuales de proyecciones, con opciones y aplicación compartidas.
from .controles import seleccionar_dato
import shlex

from . import proyecciones as P
from .compat import require_document
from .incidencias_ejecucion import ERRORES_ORDEN, primero


def opciones(dibujo, nivel_id):
    anterior = [r for _e, r in P.conjuntos(dibujo) if r['level_id'] == nivel_id]
    return {k: anterior[0].get(k, defecto) if anterior else defecto
            for k, defecto in (('encima', True), ('debajo', True), ('imprimible', False))}


def ejecutar(ctx, accion, nivel_id, valores):
    dibujo = require_document(ctx).doc
    if accion == 'estado':
        for _e, registro in P.conjuntos(dibujo):
            ctx.echo(f"Proyecciones {registro['level_id']}: {P.estado(dibujo, registro)}")
        return None
    identidad = P.aplicar(ctx, nivel_id, **valores, eliminar=accion == 'eliminar')
    ctx.echo('Proyecciones eliminadas.' if accion == 'eliminar'
             else 'Proyecciones actualizadas; las notas independientes se conservan.')
    return identidad


def texto(ctx, *argumentos):
    from .levels import load
    from .linea_campos import Campo

    try:
        dibujo = require_document(ctx).doc
        catalogo = load(dibujo)
        nivel_id = catalogo['active']
        valores = {}
        accion = 'actualizar'
        for palabra in shlex.split(' '.join(map(str, argumentos))):
            clave, separador, valor = palabra.partition('=')
            clave = clave.casefold()
            if clave in ('actualizar', 'eliminar', 'estado') and not separador:
                accion = clave
            elif clave == 'nivel' and separador:
                nivel_id = primero((n['id'] for n in catalogo['levels']
                                    if valor in (n['id'], n['name'], n.get('codigo'))),
                                   'Ese nivel no existe')
            elif clave in ('encima', 'debajo', 'imprimible') and separador:
                valores[clave] = Campo(clave, clave, 'logico').leer(valor)
            else:
                raise ValueError('Use Actualizar/Eliminar/Estado y nivel=, encima=Sí/No, debajo=Sí/No, imprimible=Sí/No')
        return ejecutar(ctx, accion, nivel_id, valores)
    except ERRORES_ORDEN as error:
        ctx.echo('PROYECCIONESARQ: ' + str(error))
        return None


def formulario(ctx):
    from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel
    from .compat import dialog_parent
    from .levels import load

    dibujo = require_document(ctx).doc
    catalogo = load(dibujo)
    dialogo = QDialog(dialog_parent(ctx))
    dialogo.setWindowTitle('Proyecciones de plantas vecinas')
    disposicion = QFormLayout(dialogo)
    nivel = QComboBox()
    for n in catalogo['levels']:
        nivel.addItem(f"{n['name']} ({n['elevation']:g} m)", n['id'])
    seleccionar_dato(nivel, catalogo['active'])
    disposicion.addRow('Planta que recibe las proyecciones', nivel)
    campos = {}
    for clave, titulo in (('encima', 'Forjado, huecos y aleros por encima'),
                          ('debajo', 'Llegada de la escalera desde abajo'),
                          ('imprimible', 'Imprimir las proyecciones')):
        campos[clave] = QCheckBox(titulo)
        disposicion.addRow(campos[clave])
    estado = QLabel()
    estado.setWordWrap(True)
    disposicion.addRow(estado)
    accion = QComboBox()
    for etiqueta, valor in (('Generar o actualizar', 'actualizar'), ('Eliminar', 'eliminar')):
        accion.addItem(etiqueta, valor)
    disposicion.addRow('Acción', accion)

    def refrescar():
        for clave, valor in opciones(dibujo, nivel.currentData()).items():
            campos[clave].setChecked(valor)
        anteriores = [r for _e, r in P.conjuntos(dibujo) if r['level_id'] == nivel.currentData()]
        mensaje = P.estado(dibujo, anteriores[0]) if anteriores else 'sin generar'
        estado.setText('Estado: ' + mensaje + '. Dibujo auxiliar en trazos; no viaja al modelo 3D ni al IFC.')

    nivel.currentIndexChanged.connect(refrescar)
    refrescar()
    botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    botones.accepted.connect(dialogo.accept)
    botones.rejected.connect(dialogo.reject)
    disposicion.addRow(botones)
    dialogo._arq = {'nivel': nivel, 'campos': campos, 'accion': accion, 'estado': estado}
    return dialogo, lambda: (accion.currentData(), nivel.currentData(),
                            {k: c.isChecked() for k, c in campos.items()})


def orden(ctx, *argumentos):
    from .bim_dialogs import available
    if argumentos or not available(ctx):
        return texto(ctx, *argumentos)
    try:
        dialogo, leer = formulario(ctx)
        if dialogo.exec() == 1:
            return ejecutar(ctx, *leer())
    except ERRORES_ORDEN as error:
        ctx.echo('PROYECCIONESARQ: ' + str(error))
    return None
