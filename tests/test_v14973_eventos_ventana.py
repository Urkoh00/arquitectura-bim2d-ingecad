# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el recorrido de ventanas libera los controles retirados como el bucle real de Qt.
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog, QLineEdit, QToolButton, QWidget
from shiboken6 import isValid
from views.command_line import CommandLine

from tests import test_fichas
from tests.ventana_opciones_v14973 import procesar_eventos, retirar_fichas_iniciales

qt = test_fichas.qt


def test_avisos_repetidos_no_retienen_botones_y_la_ultima_opcion_funciona(qt):
    linea = CommandLine()
    permanentes = set(linea.findChildren(QToolButton, 'command_option')) - set(linea.option_buttons)
    recibidas = []
    linea.submitted.connect(recibidas.append)
    try:
        for numero in range(40):
            linea.show_running('MURO', f'Punto {numero} [Ancho/Borrar/Cerrar]:')
            procesar_eventos(qt)
        assert set(linea.findChildren(QToolButton, 'command_option')) == permanentes | set(linea.option_buttons)
        linea.option_buttons[1].click()
        assert recibidas == ['B']
    finally:
        linea.deleteLater()
        procesar_eventos(qt)


def test_ficha_aceptada_se_lee_antes_de_liberarla_y_la_visible_se_conserva(qt):
    padre = QWidget()
    cerrada = QDialog(padre)
    campo = QLineEdit('valor validado', cerrada)
    abierta = QDialog(padre)
    abierta.show()
    QTimer.singleShot(0, cerrada.accept)
    try:
        assert cerrada.exec() == QDialog.Accepted
        assert campo.text() == 'valor validado'
        restantes = retirar_fichas_iniciales(qt, [cerrada, abierta])
        assert not isValid(cerrada)
        assert isValid(abierta) and abierta.isVisible()
        assert restantes == [abierta]
    finally:
        padre.deleteLater()
        procesar_eventos(qt)
