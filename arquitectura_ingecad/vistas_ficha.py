# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha y preguntas de una vista reutilizan su estado y su regeneración transaccional.
from .architectural import metadata
from .compat import require_document
from .linea_campos import Campo
from .incidencias_ejecucion import primero

ACCIONES = (("Conservar", "conservar"), ("Actualizar vista", "actualizar"))
ACCIONES_EDICION = ACCIONES + (("Editar vista", "editar"), ("Invertir mirada", "invertir"))


def _editando(valores):
    return valores.get('accion') == 'editar'


def _por_linea(valores):
    return _editando(valores) and valores.get('modo', 'linea') == 'linea'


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
    guia_recinto = datos.get('guia_recinto')
    # El diagnóstico ya validó la guía. Si está dañada, se muestra su aviso
    # de lectura sin volver a interpretar los campos que causaron el rechazo.
    if guia and not diagnostico['motivo']:
        from .levels import load
        catalogo = load(require_document(ctx).doc)
        planta = next((n['name'] for n in catalogo['levels']
                       if n['id'] == guia['level_id']), 'Planta inexistente')
        informacion.update(modo='Por cara de muro', muro=guia['wall_id'],
                           planta=planta, alcance=f"{guia['distancia']:g} m")
    if guia_recinto and not diagnostico['motivo']:
        informacion.update(modo='Cara interior de recinto', recinto=guia_recinto['space_id'],
                           alcance=f"{guia_recinto['distancia']:g} m")
    if datos['tipo'] == 'perspectiva' and not diagnostico['motivo']:
        from .levels import load
        opciones = datos['perspectiva']
        planta = primero((n['name'] for n in load(require_document(ctx).doc)['levels']
                      if n['id'] == opciones['level_id']), "el nivel no figura en el catálogo de niveles")
        informacion.update(modo='Perspectiva central · sin escala', planta=planta,
                           alcance=f"{opciones['alcance']:g} m",
                           ojo=f"{opciones['altura_ojo']:g} m sobre el suelo",
                           objetivo=f"{opciones['altura_objetivo']:g} m sobre el suelo",
                           angulo=f"{opciones['angulo']:g}°")
        from .perspectiva_edicion import campos as campos_camara
        lista, valores = campos_camara(require_document(ctx).doc, datos)
        return lista, valores, informacion
    editable = datos['tipo'] != 'perspectiva' and not diagnostico['motivo']
    acciones = ACCIONES_EDICION if editable else ACCIONES
    if guia_recinto:
        acciones = tuple(a for a in acciones if a[1] != 'invertir')
    lista = [Campo('accion', 'Acción', 'opcion', acciones)]
    valores = {'accion': 'conservar'}
    if editable:
        from .vistas_edicion import datos_actuales, mirada

        actuales = datos_actuales(entidad)
        valores.update(nombre=actuales['nombre'], modo='recinto' if guia_recinto else 'cara' if guia else 'linea',
                       profundidad='Todo' if actuales['profundidad'] is None else repr(actuales['profundidad']),
                       mirada=mirada(actuales))
        lista.append(Campo('nombre', 'Nombre', cuando=_editando))
        if guia or guia_recinto:
            modo_vinculado = ('Por recinto', 'recinto') if guia_recinto else ('Por cara de muro', 'cara')
            lista.append(Campo('modo', 'Definición', 'opcion',
                               (modo_vinculado, ('Por línea', 'linea')), cuando=_editando))
            valores['distancia'] = (guia_recinto or guia)['distancia']
            lista.append(Campo('distancia', 'Distancia del observador (m)', 'numero',
                               cuando=lambda v: _editando(v) and v.get('modo') in ('cara', 'recinto'),
                               decimales=None))
        for clave in ('p', 'q'):
            for indice, eje in enumerate(('x', 'y')):
                campo = clave + '_' + eje
                valores[campo] = actuales[clave][indice]
                lista.append(Campo(campo, ('Inicio' if clave == 'p' else 'Fin') + ' ' + eje.upper() + ' (m)',
                                   'numero', cuando=_por_linea, decimales=None))
        lista.append(Campo('mirada', 'Mirada respecto a la línea', 'opcion',
                           (('Izquierda', 1), ('Derecha', -1)), cuando=_por_linea))
        if datos['tipo'] == 'seccion':
            from .vistas_quebrada import mostrar
            valores['quiebros'] = mostrar(actuales.get('quiebros'))
            lista.append(Campo('quiebros', 'Quiebros (posición:desplazamiento; … o Recta)', cuando=_por_linea))
        from .vistas_cotas import OPCIONES
        valores['cotas_alturas'] = '+'.join(actuales.get('cotas_alturas') or ())
        lista.append(Campo('cotas_alturas', 'Cotas de alturas', 'opcion', OPCIONES, cuando=_editando))
        lista.append(Campo('profundidad', 'Profundidad visible (m o Todo)', cuando=_por_linea))
    return lista, valores, informacion


def aplicar(ctx, entidad, valores):
    from .vistas_edicion import aplicar as editar

    lista, iniciales, _informacion = campos(ctx, entidad)
    completos = {**iniciales, **valores}
    visibles = {campo.clave: completos[campo.clave] for campo in lista if campo.visible(completos)}
    return editar(ctx, entidad, visibles)


def formulario(ctx, entidad):
    if (metadata(entidad) or {}).get('tipo') == 'perspectiva':
        from .vistas_edicion import datos_actuales
        try:
            datos_actuales(entidad)
        except ValueError:  # cámara inválida: la ficha general permite revisar sus datos
            pass
        else:
            from .perspectiva_ficha import formulario as formulario_camara
            return formulario_camara(ctx, entidad)
    from PySide6.QtWidgets import QComboBox, QFormLayout, QLineEdit, QLabel

    from .bim_dialogs import crear_dialogo as _dialog

    lista, valores, informacion = campos(ctx, entidad)
    cuadro, disposicion, botones = _dialog(
        ctx,
        "ARQBIM-CTEX — Vista derivada",
        "La guía cambia la vista; mover el dibujo cambia su colocación. "
        "Las ediciones conservan identidad y notas, con un solo Deshacer.",
    )
    formulario_datos = QFormLayout()
    controles = {}
    for clave, titulo in (
        ("tipo", "Tipo"),
        ("estado", "Estado"),
        ("id", "Identificador"),
    ):
        control = QLineEdit(informacion[clave])
        control.setReadOnly(True)
        control.setObjectName("vista_" + clave)
        formulario_datos.addRow(titulo, control)
        controles[clave] = control
    for clave, titulo in (('modo', 'Modo'), ('muro', 'Muro de referencia'), ('recinto', 'Recinto'),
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
    campos_editables = lista[1:]
    for campo in campos_editables:
        if campo.tipo == 'opcion':
            control = QComboBox()
            for titulo, dato in campo.opciones:
                control.addItem(titulo, dato)
            control.setCurrentIndex(control.findData(valores[campo.clave]))
        else:
            control = QLineEdit(str(valores[campo.clave]))
        control.setObjectName('vista_' + campo.clave)
        controles[campo.clave] = control
        formulario_datos.addRow(campo.titulo, control)
    if not campos_editables:
        nombre = QLineEdit(informacion['nombre'])
        nombre.setReadOnly(True)
        controles['nombre'] = nombre
        formulario_datos.addRow('Nombre', nombre)
    disposicion.addLayout(formulario_datos)
    if informacion["motivo"]:
        motivo = QLineEdit(informacion["motivo"])
        motivo.setReadOnly(True)
        formulario_datos.addRow("Aviso", motivo)
    error = QLabel()
    error.setWordWrap(True)
    error.setObjectName('vista_error')
    disposicion.addWidget(error)
    disposicion.addWidget(botones)
    cuadro._arq = {**controles, "accion": accion}
    cuadro._arq['error'] = error

    def leer():
        respuesta = {'accion': accion.currentData()}
        for campo in campos_editables:
            control = controles[campo.clave]
            respuesta[campo.clave] = control.currentData() if campo.tipo == 'opcion' else control.text()
        return {campo.clave: respuesta[campo.clave] for campo in lista if campo.visible(respuesta)}

    def activar_edicion(*_):
        accion.setCurrentIndex(accion.findData('editar'))
        modo = controles['modo'].currentData() if 'modo' in controles else 'linea'
        for campo in campos_editables:
            if campo.clave in ('nombre', 'modo', 'cotas_alturas'):
                continue
            controles[campo.clave].setEnabled((modo in ('cara', 'recinto')) == (campo.clave == 'distancia'))

    for campo in campos_editables:
        control = controles[campo.clave]
        if campo.tipo == 'opcion':
            control.currentIndexChanged.connect(activar_edicion)
        else:
            control.textChanged.connect(activar_edicion)
    if campos_editables:
        activar_edicion()
        accion.setCurrentIndex(accion.findData('conservar'))

    def aceptar():
        try:
            if accion.currentData() in ('editar', 'invertir'):
                from .vistas_edicion import normalizar
                normalizar(entidad, leer())
        except ValueError as motivo:
            error.setText(str(motivo))
            return
        cuadro.accept()

    botones.accepted.disconnect(cuadro.accept)
    botones.accepted.connect(aceptar)
    cuadro.resize(650, 560 if campos_editables else 300)
    return cuadro, leer


def mostrar(ctx, entidad):
    cuadro, leer = formulario(ctx, entidad)
    if cuadro.exec() == 1:
        aplicar(ctx, entidad, leer())
    return True
