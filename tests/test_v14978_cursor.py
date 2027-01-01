# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las dos entradas del recorrido reciben el mismo movimiento sin mover el puntero global.
from PySide6.QtCore import QPointF
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication, QWidget

from tests.ventana_opciones_v14973 import posicionar_cursor


def test_dos_posiciones_iguales_entregan_dos_eventos_sin_interferir_con_otras_ventanas():
    aplicacion = QApplication.instance() or QApplication([])

    class Vista(QWidget):
        def __init__(self):
            super().__init__()
            self.movimientos = []
            self.setMouseTracking(True)

        def mouseMoveEvent(self, evento):
            self.movimientos.append(QPointF(evento.position()))

    vista = Vista()
    vista.resize(500, 400)
    vista.show()
    aplicacion.processEvents()
    vista.movimientos.clear()
    posicion_anterior = QCursor.pos()
    try:
        posicionar_cursor(vista)
        posicionar_cursor(vista)
        assert vista.movimientos == [QPointF(320, 200), QPointF(320, 200)]
        assert QCursor.pos() == posicion_anterior
    finally:
        vista.close()
