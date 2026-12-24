# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: elección gráfica de lados del recinto, sin escribir hasta colocar la serie.
from .compat import require_document


def formulario(contexto, entidad):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPainter, QPen, QColor
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QWidget, QListWidget, QListWidgetItem, QLineEdit, QFormLayout, QHBoxLayout, QLabel
    from .bim_dialogs import crear_dialogo as _dialog
    from .architectural import metadata
    from .vistas_estado import contexto as leer
    from .vistas_recinto import tramos

    lista = tramos(leer(require_document(contexto).doc), metadata(entidad)['id'])
    cuadro, disposicion, botones = _dialog(
        contexto, 'ARQBIM-CTEX — Alzados interiores de recinto',
        'Elija los lados numerados en el contorno interior. Después coloque la serie en el dibujo.')
    casillas = QListWidget()
    casillas.setObjectName('recinto_tramos')
    for i, tramo in enumerate(lista):
        texto = f"{i + 1} · {tramo['longitud']:.3f} m"
        if tramo['motivo']:
            texto += ' · ' + tramo['motivo']
        item = QListWidgetItem(texto)
        item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
        item.setCheckState(Qt.Checked if tramo['disponible'] else Qt.Unchecked)
        if not tramo['disponible']:
            item.setFlags(item.flags() & ~Qt.ItemIsEnabled)
        casillas.addItem(item)

    class Plano(QWidget):
        def __init__(self):
            super().__init__()
            self.setMinimumSize(360, 300)

        def paintEvent(self, _evento):
            pintor = QPainter(self)
            pintor.setRenderHint(QPainter.Antialiasing)
            pintor.fillRect(self.rect(), QColor('#fafafa'))
            puntos = [p for t in lista for p in (t['a'], t['b'])]
            xmin, xmax = min(p[0] for p in puntos), max(p[0] for p in puntos)
            ymin, ymax = min(p[1] for p in puntos), max(p[1] for p in puntos)
            from .escala_dibujo import escala as _escala
            escala = _escala(self.width() - 70, self.height() - 70, xmax - xmin, ymax - ymin)
            if escala is None:
                return

            def xy(p):
                return QPointF(35 + (p[0] - xmin) * escala, self.height() - 35 - (p[1] - ymin) * escala)

            for i, tramo in enumerate(lista):
                elegido = casillas.item(i).checkState() == Qt.Checked
                pintor.setPen(QPen(QColor('#1565c0' if elegido else '#999999'), 3 if elegido else 1))
                a, b = xy(tramo['a']), xy(tramo['b'])
                pintor.drawLine(a, b)
                medio = (a + b) / 2
                pintor.drawText(medio + QPointF(4, -5), str(i + 1))

    plano = Plano()
    casillas.itemChanged.connect(lambda _item: plano.update())
    fila = QHBoxLayout()
    fila.addWidget(plano)
    fila.addWidget(casillas)
    disposicion.addLayout(fila)
    campos = QFormLayout()
    distancia = QLineEdit('1.5')
    separacion = QLineEdit('2')
    distancia.setObjectName('recinto_distancia')
    separacion.setObjectName('recinto_separacion')
    campos.addRow('Distancia del observador a la pared (m)', distancia)
    campos.addRow('Separación entre dibujos (m, mínimo 2)', separacion)
    disposicion.addLayout(campos)
    aviso = QLabel()
    aviso.setWordWrap(True)
    disposicion.addWidget(aviso)
    disposicion.addWidget(botones)

    def valores():
        return {'indices': [i for i in range(len(lista)) if casillas.item(i).checkState() == Qt.Checked],
                'distancia': distancia.text(), 'separacion': separacion.text()}

    def aceptar():
        from .vistas_recinto import preparar
        try:
            preparar(contexto, entidad, (0, 0), **valores())
        except ValueError as error:
            aviso.setText(str(error))
            return
        cuadro.accept()

    botones.accepted.disconnect(cuadro.accept)
    botones.accepted.connect(aceptar)
    cuadro._arq = {'tramos': casillas, 'distancia': distancia, 'separacion': separacion, 'aviso': aviso}
    cuadro.resize(880, 560)
    return cuadro, valores
