# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha de escaleras con geometría compartida, vista previa y comprobaciones orientativas.
from copy import deepcopy
from itertools import pairwise

from . import escaleras, perfiles


def formulario(ctx, valores):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import (
        QCheckBox,
        QDialog,
        QDialogButtonBox,
        QFormLayout,
        QLabel,
        QLineEdit,
        QMessageBox,
        QScrollArea,
        QSpinBox,
        QVBoxLayout,
        QWidget,
    )

    from .bim_dialogs import _choice, _parent, _spin

    inicial = escaleras.normalizar(deepcopy(valores))
    ficha = QDialog(_parent(ctx))
    ficha.setWindowTitle('Escalera — geometría y planta')
    ficha.resize(620, 700)
    exterior = QVBoxLayout(ficha)
    contenido = QWidget()
    principal = QVBoxLayout(contenido)
    desplazamiento = QScrollArea()
    desplazamiento.setWidgetResizable(True)
    desplazamiento.setWidget(contenido)
    exterior.addWidget(desplazamiento)
    principal.addWidget(QLabel(f"Planta: {inicial.get('level', 'Nivel activo')} · Cota de arranque: {inicial['base']:.3f} m"))
    campos = QFormLayout()
    controles = {}
    for clave, etiqueta in [('stair_type', 'Forma'), ('use', 'Uso')]:
        opciones = escaleras.TIPOS if clave == 'stair_type' else escaleras.USOS
        controles[clave] = _choice([(titulo, valor) for valor, titulo in opciones.items()], inicial[clave])
        campos.addRow(etiqueta, controles[clave])
        if clave == 'use' and not perfiles.incluye(perfiles.perfil_activo(), perfiles.TERMICO):
            controles[clave].hide()
            campos.labelForField(controles[clave]).hide()
    for clave, titulo in [('width', 'Anchura del tramo'), ('rise', 'Desnivel total'),
                          ('going', 'Huella'), ('landing', 'Fondo de meseta'),
                          ('gap', 'Ojo entre tramos'), ('waist', 'Espesor de losa')]:
        control = _spin(inicial[clave])
        control.setRange(0 if clave == 'gap' else 0.001, 10000)
        controles[clave] = control
        campos.addRow(titulo + ' (m)', control)
    peldaños = QSpinBox()
    peldaños.setRange(2, escaleras.MAX_CONTRAHUELLAS)
    peldaños.setValue(inicial['risers'])
    controles['risers'] = peldaños
    campos.addRow('Contrahuellas (número)', peldaños)
    controles['name'] = QLineEdit(inicial['name'])
    campos.addRow('Nombre', controles['name'])
    for clave, titulo in [('mirrored', 'Giro a la derecha'), ('public', 'Zona pública'),
                          ('lift', 'Ascensor alternativo disponible')]:
        control = QCheckBox(titulo)
        control.setChecked(inicial[clave])
        controles[clave] = control
        campos.addRow(control)
        if clave in ('public', 'lift') and not perfiles.incluye(perfiles.perfil_activo(), perfiles.TERMICO):
            control.hide()
    principal.addLayout(campos)
    calculadas = QLabel()
    principal.addWidget(calculadas)
    aviso = QLabel()
    aviso.setWordWrap(True)
    principal.addWidget(aviso)

    def leer():
        nuevos = deepcopy(inicial)
        for clave, control in controles.items():
            if clave in ('stair_type', 'use'):
                nuevos[clave] = control.currentData()
            elif clave in ('mirrored', 'public', 'lift'):
                nuevos[clave] = control.isChecked()
            elif clave == 'name':
                nuevos[clave] = control.text()
            else:
                nuevos[clave] = control.value()
        return escaleras.normalizar(nuevos)

    class Vista(QWidget):
        def paintEvent(self, evento):
            pintor = QPainter(self)
            pintor.fillRect(self.rect(), QColor('white'))
            try:
                datos = leer()
                locales = {**datos, 'position': [0, 0], 'rotation': 0}
                trazos = [{'points': [escaleras.a_planta(locales, p) for p in trazo['points']],
                           'closed': trazo['closed']} for trazo in escaleras.simbolo(datos)]
                puntos = [p for trazo in trazos for p in trazo['points']]
                xmin, xmax = min(p[0] for p in puntos), max(p[0] for p in puntos)
                ymin, ymax = min(p[1] for p in puntos), max(p[1] for p in puntos)
                escala = min((self.width() - 30) / (xmax - xmin), (self.height() - 30) / (ymax - ymin))
                pintor.translate(15 - xmin * escala, self.height() - 15 + ymin * escala)
                pintor.scale(escala, -escala)
                pintor.setPen(QPen(QColor('#34495e'), 1 / escala))
                from PySide6.QtCore import QPointF
                for trazo in trazos:
                    puntos = trazo['points']
                    if trazo['closed']:
                        puntos = [*puntos, puntos[0]]
                    for a, b in pairwise(puntos):
                        pintor.drawLine(QPointF(*a), QPointF(*b))
                pintor.setPen(QPen(QColor('red'), 2 / escala))
                largo = 5 / escala
                pintor.drawLine(QPointF(-largo, -largo), QPointF(largo, largo))
                pintor.drawLine(QPointF(-largo, largo), QPointF(largo, -largo))
            except ValueError:
                pintor.resetTransform()
                pintor.drawText(self.rect(), Qt.AlignCenter, 'Revise las medidas de la escalera')

    vista = Vista()
    vista.setMinimumSize(300, 180)
    principal.addWidget(vista)
    principal.removeWidget(aviso)
    principal.addWidget(aviso)

    def actualizar(*_):
        try:
            datos = leer()
            calculadas.setText(f"Contrahuella: {escaleras.contrahuella(datos):.4f} m · Tramos: {escaleras.tramos(datos)}")
            if perfiles.incluye(perfiles.perfil_activo(), perfiles.TERMICO):
                aviso.setText('DB-SUA: comprobación parcial y orientativa. No certifica el cumplimiento.\n' +
                              '\n'.join(f'{titulo}: {estado}' for titulo, _v, _l, estado in escaleras.comprobaciones(datos)))
            else:
                aviso.clear()
        except ValueError as error:
            calculadas.setText(str(error))
            aviso.clear()
        vista.update()

    for control in controles.values():
        if hasattr(control, 'valueChanged'):
            control.valueChanged.connect(actualizar)
        elif hasattr(control, 'currentIndexChanged'):
            control.currentIndexChanged.connect(actualizar)
        elif hasattr(control, 'toggled'):
            control.toggled.connect(actualizar)
        else:
            control.textChanged.connect(actualizar)
    botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)

    def aceptar():
        try:
            leer()
        except ValueError as error:
            QMessageBox.warning(ficha, 'Escalera', str(error))
            return
        ficha.accept()

    botones.accepted.connect(aceptar)
    botones.rejected.connect(ficha.reject)
    exterior.addWidget(botones)
    ficha._arq = controles
    actualizar()
    return ficha, leer
