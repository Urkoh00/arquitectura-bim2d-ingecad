# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cámara editable y recorrido provisional en una vista geométrica, sin escribir hasta Aplicar.
from copy import deepcopy

from PySide6.QtCore import QPointF, QRectF, Qt, QSignalBlocker, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QComboBox, QDialogButtonBox, QFormLayout, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QScrollArea, QWidget)

from .compat import require_document
from .perspectiva_edicion import EscenaPrevia, campos, normalizar, recorrido, valores


class PreviaCamara(QWidget):
    def __init__(self, mover, padre=None):
        super().__init__(padre)
        self.mover = mover
        self.datos = None
        self.segmentos = []
        self.pulsado = None
        self.setMinimumSize(320, 260)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setToolTip('Clic para navegar. W/S avanzar; A/D lateral; flechas para mirar; rueda para avanzar.')

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.fillRect(self.rect(), QColor('white'))
        if self.datos is None:
            return
        ancho = self.datos['perspectiva']['ancho_marco']
        alto = self.datos['perspectiva']['alto_marco']
        from .escala_dibujo import escala as _escala
        escala = _escala(self.width() - 20, self.height() - 20, ancho, alto)
        if escala is None:
            return
        x0 = (self.width() - ancho * escala) / 2
        y0 = (self.height() - alto * escala) / 2
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.setPen(QPen(QColor('#a0a0a0'), 1))
        pintor.drawRect(QRectF(x0, y0, ancho * escala, alto * escala))
        pintor.setPen(QPen(QColor('#374957'), 1))
        for inicial, final in self.segmentos:
            puntos = [QPointF(x0 + p[0] * escala, y0 + (alto - p[1]) * escala)
                      for p in (inicial, final)]
            pintor.drawLine(*puntos)

    def keyPressEvent(self, evento):
        acciones = {Qt.Key_W: 'avanzar', Qt.Key_S: 'retroceder', Qt.Key_A: 'izquierda',
                    Qt.Key_D: 'derecha', Qt.Key_Left: 'girar_izquierda',
                    Qt.Key_Right: 'girar_derecha', Qt.Key_Up: 'mirar_arriba',
                    Qt.Key_Down: 'mirar_abajo'}
        if evento.key() in acciones:
            self.mover(acciones[evento.key()])
            evento.accept()
        else:
            super().keyPressEvent(evento)

    def wheelEvent(self, evento):
        delta = evento.angleDelta().y() or evento.pixelDelta().y()
        if not delta:
            evento.ignore()
            return
        self.mover('avanzar' if delta > 0 else 'retroceder')
        evento.accept()

    def mousePressEvent(self, evento):
        self.setFocus()
        if evento.button() == Qt.LeftButton:
            self.pulsado = evento.position()

    def mouseMoveEvent(self, evento):
        if self.pulsado is None or not evento.buttons() & Qt.LeftButton:
            return
        cambio = evento.position() - self.pulsado
        self.pulsado = evento.position()
        if cambio.x():
            self.mover('girar_derecha' if cambio.x() > 0 else 'girar_izquierda',
                       min(45, abs(cambio.x()) * .3))
        if cambio.y():
            self.mover('mirar_abajo' if cambio.y() > 0 else 'mirar_arriba',
                       min(45, abs(cambio.y()) * .3))

    def mouseReleaseEvent(self, evento):
        self.pulsado = None


def formulario(contexto, ancla):
    from .bim_dialogs import crear_dialogo as _dialog
    from .architectural import metadata
    from .vistas_estado import contexto as leer_modelo

    dibujo = require_document(contexto).doc
    lista, iniciales = campos(dibujo, metadata(ancla))
    originales = deepcopy(iniciales)
    # Una sola lectura del modelo al abrir; el recorrido usa sus caras ya calculadas.
    escena = EscenaPrevia(leer_modelo(dibujo)['elementos'])
    cuadro, disposicion, botones = _dialog(
        contexto, 'ARQBIM-CTEX — Editar cámara',
        'Navegue en la vista previa y aplique para guardar. Cancelar conserva la cámara. '
        'El dibujo colocado mantiene su identidad e inserción; perspectiva sin escala.',
    )
    cuerpo = QHBoxLayout()
    soporte = QWidget()
    datos_formulario = QFormLayout(soporte)
    controles = {}
    for campo in lista:
        if campo.tipo == 'opcion':
            control = QComboBox()
            for texto, valor in campo.opciones_de(iniciales):
                control.addItem(texto, valor)
            control.setCurrentIndex(control.findData(iniciales[campo.clave]))
        else:
            control = QLineEdit(str(iniciales[campo.clave]))
        control.setObjectName('camara_' + campo.clave)
        controles[campo.clave] = control
        datos_formulario.addRow(campo.titulo, control)
    paso = QLineEdit('0.25')
    paso.setObjectName('camara_paso')
    datos_formulario.addRow('Paso del recorrido (m)', paso)
    reiniciar = QPushButton('Restablecer cámara inicial')
    datos_formulario.addRow(reiniciar)
    desplazar = QScrollArea()
    desplazar.setWidgetResizable(True)
    desplazar.setWidget(soporte)
    cuerpo.addWidget(desplazar, 4)
    derecha = QWidget()
    from PySide6.QtWidgets import QVBoxLayout
    derecha_layout = QVBoxLayout(derecha)
    aviso = QLabel('Previsualización de aristas · SIN ESCALA\n'
                   'Clic dentro: W/S avanzar, A/D lateral, flechas mirar. Arrastre para orientar.')
    aviso.setWordWrap(True)
    derecha_layout.addWidget(aviso)
    error = QLabel()
    error.setWordWrap(True)

    def leer():
        accion = controles['accion'].currentData()
        if accion != 'editar':
            return {'accion': accion}
        return {campo.clave: (controles[campo.clave].currentData() if campo.tipo == 'opcion'
                              else controles[campo.clave].text()) for campo in lista}

    def escribir(cambios):
        for clave, valor in cambios.items():
            if clave not in controles or clave == 'accion':
                continue
            control = controles[clave]
            bloqueo = QSignalBlocker(control)
            if isinstance(control, QComboBox):
                control.setCurrentIndex(control.findData(valor))
            else:
                control.setText(str(valor))
            del bloqueo

    def navegar(accion, grados=5):
        try:
            actuales = normalizar(ancla, {**leer(), 'accion': 'editar'})
            cambios = recorrido(actuales, accion, paso=paso.text(), grados=grados)
            siguientes = normalizar(ancla, {**valores(actuales), **cambios})
            escribir(valores(siguientes))
            cambiado()
        except ValueError as motivo:
            error.setText(str(motivo))

    previa = PreviaCamara(navegar)
    derecha_layout.addWidget(previa, 1)
    botones_recorrido = QHBoxLayout()
    for titulo, accion in (('Avanzar', 'avanzar'), ('Retroceder', 'retroceder'),
                           ('Izquierda', 'izquierda'), ('Derecha', 'derecha')):
        boton = QPushButton(titulo)
        boton.clicked.connect(lambda _marcado=False, orden=accion: navegar(orden))
        botones_recorrido.addWidget(boton)
    derecha_layout.addLayout(botones_recorrido)
    cuerpo.addWidget(derecha, 6)
    disposicion.addLayout(cuerpo, 1)
    disposicion.addWidget(error)
    disposicion.addWidget(botones)
    botones.button(QDialogButtonBox.Ok).setText('Aplicar')
    temporizador = QTimer(cuadro)
    temporizador.setSingleShot(True)
    temporizador.setInterval(70)

    def previsualizar():
        try:
            actuales = normalizar(ancla, {**leer(), 'accion': 'editar'})
            segmentos = escena.segmentos(actuales)
            previa.datos = actuales
            previa.segmentos = segmentos
            previa.update()
            error.clear()
            botones.button(QDialogButtonBox.Ok).setEnabled(True)
        except (ValueError, ArithmeticError) as motivo:
            error.setText(str(motivo))
            botones.button(QDialogButtonBox.Ok).setEnabled(controles['accion'].currentData() != 'editar')

    def cambiado(*_):
        controles['accion'].setCurrentIndex(controles['accion'].findData('editar'))
        temporizador.start()

    def restablecer():
        escribir(originales)
        cambiado()

    def aceptar():
        try:
            if leer()['accion'] == 'editar':
                normalizar(ancla, leer())
        except ValueError as motivo:
            error.setText(str(motivo))
            return
        cuadro.accept()

    for clave, control in controles.items():
        if clave == 'accion':
            control.currentIndexChanged.connect(lambda _i: temporizador.start())
        elif isinstance(control, QComboBox):
            control.currentIndexChanged.connect(cambiado)
        else:
            control.textChanged.connect(cambiado)
    reiniciar.clicked.connect(restablecer)
    temporizador.timeout.connect(previsualizar)
    botones.accepted.disconnect(cuadro.accept)
    botones.accepted.connect(aceptar)
    cuadro._arq = {**controles, 'previa': previa, 'error': error, 'paso': paso,
                   'restablecer': reiniciar, 'temporizador': temporizador}
    cuadro.resize(1160, 680)
    previsualizar()
    return cuadro, leer
