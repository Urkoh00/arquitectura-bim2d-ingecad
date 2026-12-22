# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: panel de AYUDAARQ con el resultado real, clics numerados y parámetros del ejemplo.
# Importa PySide6 en cabecera: impórtelo solo dentro de funciones protegidas por
# bim_dialogs.available() (AYUDAARQ/-AYUDAARQ deben funcionar sin ventana).
import html

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QTextDocument
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from .ayuda_esquemas import generar
from .perfiles import perfil_activo
from .incidencias_ejecucion import ERRORES_ORDEN


class _Lienzo(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.datos = None
        self.aumento = 1.0
        self.desplazamiento = QPointF()
        self.ultimo_arrastre = None
        self.setMinimumSize(280, 180)
        self.setAccessibleName('Esquema de la orden: resultado y clics numerados')
        self.setToolTip('Rueda: ampliar; arrastrar: desplazar; doble clic: encajar')

    def encajar(self):
        self.aumento = 1.0
        self.desplazamiento = QPointF()
        self.update()

    def wheelEvent(self, evento):
        anterior = self.aumento
        self.aumento = max(0.5, min(16.0, anterior * 1.2 ** (evento.angleDelta().y() / 120)))
        centro = QPointF(self.width() / 2, self.height() / 2)
        # Conservar el punto bajo el cursor permite leer una celda sin perderla al ampliar.
        factor = self.aumento / anterior
        self.desplazamiento = (evento.position() - centro
                               - (evento.position() - centro - self.desplazamiento) * factor)
        self.update()
        evento.accept()

    def mousePressEvent(self, evento):
        if evento.button() == Qt.LeftButton:
            self.ultimo_arrastre = evento.position()

    def mouseMoveEvent(self, evento):
        if self.ultimo_arrastre is not None:
            self.desplazamiento += evento.position() - self.ultimo_arrastre
            self.ultimo_arrastre = evento.position()
            self.update()

    def mouseReleaseEvent(self, evento):
        del evento
        self.ultimo_arrastre = None

    def mouseDoubleClickEvent(self, evento):
        del evento
        self.ultimo_arrastre = None
        self.encajar()

    def paintEvent(self, evento):
        del evento
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.fillRect(self.rect(), self.palette().base())
        datos = self.datos
        if datos is None:
            pintor.setPen(self.palette().text().color())
            pintor.drawText(self.rect().adjusted(16, 16, -16, -16),
                           Qt.AlignCenter | Qt.TextWordWrap,
                           'Elija una orden con esquema gráfico.')
            return
        puntos = [p for trazo in (*datos.trazos, *datos.anteriores) for p in trazo]
        puntos.extend(p for p, _ in datos.clics)
        puntos.extend(p for texto in datos.textos for p in texto.limites)
        if not puntos:
            return
        minimo_x = min(p[0] for p in puntos)
        maximo_x = max(p[0] for p in puntos)
        minimo_y = min(p[1] for p in puntos)
        maximo_y = max(p[1] for p in puntos)
        ancho = max(maximo_x - minimo_x, 0.5)
        alto = max(maximo_y - minimo_y, 0.5)
        from .escala_dibujo import escala as _escala
        escala = _escala(self.width() - 60, self.height() - 60, ancho, alto)
        if escala is None:
            return
        escala *= self.aumento
        centro_x = (minimo_x + maximo_x) / 2
        centro_y = (minimo_y + maximo_y) / 2

        def pantalla(punto):
            return QPointF(self.width() / 2 + (punto[0] - centro_x) * escala,
                           self.height() / 2 - (punto[1] - centro_y) * escala) + self.desplazamiento

        def dibujar_trazos(trazos, pluma):
            pintor.setPen(pluma)
            pintor.setBrush(Qt.NoBrush)
            for trazo in trazos:
                camino = QPainterPath(pantalla(trazo[0]))
                for punto in trazo[1:]:
                    camino.lineTo(pantalla(punto))
                pintor.drawPath(camino)

        anterior = QPen(QColor('#888888'), 1.2, Qt.DashLine)
        dibujar_trazos(datos.anteriores, anterior)
        dibujar_trazos(datos.trazos, QPen(self.palette().text().color(), 1.6))
        pintor.setPen(self.palette().text().color())
        for texto in datos.textos:
            fuente = self.font()
            fuente.setPointSizeF(max(0.1, texto.altura * escala * 72 / self.logicalDpiY()))
            documento = QTextDocument()
            documento.setDocumentMargin(0)
            documento.setDefaultFont(fuente)
            documento.setDefaultStyleSheet('body {color: ' + self.palette().text().color().name() + ';}')
            documento.setPlainText(texto.texto)
            if texto.ancho:
                documento.setTextWidth(texto.ancho * escala)
            else:
                documento.adjustSize()
            tamano = documento.size()
            columna = (texto.anclaje - 1) % 3
            fila = (texto.anclaje - 1) // 3
            pintor.save()
            pintor.translate(pantalla(texto.punto))
            pintor.rotate(-texto.rotacion)
            pintor.translate(-columna * tamano.width() / 2, -fila * tamano.height() / 2)
            documento.drawContents(pintor)
            pintor.restore()
        fuente = self.font()
        fuente.setPixelSize(12)
        fuente.setBold(True)
        pintor.setFont(fuente)
        for numero, (punto, _) in enumerate(datos.clics, 1):
            posicion = pantalla(punto)
            posicion += QPointF(0, -14)
            circulo = QRectF(posicion.x() - 10, posicion.y() - 10, 20, 20)
            pintor.setPen(QPen(self.palette().base().color(), 1))
            pintor.setBrush(self.palette().highlight())
            pintor.drawEllipse(circulo)
            pintor.setPen(self.palette().highlightedText().color())
            pintor.drawText(circulo, Qt.AlignCenter, str(numero))


class PanelEsquema(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.datos = None
        self.error = None
        self._cache = {}
        self.lienzo = _Lienzo(self)
        self.leyenda = QLabel(self)
        self.leyenda.setWordWrap(True)
        self.leyenda.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.leyenda.setAccessibleName('Pasos, parámetros y resultado del ejemplo')
        disposicion = QVBoxLayout(self)
        disposicion.setContentsMargins(0, 0, 0, 0)
        disposicion.addWidget(self.lienzo, 1)
        disposicion.addWidget(self.leyenda)

    def mostrar(self, orden):
        self.error = None
        clave = (orden, perfil_activo())
        try:
            if clave not in self._cache:
                self._cache[clave] = generar(orden)
            self.datos = self._cache[clave]
        except ERRORES_ORDEN as error:
            # Un ejemplo que falle no debe impedir consultar las opciones de la orden.
            self.datos = None
            self.error = f'{type(error).__name__}: {error}'
        self.lienzo.datos = self.datos
        self.lienzo.encajar()
        if self.datos is None:
            texto = ('No se pudo generar el ejemplo: ' + self.error if self.error
                     else 'Esta orden conserva su ayuda de texto; no tiene esquema en esta tanda.')
            self.leyenda.setText(html.escape(texto))
            return
        pasos = ' · '.join(f'<b>{i}.</b> {html.escape(t)}'
                           for i, (_, t) in enumerate(self.datos.clics, 1))
        opciones = ' · '.join(html.escape(t) for t in self.datos.opciones)
        self.leyenda.setText(f'{pasos}<br><b>Ejemplo:</b> {opciones}<br>'
                             f'<b>Resultado:</b> {html.escape(self.datos.resultado)}<br>'
                             'Rueda: ampliar · Arrastrar: desplazar · Doble clic: encajar')
