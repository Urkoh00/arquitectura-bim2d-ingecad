# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha y preguntas de una vista reutilizan su estado y su regeneración transaccional.
from .architectural import metadata
from .compat import require_document
from .linea_campos import Campo

ACCIONES = (("Conservar", "conservar"), ("Actualizar vista", "actualizar"))


def campos(ctx, entidad):
    from .vistas_estado import estado

    datos = metadata(entidad)
    diagnostico = estado(require_document(ctx).doc, datos)
    informacion = {
        "nombre": datos["nombre"],
        "tipo": datos["tipo"],
        "id": datos["id"],
        "estado": diagnostico["estado"],
        "motivo": diagnostico["motivo"],
    }
    guia = datos.get('guia_cara')
    # El diagnóstico ya validó la guía. Si está dañada, se muestra su aviso
    # de lectura sin volver a interpretar los campos que causaron el rechazo.
    if guia and not diagnostico['motivo']:
        from .levels import load
        catalogo = load(require_document(ctx).doc)
        planta = next((n['name'] for n in catalogo['levels']
                       if n['id'] == guia['level_id']), 'Planta inexistente')
        informacion.update(modo='Por cara de muro', muro=guia['wall_id'],
                           planta=planta, alcance=f"{guia['distancia']:g} m")
    if datos['tipo'] == 'perspectiva' and not diagnostico['motivo']:
        from .levels import load
        opciones = datos['perspectiva']
        planta = next(n['name'] for n in load(require_document(ctx).doc)['levels']
                      if n['id'] == opciones['level_id'])
        informacion.update(modo='Perspectiva central · sin escala', planta=planta,
                           alcance=f"{opciones['alcance']:g} m",
                           ojo=f"{opciones['altura_ojo']:g} m sobre el suelo",
                           objetivo=f"{opciones['altura_objetivo']:g} m sobre el suelo",
                           angulo=f"{opciones['angulo']:g}°")
    return [Campo("accion", "Acción", "opcion", ACCIONES)], {"accion": "conservar"}, informacion


def aplicar(ctx, entidad, valores):
    from .vistas_arq import actualizar

    accion = valores["accion"]
    if accion not in dict(ACCIONES).values():
        raise ValueError("Acción de vista desconocida")
    if accion == "actualizar":
        return actualizar(ctx, identificadores=[metadata(entidad)["id"]])
    return []


def formulario(ctx, entidad):
    from PySide6.QtWidgets import QComboBox, QFormLayout, QLineEdit

    from .bim_dialogs import _dialog

    lista, valores, informacion = campos(ctx, entidad)
    cuadro, disposicion, botones = _dialog(
        ctx,
        "Arquitectura — Vista derivada",
        "La vista procede del modelo. Actualizar sustituye sus detalles en un solo Deshacer.",
    )
    formulario_datos = QFormLayout()
    controles = {}
    for clave, titulo in (
        ("nombre", "Nombre"),
        ("tipo", "Tipo"),
        ("estado", "Estado"),
        ("id", "Identificador"),
    ):
        control = QLineEdit(informacion[clave])
        control.setReadOnly(True)
        control.setObjectName("vista_" + clave)
        formulario_datos.addRow(titulo, control)
        controles[clave] = control
    for clave, titulo in (('modo', 'Modo'), ('muro', 'Muro de referencia'),
                          ('planta', 'Planta'), ('alcance', 'Alcance'),
                          ('ojo', 'Altura del observador'),
                          ('objetivo', 'Altura del objetivo'), ('angulo', 'Ángulo de visión')):
        if clave in informacion:
            control = QLineEdit(informacion[clave])
            control.setReadOnly(True)
            formulario_datos.addRow(titulo, control)
            controles[clave] = control
    accion = QComboBox()
    for etiqueta, valor in lista[0].opciones:
        accion.addItem(etiqueta, valor)
    accion.setCurrentIndex(accion.findData(valores["accion"]))
    formulario_datos.addRow(lista[0].titulo, accion)
    disposicion.addLayout(formulario_datos)
    if informacion["motivo"]:
        motivo = QLineEdit(informacion["motivo"])
        motivo.setReadOnly(True)
        formulario_datos.addRow("Aviso", motivo)
    disposicion.addWidget(botones)
    cuadro._arq = {**controles, "accion": accion}
    cuadro.resize(650, 300)
    return cuadro, lambda: {"accion": accion.currentData()}


def mostrar(ctx, entidad):
    cuadro, leer = formulario(ctx, entidad)
    if cuadro.exec() == 1:
        aplicar(ctx, entidad, leer())
    return True
