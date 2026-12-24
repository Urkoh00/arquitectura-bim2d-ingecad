# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: gestor de vistas con estado, selección, ficha, actualización y borrado reversible.
from core.commands import Command

from .architectural import metadata, reenlazar
from .compat import require_document
from .vistas_edicion import comprobar_edicion, fuente


def inventario(contexto):
    from .vistas_estado import estados

    filas = []
    for ancla, datos, diagnostico in estados(require_document(contexto).doc):
        referencia = datos.get('guia_recinto', {}).get('space_id', '')
        modo = ('Interior de recinto' if referencia else 'Cara de muro' if 'guia_cara' in datos
                else 'Edificio' if 'guia_edificio' in datos
                else 'Cámara' if datos['tipo'] == 'perspectiva' else 'Línea libre')
        filas.append({'ancla': ancla, 'id': datos['id'], 'nombre': datos['nombre'],
                      'tipo': datos['tipo'], 'modo': modo, 'referencia': referencia,
                      'estado': diagnostico['estado'], 'motivo': diagnostico['motivo']})
    return sorted(filas, key=lambda fila: (fila['tipo'], fila['nombre'], fila['id']))


def localizar(contexto, identidad):
    candidatos = [f['ancla'] for f in inventario(contexto) if f['id'] == identidad]
    if len(candidatos) != 1:
        raise ValueError('Vista inexistente o con identidad duplicada')
    return fuente(require_document(contexto).doc, candidatos[0])


class RetirarVista(Command):
    name = 'ARQ eliminar vista'
    needs_regen = True

    def __init__(self, ancla):
        self.ancla = ancla
        self.entidades = None
        self.grupos = {}
        self.externos = {}

    def do(self, documento):
        dibujo = documento.doc
        comprobar_edicion(dibujo, self.ancla)
        if self.entidades is None:
            identidad = metadata(self.ancla)['id']
            self.entidades = [e for e in dibujo.modelspace()
                              if e is self.ancla or (metadata(e) or {}).get('view_id') == identidad]
            for nombre in ('ARQVISTA_' + identidad, 'ARQGUIA_' + identidad):
                if nombre in dibujo.groups:
                    self.grupos[nombre] = list(dibujo.groups.get(nombre))
            propias = set(self.entidades)
            self.externos = {nombre: list(grupo) for nombre, grupo in dibujo.groups
                             if nombre not in self.grupos and propias.intersection(grupo)}
        for nombre, entidades in self.externos.items():
            dibujo.groups.get(nombre).set_data([e for e in entidades if e not in self.entidades])
        for nombre in self.grupos:
            dibujo.groups.delete(nombre)
        for entidad in self.entidades:
            dibujo.modelspace().unlink_entity(entidad)
        documento.dirty = True

    def undo(self, documento):
        for entidad in self.entidades:
            reenlazar(documento.doc.modelspace(), entidad)
        for nombre, entidades in self.grupos.items():
            documento.doc.groups.new(nombre).set_data(entidades)
        for nombre, entidades in self.externos.items():
            documento.doc.groups.get(nombre).set_data(entidades)
        documento.dirty = True


def actuar(contexto, identidad, accion):
    from .transactions import SafeArchitecturalCommand
    from .vistas_arq import actualizar

    ancla = localizar(contexto, identidad)
    dibujo = require_document(contexto).doc
    if accion in ('dibujo', 'guia'):
        nombre = ('ARQVISTA_' if accion == 'dibujo' else 'ARQGUIA_') + identidad
        if nombre not in dibujo.groups:
            raise ValueError('La vista no tiene ese grupo; actualícela para reconstruirlo')
        contexto.select(list(dibujo.groups.get(nombre)))
        return
    comprobar_edicion(dibujo, ancla)
    if accion == 'actualizar':
        return actualizar(contexto, identificadores=[identidad])
    if accion == 'eliminar':
        contexto.execute(SafeArchitecturalCommand('ARQ eliminar vista', [RetirarVista(ancla)]))
        return
    if accion == 'ficha':
        from .vistas_ficha import mostrar
        return mostrar(contexto, ancla)
    raise ValueError('Acción de gestor desconocida')


def formulario(contexto):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QAbstractItemView, QDialogButtonBox, QHBoxLayout,
                                   QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QLabel)
    from .bim_dialogs import crear_dialogo as _dialog

    cuadro, disposicion, botones = _dialog(
        contexto, 'ARQBIM-CTEX — Vistas del proyecto',
        'Seleccione una vista. La guía está en planta; el dibujo conserva su colocación y sus notas.')
    botones.setStandardButtons(QDialogButtonBox.Close)
    buscar = QLineEdit()
    buscar.setPlaceholderText('Filtrar por nombre, tipo, recinto o estado')
    tabla = QTableWidget(0, 4)
    tabla.setHorizontalHeaderLabels(['Nombre', 'Tipo', 'Definición', 'Estado'])
    tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
    tabla.setSelectionMode(QAbstractItemView.SingleSelection)
    tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tabla.setObjectName('gestor_vistas')
    aviso = QLabel()
    aviso.setWordWrap(True)
    acciones = QHBoxLayout()
    controles = {}
    for clave, titulo in (('dibujo', 'Seleccionar dibujo'), ('guia', 'Seleccionar guía'),
                           ('ficha', 'Editar vista'), ('actualizar', 'Actualizar'),
                           ('eliminar', 'Eliminar vista')):
        boton = QPushButton(titulo)
        boton.setObjectName('gestor_' + clave)
        boton.setEnabled(False)
        acciones.addWidget(boton)
        controles[clave] = boton
    disposicion.addWidget(buscar)
    disposicion.addWidget(tabla)
    disposicion.addLayout(acciones)
    disposicion.addWidget(aviso)
    disposicion.addWidget(botones)

    def identidad():
        fila = tabla.currentRow()
        return tabla.item(fila, 0).data(Qt.UserRole) if fila >= 0 else None

    def recargar():
        anterior = identidad()
        filas = inventario(contexto)
        filtro = buscar.text().casefold()
        filas = [f for f in filas if filtro in ' '.join(str(v) for k, v in f.items()
                                                     if k != 'ancla').casefold()]
        tabla.blockSignals(True)
        tabla.setRowCount(len(filas))
        tabla.clearSelection()
        tabla.setCurrentCell(-1, -1)
        for i, fila in enumerate(filas):
            for j, clave in enumerate(('nombre', 'tipo', 'modo', 'estado')):
                celda = QTableWidgetItem(fila[clave])
                celda.setData(Qt.UserRole, fila['id'])
                celda.setToolTip(fila['motivo'] or fila['referencia'] or fila['id'])
                tabla.setItem(i, j, celda)
            if fila['id'] == anterior:
                tabla.setCurrentCell(i, 0)
        tabla.resizeColumnsToContents()
        tabla.blockSignals(False)
        seleccion()

    def seleccion():
        elegida = identidad()
        for boton in controles.values():
            boton.setEnabled(elegida is not None)
        fila = tabla.currentRow()
        aviso.setText(tabla.item(fila, 0).toolTip() if fila >= 0 else 'Seleccione una vista de la lista')

    def ejecutar(accion):
        elegida = identidad()
        if elegida is None:
            return
        if accion == 'eliminar':
            from PySide6.QtWidgets import QMessageBox
            respuesta = QMessageBox.question(cuadro, 'Eliminar vista',
                                             '¿Eliminar el dibujo y su guía? Las notas independientes se conservan.',
                                             QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if respuesta != QMessageBox.Yes:
                return
        try:
            actuar(contexto, elegida, accion)
            if accion in ('dibujo', 'guia'):
                cuadro.accept()
                return
            recargar()
            seleccion()
        except (ValueError, RuntimeError) as error:
            aviso.setText(str(error))

    for clave, boton in controles.items():
        boton.clicked.connect(lambda _marcado=False, accion=clave: ejecutar(accion))
    buscar.textChanged.connect(recargar)
    tabla.itemSelectionChanged.connect(seleccion)
    recargar()
    seleccion()
    cuadro.resize(1000, 480)
    cuadro._arq = {'tabla': tabla, 'buscar': buscar, 'aviso': aviso, **controles}
    return cuadro


def mostrar(contexto, *_argumentos):
    formulario(contexto).exec()
