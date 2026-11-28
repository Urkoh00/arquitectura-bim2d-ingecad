# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: selector de mobiliario con medidas y vista previa de los trazos del catálogo.
from . import muebles_catalogo


def formulario(ctx, valores):
    """La ficha devuelve parámetros; no modifica el dibujo ni crea entidades CAD."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPainterPath, QPen
    from PySide6.QtWidgets import (
        QComboBox, QDoubleSpinBox, QFormLayout, QGraphicsItem, QGraphicsScene, QGraphicsView,
    )
    from .bim_dialogs import _dialog

    dialogo, layout, botones = _dialog(
        ctx, 'Arquitectura — Biblioteca de amueblado 2D',
        'Medidas en metros. Punto base: esquina inferior izquierda; giro antihorario. '
        'La mesa incluye las sillas en su ancho y fondo. Para armarios empotrados, use ARMARIOBIM.')
    formulario = QFormLayout()
    layout.addLayout(formulario)
    tipo = QComboBox()
    for identificador, nombre, familia, *_ in muebles_catalogo.CATALOGO:
        tipo.addItem(familia + ' — ' + nombre, identificador)
    tipo.setCurrentIndex(tipo.findData(valores['furniture_type']))
    formulario.addRow('Pieza', tipo)
    controles = {}
    for clave, etiqueta, minimo, maximo in (
        ('width', 'Ancho total (m)', 0.001, 1000),
        ('depth', 'Fondo total (m)', 0.001, 1000),
        ('rotation', 'Giro (°)', -36000, 36000),
        ('base', 'Cota (m)', -10000, 10000),
    ):
        control = QDoubleSpinBox()
        control.setDecimals(6)
        control.setRange(minimo, maximo)
        control.setValue(valores[clave])
        control.setKeyboardTracking(False)
        controles[clave] = control
        formulario.addRow(etiqueta, control)
    class VistaSimbolo(QGraphicsView):
        def resizeEvent(self, evento):
            super().resizeEvent(evento)
            # La ficha cambia de tamaño después de construir el layout. El
            # encuadre se repite entonces para no recortar el símbolo al abrir.
            if not self.sceneRect().isEmpty():
                self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)

    escena = QGraphicsScene(dialogo)
    vista = VistaSimbolo(escena)
    vista.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    vista.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    vista.setMinimumSize(400, 260)
    vista.setBackgroundBrush(Qt.white)
    layout.addWidget(vista)

    def leer():
        datos = muebles_catalogo.definicion(tipo.currentData())
        datos.update({clave: control.value() for clave, control in controles.items()})
        return muebles_catalogo.validar(datos)

    def dibujar():
        escena.clear()
        pluma = QPen(Qt.black)
        pluma.setCosmetic(True)
        pluma.setWidth(0)
        for trazo in muebles_catalogo.simbolo(leer()):
            camino = QPainterPath()
            camino.moveTo(trazo['points'][0][0], -trazo['points'][0][1])
            for x, y in trazo['points'][1:]:
                camino.lineTo(x, -y)
            if trazo['closed']:
                camino.closeSubpath()
            escena.addPath(camino, pluma)
        limite = escena.itemsBoundingRect()
        margen = max(limite.width(), limite.height()) * 0.08
        escena.setSceneRect(limite.adjusted(-margen, -margen, margen, margen))
        # El aspa pertenece a la imagen de elección, no a la geometría del
        # componente. Conserva su tamaño en pantalla sin alterar el encuadre.
        aspa = QPainterPath()
        aspa.moveTo(-5, -5)
        aspa.lineTo(5, 5)
        aspa.moveTo(-5, 5)
        aspa.lineTo(5, -5)
        pluma_aspa = QPen(Qt.red)
        pluma_aspa.setWidth(2)
        pluma_aspa.setCosmetic(True)
        marca = escena.addPath(aspa, pluma_aspa)
        marca.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        marca.setData(0, 'punto_insercion')
        marca.setZValue(10)
        vista.fitInView(escena.sceneRect(), Qt.KeepAspectRatio)

    def cambiar_tipo():
        datos = muebles_catalogo.definicion(tipo.currentData())
        for clave in ('width', 'depth'):
            controles[clave].setValue(datos[clave])
        dibujar()

    tipo.currentIndexChanged.connect(cambiar_tipo)
    for control in controles.values():
        control.valueChanged.connect(dibujar)
    layout.addWidget(botones)
    dialogo._arq = {**controles, 'tipo': tipo, 'escena': escena, 'vista': vista}
    dialogo.resize(650, 600)
    dibujar()
    return dialogo, leer
