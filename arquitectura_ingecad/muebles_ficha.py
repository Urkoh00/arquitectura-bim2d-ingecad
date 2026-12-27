# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: galería por familias, propiedades y anclaje de la misma definición paramétrica.
from . import muebles_catalogo


def formulario(ctx, valores, *, editar=False):
    """Solo devuelve datos: elegir o cancelar nunca inserta bloques ni cambia el documento."""
    from PySide6.QtCore import Qt, QSize, QRectF
    from PySide6.QtGui import QPainterPath, QPen, QBrush, QColor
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
        QToolButton,
    )
    from .bim_dialogs import crear_dialogo as _dialog
    from .muebles_miniaturas import icono_cacheado
    from .muebles_tipos import ANCLAJES, ANCLAJE_PREDETERMINADO
    from .levels import load
    from .compat import require_document

    catalogo_niveles = load(require_document(ctx))
    niveles_por_id = {n["id"]: n for n in catalogo_niveles["levels"]}
    nivel_inicial = niveles_por_id.get(
        valores.get("level_id"), niveles_por_id[catalogo_niveles["active"]]
    )

    dialogo, layout, botones = _dialog(
        ctx,
        "ARQBIM-CTEX — Biblioteca de amueblado",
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
    coleccion = QComboBox()
    for etiqueta, valor in (('Catálogo completo', 'catalogo'), ('Favoritos', 'favoritos'),
                            ('Tipos recientes', 'recientes')):
        coleccion.addItem(etiqueta, valor)
    panel_catalogo.addWidget(coleccion)
    from . import muebles_preferencias
    preferencias = muebles_preferencias.leer() if not editar else {'favoritos': [], 'recientes': []}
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
    for identificador, nombre, grupo, *_ in (() if editar else muebles_catalogo.CATALOGO):
        datos = muebles_catalogo.definicion(identificador)
        item = QListWidgetItem(icono_cacheado(datos, identificador), nombre)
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
    favorito = QToolButton()
    favorito.setText('Favorita ★')
    favorito.setCheckable(True)
    favorito.setToolTip('Guardar este tipo en favoritos; no modifica el dibujo')
    ficha.addRow('Acceso rápido', favorito)
    planta = QComboBox()
    for nivel in catalogo_niveles["levels"]:
        planta.addItem(f"{nivel['name']} · {nivel['elevation']:g} m", nivel["id"])
    planta.setCurrentIndex(planta.findData(nivel_inicial["id"]))
    ficha.addRow("Planta", planta)
    controles = {}
    for clave, etiqueta, minimo, maximo in (
        ("width", "Ancho total (m)", 0.001, 1000),
        ("depth", "Fondo total (m)", 0.001, 1000),
        ("height", "Alto total (m)", 0, 1000),
        ("rotation", "Giro (°)", -36000, 36000),
        ("base", "Montaje sobre suelo (m)", -10000, 10000),
    ):
        control = QDoubleSpinBox()
        control.setDecimals(6)
        control.setRange(minimo, maximo)
        control.setValue(
            valores[clave] - nivel_inicial["elevation"]
            if clave == "base"
            else valores[clave]
        )
        control.setKeyboardTracking(False)
        controles[clave] = control
        ficha.addRow(etiqueta, control)
    anclaje = QComboBox()
    for clave in ANCLAJES:
        anclaje.addItem(
            clave.replace("superior", "posterior")
            .replace("inferior", "anterior")
            .replace("_", " ")
            .capitalize(),
            clave,
        )
    anclaje.setCurrentIndex(
        anclaje.findData(valores.get("punto_insercion", ANCLAJE_PREDETERMINADO))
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
    from .muebles_r52_tipos import (
        EDITABLES,
        TIPOS as TIPOS_R52,
        opciones as opciones_especificas,
    )
    from .muebles_juveniles import TIPOS as TIPOS_JUVENILES

    tipos_fisicos_nuevos = TIPOS_R52 | TIPOS_JUVENILES

    especificos = {}
    for clave, etiqueta in EDITABLES.items():
        if clave == "lado":
            control = QComboBox()
            control.addItem("Izquierda", "izquierda")
            control.addItem("Derecha", "derecha")
        else:
            control = QDoubleSpinBox()
            control.setDecimals(6)
            control.setRange(0, 20 if clave == "inclinacion" else 1000)
            control.setKeyboardTracking(False)
        especificos[clave] = control
        ficha.addRow(etiqueta, control)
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
    colocacion_continua = QCheckBox('Colocación continua: repetir hasta Esc')
    colocacion_continua.setToolTip('Cada pieza tiene su propio Deshacer')
    layout.addWidget(colocacion_continua)
    dialogo.setProperty('arq_colocacion_continua', False)
    colocacion_continua.toggled.connect(
        lambda activa: dialogo.setProperty('arq_colocacion_continua', activa))
    modo_pared = QComboBox()
    modo_pared.addItem('Colocación libre', False)
    modo_pared.addItem('Ajustar trasera a una cara de pared', True)
    modo_pared.setToolTip('Después de aceptar, designe la cara y el punto; respeta huecos y esquinas.')
    layout.addWidget(modo_pared)
    separacion_pared = QDoubleSpinBox()
    separacion_pared.setDecimals(3)
    separacion_pared.setRange(0, 100)
    separacion_pared.setSuffix(' m de separación a la pared')
    separacion_pared.setEnabled(False)
    layout.addWidget(separacion_pared)
    dialogo.setProperty('arq_por_cara', False)
    dialogo.setProperty('arq_separacion', 0.0)
    def cambiar_colocacion():
        activa = bool(modo_pared.currentData())
        dialogo.setProperty('arq_por_cara', activa)
        separacion_pared.setEnabled(activa)
        if activa:
            auto_recinto.setChecked(False)
    modo_pared.currentIndexChanged.connect(cambiar_colocacion)
    separacion_pared.valueChanged.connect(
        lambda valor: dialogo.setProperty('arq_separacion', valor))
    auto_recinto.toggled.connect(
        lambda activa: modo_pared.setCurrentIndex(0) if activa else None)
    if editar:
        modo_pared.hide()
        separacion_pared.hide()
    actualizando = False

    def factor_parametro(clave):
        if (
            tipo.currentData() != valores["furniture_type"]
            or tipo.currentData() not in TIPOS_R52
        ):
            return 1
        escala = valores.get("detalle_escala", (1, 1, 1))
        if clave in ("asiento_altura", "lavabo_altura"):
            return escala[2]
        if clave == "diametro_barra":
            return max(escala)
        return 1

    def leer():
        datos = muebles_catalogo.definicion(tipo.currentData())
        datos.update({clave: control.value() for clave, control in controles.items()})
        datos["level_id"] = planta.currentData()
        datos["level"] = niveles_por_id[planta.currentData()]["name"]
        datos["level_offset"] = controles["base"].value()
        datos["base"] = (
            niveles_por_id[planta.currentData()]["elevation"] + datos["level_offset"]
        )
        datos["punto_insercion"] = anclaje.currentData()
        if cantidad_sillas.isEnabled():
            datos["chairs"] = cantidad_sillas.value()
        if cantidad_modulos.isEnabled():
            datos["modules"] = cantidad_modulos.value()
        opciones = opciones_especificas(tipo.currentData())
        if (
            tipo.currentData() == valores["furniture_type"]
            and tipo.currentData() in tipos_fisicos_nuevos
        ):
            datos["detalle_escala"] = valores.get("detalle_escala", [1, 1, 1])
        for clave, control in especificos.items():
            if clave in opciones:
                datos[clave] = (
                    control.currentData()
                    if clave == "lado"
                    else control.value() / factor_parametro(clave)
                )
        if editar:
            datos['mirrored'] = valores.get('mirrored', False)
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
        from .accesibilidad_bano import diagnostico as comprobar_accesibilidad

        diagnostico.setText("\n".join(comprobar_accesibilidad(datos)))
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
            relleno = (
                QBrush(QColor("#e4ddcd"))
                if proyeccion.currentText() == "Axonométrica"
                else QBrush(Qt.NoBrush)
            )
            borde = QPen(Qt.NoPen) if trazo.get("sin_borde") else pluma
            escena.addPath(camino, borde, relleno)
        limite = escena.itemsBoundingRect()
        limite = QRectF(
            min(limite.left(), 0),
            min(limite.top(), 0),
            max(limite.right(), 0) - min(limite.left(), 0),
            max(limite.bottom(), 0) - min(limite.top(), 0),
        )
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
        favorito.blockSignals(True)
        favorito.setChecked(tipo.currentData() in preferencias['favoritos'])
        favorito.blockSignals(False)
        for clave in ("width", "depth", "height"):
            controles[clave].setValue(datos[clave])
        controles["height"].setEnabled(not datos["solo_2d"])
        etiqueta_alto = "Alto total (m)"
        if tipo.currentData() == "ducha_accesible":
            etiqueta_alto = "Espesor bajo suelo (m)"
        elif tipo.currentData() in TIPOS_R52 and not datos["solo_2d"]:
            etiqueta_alto = "Coronación sobre suelo (m)"
        ficha.labelForField(controles["height"]).setText(etiqueta_alto)
        proyeccion.setEnabled(not datos["solo_2d"])
        if datos["solo_2d"]:
            proyeccion.setCurrentText("Planta")
        cantidad_sillas.setEnabled(
            tipo.currentData() in ("mesa_comedor", "mesa_redonda", "mesa_ovalada")
        )
        cantidad_sillas.setValue(muebles_catalogo.sillas_mesa(datos))
        cantidad_sillas.setSingleStep(2 if tipo.currentData() == "mesa_comedor" else 1)
        limites = muebles_catalogo.limites_modulos(tipo.currentData())
        cantidad_modulos.setEnabled(limites is not None)
        cantidad_modulos.setRange(*(limites or (1, 1)))
        cantidad_modulos.setValue(
            datos.get("modules", muebles_catalogo.modulos_encimera(datos))
        )
        opciones = opciones_especificas(tipo.currentData())
        for clave, control in especificos.items():
            habilitado = clave in opciones
            control.setEnabled(habilitado)
            control.setVisible(habilitado)
            ficha.labelForField(control).setVisible(habilitado)
            if habilitado:
                if clave == "lado":
                    control.setCurrentIndex(control.findData(opciones[clave]))
                else:
                    control.setValue(opciones[clave] * factor_parametro(clave))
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
        orden_catalogo = [fila[0] for fila in muebles_catalogo.CATALOGO]
        elegida = coleccion.currentData()
        orden = preferencias['recientes'] if elegida == 'recientes' else orden_catalogo
        orden = orden + [valor for valor in orden_catalogo if valor not in orden]
        elementos = {}
        galeria.blockSignals(True)
        while galeria.count():
            item = galeria.takeItem(0)
            elementos[item.data(Qt.UserRole)] = item
        for identificador in orden:
            if identificador in elementos:
                galeria.addItem(elementos[identificador])
        visibles = 0
        for indice in range(galeria.count()):
            item = galeria.item(indice)
            identificador = item.data(Qt.UserRole)
            visible = (elegida == 'catalogo' or identificador in preferencias[elegida])
            visible = visible and (not familia.currentData()
                                   or item.data(Qt.UserRole + 1) == familia.currentData())
            visible = visible and buscar.text().casefold() in item.text().casefold()
            item.setHidden(not visible)
            visibles += visible
        actual = elementos.get(tipo.currentData())
        if actual is not None and not actual.isHidden():
            galeria.setCurrentItem(actual)
        galeria.blockSignals(False)
        cuenta.setText(f"{visibles} piezas · aspa roja: punto de inserción")

    def marcar_favorito(activo):
        if muebles_preferencias.favorito(tipo.currentData(), activo):
            preferencias.update(muebles_preferencias.leer())
            filtrar()
        else:
            favorito.blockSignals(True)
            favorito.setChecked(tipo.currentData() in preferencias['favoritos'])
            favorito.blockSignals(False)
            diagnostico.setText('No se pudieron guardar las preferencias de biblioteca')

    favorito.toggled.connect(marcar_favorito)
    coleccion.currentIndexChanged.connect(filtrar)
    tipo.currentIndexChanged.connect(cambiar_tipo)
    galeria.currentItemChanged.connect(lambda actual, _anterior: elegir(actual))
    familia.currentIndexChanged.connect(filtrar)
    buscar.textChanged.connect(filtrar)
    for control in (*controles.values(), cantidad_sillas, cantidad_modulos):
        control.valueChanged.connect(dibujar)
    for clave, control in especificos.items():
        if clave == "lado":
            control.currentIndexChanged.connect(dibujar)
        else:
            control.valueChanged.connect(dibujar)
    planta.currentIndexChanged.connect(dibujar)
    anclaje.currentIndexChanged.connect(dibujar)
    proyeccion.currentTextChanged.connect(dibujar)
    layout.addWidget(botones)
    dialogo._arq = {
        **controles,
        **especificos,
        "tipo": tipo,
        "escena": escena,
        "vista": vista,
        "galeria": galeria,
        "familia": familia,
        "coleccion": coleccion,
        "favorito": favorito,
        "colocacion_continua": colocacion_continua,
        "modo_pared": modo_pared,
        "separacion_pared": separacion_pared,
        "buscar": buscar,
        "anclaje": anclaje,
        "sillas": cantidad_sillas,
        "modulos": cantidad_modulos,
        "diagnostico": diagnostico,
        "auto_recinto": auto_recinto,
        "proyeccion": proyeccion,
        "planta": planta,
    }
    dialogo.resize(1080, 780)
    cambiar_tipo()
    # Al editar se conservan sus medidas y opciones hasta que se cambie de tipo.
    actualizando = True
    for clave in controles:
        controles[clave].setValue(
            valores[clave] - nivel_inicial["elevation"]
            if clave == "base"
            else valores[clave]
        )
    cantidad_sillas.setValue(muebles_catalogo.sillas_mesa(valores))
    cantidad_modulos.setValue(muebles_catalogo.modulos_encimera(valores))
    for clave, control in especificos.items():
        if clave in valores and control.isEnabled():
            if clave == "lado":
                control.setCurrentIndex(control.findData(valores[clave]))
            else:
                control.setValue(valores[clave] * factor_parametro(clave))
    actualizando = False
    filtrar()
    dibujar()
    if editar:
        coleccion.hide()
        favorito.hide()
        ficha.labelForField(favorito).hide()
        colocacion_continua.hide()
        dialogo.setWindowTitle('ARQBIM-CTEX — Editar mobiliario')
        auto_recinto.setChecked(False)
        auto_recinto.hide()
        tipo.setEnabled(False)
        for control in (familia, buscar, galeria, cuenta):
            control.hide()
        cuerpo.setStretch(0, 0)
        cuerpo.setStretch(1, 1)
        dialogo.resize(720, 780)
    return dialogo, leer
