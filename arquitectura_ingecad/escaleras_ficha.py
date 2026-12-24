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

    from .bim_dialogs import selector as _choice, padre_dialogo as _parent, campo_longitud as _spin

    from .escalera_tools import comprobar

    # En la inserción por recorrido todavía no hay puntos: se enseña un tramo recto de muestra.
    inicial = comprobar(deepcopy(valores))
    por_dibujar = not inicial['path']
    ficha = QDialog(_parent(ctx))
    ficha.setWindowTitle('Escalera — geometría y planta')
    pantalla = ficha.screen().availableGeometry() if ficha.screen() is not None else None
    ficha.resize(660, min(900, pantalla.height() - 60) if pantalla is not None else 860)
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
    for clave, etiqueta in [('stair_type', 'Forma'), ('corner', 'Esquinas'), ('use', 'Uso')]:
        opciones = escaleras.LISTAS[clave][0]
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
    giro = _spin(inicial['turn'])
    giro.setSuffix(' °')
    giro.setDecimals(1)
    giro.setSingleStep(15.0)
    from .escaleras_caracol import GIRO_MAXIMO, GIRO_MINIMO, NUCLEO_MAXIMO
    giro.setRange(GIRO_MINIMO, GIRO_MAXIMO)
    controles['turn'] = giro
    campos.addRow('Giro total de la caracol', giro)
    nucleo = _spin(inicial['core'])
    nucleo.setRange(0.0, NUCLEO_MAXIMO)
    controles['core'] = nucleo
    campos.addRow('Radio del núcleo (m)', nucleo)
    compensar = _spin(inicial['winders'])
    compensar.setSuffix('')
    compensar.setDecimals(1)
    compensar.setSingleStep(1.0)
    compensar.setRange(0, 20)
    controles['winders'] = compensar
    campos.addRow('Compensados a cada lado de la esquina', compensar)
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
    for clave, titulo in [('handrail_inner', 'Pasamanos interior (izquierdo al subir, en las rectas)'),
                          ('handrail_outer', 'Pasamanos exterior (derecho al subir, en las rectas)'),
                          ('slab_hole', 'Hueco en el forjado de arriba')]:
        tabla = escaleras.LISTAS[clave][0]
        controles[clave] = _choice([(texto, valor) for valor, texto in tabla.items()], inicial[clave])
        campos.addRow(titulo, controles[clave])
    for clave, titulo, menor, mayor in [('handrail_height', 'Altura del pasamanos (m)', 0.5, 1.5),
                                        ('handrail_extend', 'Prolongación en los extremos (m)', 0.0, 1.0)]:
        control = _spin(inicial[clave])
        control.setRange(menor, mayor)
        controles[clave] = control
        campos.addRow(titulo, control)
    principal.addLayout(campos)
    calculadas = QLabel()
    principal.addWidget(calculadas)
    aviso = QLabel()
    aviso.setWordWrap(True)
    principal.addWidget(aviso)

    def leer():
        nuevos = deepcopy(inicial)
        for clave, control in controles.items():
            if clave in escaleras.LISTAS:
                nuevos[clave] = control.currentData()
            elif clave in ('mirrored', 'public', 'lift'):
                nuevos[clave] = control.isChecked()
            elif clave == 'name':
                nuevos[clave] = control.text()
            else:
                nuevos[clave] = control.value()
        if por_dibujar:
            return comprobar(nuevos)
        return escaleras.normalizar({**nuevos, 'path': inicial['path'] if nuevos['stair_type'] == 'trazado' else []})

    def muestra():
        """Lo que se dibuja: la escalera o, si falta su recorrido, una en L con las mismas medidas."""
        datos = leer()
        if datos['stair_type'] != 'trazado' or datos['path']:
            return datos
        return escaleras.normalizar({**datos, 'stair_type': 'l', 'risers': max(4, datos['risers'])})

    class Vista(QWidget):
        def paintEvent(self, evento):
            pintor = QPainter(self)
            pintor.fillRect(self.rect(), QColor('white'))
            try:
                datos = muestra()
                locales = {**datos, 'position': [0, 0], 'rotation': 0}
                trazos = [{'points': [escaleras.a_planta(locales, p) for p in trazo['points']],
                           'closed': trazo['closed']} for trazo in escaleras.simbolo(datos)]
                puntos = [p for trazo in trazos for p in trazo['points']]
                xmin, xmax = min(p[0] for p in puntos), max(p[0] for p in puntos)
                ymin, ymax = min(p[1] for p in puntos), max(p[1] for p in puntos)
                from .escala_dibujo import escala as _escala
                escala = _escala(self.width() - 30, self.height() - 30, xmax - xmin, ymax - ymin)
                if escala is None:
                    return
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
    vista.setMinimumSize(300, 220)
    principal.addWidget(vista)
    principal.removeWidget(aviso)
    principal.addWidget(aviso)

    def actualizar(*_):
        forma = controles['stair_type'].currentData()
        compensada = controles['corner'].currentData() == 'compensada'
        con_pasamanos = any(controles[k].currentData() != 'ninguno' for k in ('handrail_inner', 'handrail_outer'))
        caracol = forma == 'caracol'
        for clave, visible in (('corner', forma not in ('recta', 'caracol')),
                               ('winders', forma not in ('recta', 'caracol') and compensada),
                               ('landing', forma == 'u' and not compensada), ('gap', forma == 'u'),
                               ('going', not caracol), ('turn', caracol), ('core', caracol),
                               ('mirrored', forma in ('l', 'u', 'caracol')), ('handrail_height', con_pasamanos),
                               ('handrail_extend', con_pasamanos)):
            controles[clave].setVisible(visible)
            if campos.labelForField(controles[clave]) is not None:
                campos.labelForField(controles[clave]).setVisible(visible)
        try:
            datos = muestra()
            real = escaleras.huella(datos)
            texto = f"Contrahuella: {escaleras.contrahuella(datos):.4f} m · Huella: {real:.4f} m"
            texto += " · Tramos: " + " + ".join(map(str, escaleras.tramos(datos)))
            texto = texto.replace('.', ',')
            if forma == 'trazado' and not inicial['path']:
                texto += "\nAl aceptar, señale en el plano los puntos por los que pasa. El dibujo es una muestra en L."
            calculadas.setText(texto)
            if perfiles.incluye(perfiles.perfil_activo(), perfiles.TERMICO):
                aviso.setText('DB-SUA: comprobación parcial y orientativa. No certifica el cumplimiento.\n' +
                              '\n'.join(f'{titulo}: {estado}' + ('' if estado == 'CUMPLE' else f' · {valor} (límite {limite})')
                                        for titulo, valor, limite, estado in escaleras.comprobaciones(datos)))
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
