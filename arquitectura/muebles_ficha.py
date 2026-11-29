# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: galería por familias, propiedades y anclaje de la misma definición paramétrica.
from . import muebles_catalogo


def formulario(ctx, valores):
    """Solo devuelve datos: elegir o cancelar nunca inserta bloques ni cambia el documento."""
    from PySide6.QtCore import Qt, QSize
    from PySide6.QtGui import QPainterPath, QPen
    from PySide6.QtWidgets import (
        QComboBox,
        QDoubleSpinBox,
        QFormLayout,
        QGraphicsItem,
        QGraphicsScene,
        QGraphicsView,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QListWidget,
        QListWidgetItem,
        QVBoxLayout,
        QSpinBox,
        QCheckBox,
    )
    from .bim_dialogs import _dialog
    from .muebles_miniaturas import icono
    from .muebles_tipos import ANCLAJES

    dialogo, layout, botones = _dialog(
        ctx,
        "Arquitectura — Biblioteca de amueblado",
        "Seleccione una pieza, revise sus medidas y el punto de inserción. "
        "Aspa roja: anclaje. Las ayudas gráficas no verifican normativa. "
        "Los armarios empotrados se dibujan con ARMARIOBIM.",
    )
    cuerpo = QHBoxLayout()
    layout.addLayout(cuerpo)
    panel_catalogo = QVBoxLayout()
    cuerpo.addLayout(panel_catalogo, 3)
    familia = QComboBox()
    familia.addItem("Todas las familias", "")
    for nombre in dict.fromkeys(fila[2] for fila in muebles_catalogo.CATALOGO):
        familia.addItem(nombre, nombre)
    buscar = QLineEdit()
    buscar.setPlaceholderText("Buscar una pieza…")
    panel_catalogo.addWidget(familia)
    panel_catalogo.addWidget(buscar)
    galeria = QListWidget()
    galeria.setViewMode(QListWidget.IconMode)
    galeria.setResizeMode(QListWidget.Adjust)
    galeria.setMovement(QListWidget.Static)
    galeria.setIconSize(QSize(96, 96))
    galeria.setGridSize(QSize(146, 142))
    galeria.setWordWrap(True)
    galeria.setSpacing(6)
    galeria.setMinimumWidth(470)
    panel_catalogo.addWidget(galeria, 1)
    for identificador, nombre, grupo, *_ in muebles_catalogo.CATALOGO:
        datos = muebles_catalogo.definicion(identificador)
        item = QListWidgetItem(icono(datos), nombre)
        item.setData(Qt.UserRole, identificador)
        item.setData(Qt.UserRole + 1, grupo)
        item.setToolTip(f"{nombre}\n{datos['width']:g} × {datos['depth']:g} m")
        galeria.addItem(item)
    cuenta = QLabel()
    panel_catalogo.addWidget(cuenta)
    panel_datos = QVBoxLayout()
    cuerpo.addLayout(panel_datos, 2)
    ficha = QFormLayout()
    panel_datos.addLayout(ficha)
    tipo = QComboBox()
    for identificador, nombre, grupo, *_ in muebles_catalogo.CATALOGO:
        tipo.addItem(nombre, identificador)
    tipo.setCurrentIndex(tipo.findData(valores["furniture_type"]))
    ficha.addRow("Pieza", tipo)
    controles = {}
    for clave, etiqueta, minimo, maximo in (
        ("width", "Ancho total (m)", 0.001, 1000),
        ("depth", "Fondo total (m)", 0.001, 1000),
        ("height", "Alto total (m)", 0, 1000),
        ("rotation", "Giro (°)", -36000, 36000),
        ("base", "Cota (m)", -10000, 10000),
    ):
        control = QDoubleSpinBox()
        control.setDecimals(6)
        control.setRange(minimo, maximo)
        control.setValue(valores[clave])
        control.setKeyboardTracking(False)
        controles[clave] = control
        ficha.addRow(etiqueta, control)
    anclaje = QComboBox()
    for clave in ANCLAJES:
        anclaje.addItem(clave.replace("_", " ").capitalize(), clave)
    anclaje.setCurrentIndex(
        anclaje.findData(valores.get("punto_insercion", "inferior_izquierda"))
    )
    ficha.addRow("Punto de inserción", anclaje)
    cantidad_sillas = QSpinBox()
    cantidad_sillas.setRange(4, 10)
    cantidad_sillas.setValue(muebles_catalogo.sillas_mesa(valores))
    cantidad_modulos = QSpinBox()
    cantidad_modulos.setRange(1, 24)
    cantidad_modulos.setValue(muebles_catalogo.modulos_encimera(valores))
    ficha.addRow("Sillas", cantidad_sillas)
    ficha.addRow("Módulos", cantidad_modulos)
    informacion = QLabel()
    panel_datos.addWidget(informacion)
    proyeccion = QComboBox()
    proyeccion.addItems(("Planta", "Axonométrica", "Alzado", "Lateral", "Sección"))
    panel_datos.addWidget(proyeccion)

    class VistaSimbolo(QGraphicsView):
        def resizeEvent(self, evento):
            super().resizeEvent(evento)
            if not self.sceneRect().isEmpty():
                self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)

    escena = QGraphicsScene(dialogo)
    vista = VistaSimbolo(escena)
    vista.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    vista.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    vista.setMinimumSize(320, 235)
    vista.setBackgroundBrush(Qt.white)
    panel_datos.addWidget(vista, 1)
    diagnostico = QLabel()
    diagnostico.setWordWrap(True)
    panel_datos.addWidget(diagnostico)
    auto_recinto = QCheckBox("Amueblar un recinto por su uso al señalarlo")
    layout.addWidget(auto_recinto)
    actualizando = False

    def leer():
        datos = muebles_catalogo.definicion(tipo.currentData())
        datos.update({clave: control.value() for clave, control in controles.items()})
        datos["punto_insercion"] = anclaje.currentData()
        if cantidad_sillas.isEnabled():
            datos["chairs"] = cantidad_sillas.value()
        if cantidad_modulos.isEnabled():
            datos["modules"] = cantidad_modulos.value()
        datos["auto_recinto"] = auto_recinto.isChecked()
        return muebles_catalogo.validar(datos)

    def dibujar():
        if actualizando:
            return
        escena.clear()
        try:
            datos = leer()
            from .muebles_vistas import proyectar

            trazos = proyectar(datos, proyeccion.currentText())
        except ValueError as error:
            diagnostico.setText(str(error))
            botones.button(botones.StandardButton.Ok).setEnabled(False)
            return
        diagnostico.setText("")
        botones.button(botones.StandardButton.Ok).setEnabled(True)
        pluma = QPen(Qt.black)
        pluma.setCosmetic(True)
        for trazo in trazos:
            camino = QPainterPath()
            camino.moveTo(trazo["points"][0][0], -trazo["points"][0][1])
            for x, y in trazo["points"][1:]:
                camino.lineTo(x, -y)
            if trazo["closed"]:
                camino.closeSubpath()
            for hueco in trazo.get("holes", ()):
                camino.moveTo(hueco[0][0], -hueco[0][1])
                for x, y in hueco[1:]:
                    camino.lineTo(x, -y)
                camino.closeSubpath()
            escena.addPath(camino, pluma)
        limite = escena.itemsBoundingRect()
        margen = max(limite.width(), limite.height()) * 0.1
        escena.setSceneRect(limite.adjusted(-margen, -margen, margen, margen))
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
        marca.setData(0, "punto_insercion")
        marca.setZValue(10)
        vista.fitInView(escena.sceneRect(), Qt.KeepAspectRatio)
        informacion.setText(
            "Ayuda solo 2D" if datos["solo_2d"] else "Objeto paramétrico 3D"
        )

    def cambiar_tipo():
        nonlocal actualizando
        actualizando = True
        datos = muebles_catalogo.definicion(tipo.currentData())
        for clave in ("width", "depth", "height"):
            controles[clave].setValue(datos[clave])
        controles["height"].setEnabled(not datos["solo_2d"])
        proyeccion.setEnabled(not datos["solo_2d"])
        if datos["solo_2d"]:
            proyeccion.setCurrentText("Planta")
        cantidad_sillas.setEnabled(
            tipo.currentData() in ("mesa_comedor", "mesa_redonda", "mesa_ovalada")
        )
        cantidad_sillas.setValue(muebles_catalogo.sillas_mesa(datos))
        cantidad_sillas.setSingleStep(2 if tipo.currentData() == "mesa_comedor" else 1)
        cantidad_modulos.setEnabled(
            tipo.currentData()
            in (
                "encimera_recta",
                "modulo_bajo",
                "modulo_alto",
                "isla_cocina",
                "libreria",
                "estanteria",
            )
        )
        cantidad_modulos.setValue(muebles_catalogo.modulos_encimera(datos))
        for indice in range(galeria.count()):
            item = galeria.item(indice)
            if item.data(Qt.UserRole) == tipo.currentData():
                galeria.blockSignals(True)
                galeria.setCurrentItem(item)
                galeria.blockSignals(False)
                galeria.scrollToItem(item)
                break
        actualizando = False
        dibujar()

    def elegir(item):
        if item:
            tipo.setCurrentIndex(tipo.findData(item.data(Qt.UserRole)))

    def filtrar():
        visibles = 0
        for indice in range(galeria.count()):
            item = galeria.item(indice)
            visible = (
                not familia.currentData()
                or item.data(Qt.UserRole + 1) == familia.currentData()
            )
            visible = visible and buscar.text().casefold() in item.text().casefold()
            item.setHidden(not visible)
            visibles += visible
        cuenta.setText(f"{visibles} piezas · aspa roja: punto de inserción")

    tipo.currentIndexChanged.connect(cambiar_tipo)
    galeria.currentItemChanged.connect(lambda actual, _anterior: elegir(actual))
    familia.currentIndexChanged.connect(filtrar)
    buscar.textChanged.connect(filtrar)
    for control in (*controles.values(), cantidad_sillas, cantidad_modulos):
        control.valueChanged.connect(dibujar)
    anclaje.currentIndexChanged.connect(dibujar)
    proyeccion.currentTextChanged.connect(dibujar)
    layout.addWidget(botones)
    dialogo._arq = {
        **controles,
        "tipo": tipo,
        "escena": escena,
        "vista": vista,
        "galeria": galeria,
        "familia": familia,
        "buscar": buscar,
        "anclaje": anclaje,
        "sillas": cantidad_sillas,
        "modulos": cantidad_modulos,
        "diagnostico": diagnostico,
        "auto_recinto": auto_recinto,
        "proyeccion": proyeccion,
    }
    dialogo.resize(1080, 780)
    cambiar_tipo()
    # Al editar una selección previa, se conservan sus medidas y opciones hasta que se cambie de tipo.
    actualizando = True
    for clave in controles:
        controles[clave].setValue(valores[clave])
    cantidad_sillas.setValue(muebles_catalogo.sillas_mesa(valores))
    cantidad_modulos.setValue(muebles_catalogo.modulos_encimera(valores))
    actualizando = False
    filtrar()
    dibujar()
    return dialogo, leer
