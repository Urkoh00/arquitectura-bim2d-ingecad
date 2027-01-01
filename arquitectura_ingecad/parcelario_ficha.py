# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha de VERTPOLY: tabla de vértices editable, figura de la parcela con
#   la catastral y las colindantes, validación gráfica y GML de Catastro.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Ficha del parcelario. ``formulario`` devuelve (diálogo, leer) para las
pruebas; ``ficha`` la muestra y devuelve el resultado o None."""
from .controles import seleccionar_dato
from . import parcelario as PA

COLOR_NIVEL = {"error": "#c0392b", "aviso": "#b9770e", "correcto": "#1e8449"}


def _lista_contraste():
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtGui import QColor, QPalette
    from PySide6.QtWidgets import QListWidget

    def luminancia(color):
        canales = (color.redF(), color.greenF(), color.blueF())
        lineales = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in canales]
        return sum(v * peso for v, peso in zip(lineales, (0.2126, 0.7152, 0.0722)))

    class Lista(QListWidget):
        def __init__(self):
            super().__init__()
            self._repintar = QTimer(self)
            self._repintar.setSingleShot(True)
            self._repintar.timeout.connect(self._actualizar_colores)

        def theme_changed(self):
            self._actualizar_colores()
            # La hoja de estilo puede propagar la paleta después de este aviso.
            self._repintar.start(0)

        def _actualizar_colores(self):
            fondo = luminancia(self.palette().color(QPalette.Base))
            texto = self.palette().color(QPalette.Text)
            for indice in range(self.count()):
                elemento = self.item(indice)
                inicial = QColor(COLOR_NIVEL[elemento.data(Qt.UserRole)])
                color = texto
                # Mantiene el matiz de la incidencia hasta alcanzar contraste de lectura.
                for paso in range(21):
                    parte = paso / 20
                    canales = [(1 - parte) * a + parte * b for a, b in zip(
                        (inicial.redF(), inicial.greenF(), inicial.blueF()),
                        (texto.redF(), texto.greenF(), texto.blueF()))]
                    color = QColor.fromRgbF(*canales)
                    valor = luminancia(color)
                    if (max(valor, fondo) + 0.05) / (min(valor, fondo) + 0.05) >= 4.5:
                        break
                elemento.setForeground(color)

    return Lista()


def _numero(texto):
    return float(str(texto).strip().replace(" ", "").replace(",", "."))


def _figura(parent=None):
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
    from PySide6.QtWidgets import QWidget

    class Figura(QWidget):
        """Parcela (azul), catastral (naranja, a trazos) y colindantes (gris);
        en rojo, los vértices señalados por la validación."""

        def __init__(self):
            super().__init__(parent)
            self.setMinimumSize(380, 380)
            self.parcela, self.catastral, self.colindantes, self.marcados = [], [], [], set()
            self.enclaves = []

        def mostrar(self, parcela, catastral, colindantes, marcados, enclaves=()):
            self.enclaves = list(enclaves)
            self.parcela, self.catastral = parcela, catastral
            self.colindantes, self.marcados = colindantes, set(marcados)
            self.update()

        def paintEvent(self, _evento):
            pintor = QPainter(self)
            pintor.setRenderHint(QPainter.Antialiasing)
            pintor.fillRect(self.rect(), QColor("#fafbfc"))
            anillos = [a for a in [self.parcela, self.catastral, *self.colindantes] if a]
            if not anillos:
                pintor.drawText(self.rect(), Qt.AlignCenter, "Sin vértices")
                return
            xs = [x for a in anillos for x, _y in a]
            ys = [y for a in anillos for _x, y in a]
            ancho = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
            from .escala_dibujo import escala as _escala
            util = min(self.width(), self.height()) - 50
            escala = _escala(util, util, ancho, ancho)
            if escala is None:
                return
            x0, y0 = min(xs), max(ys)

            def punto(p):
                return QPointF(25 + (p[0] - x0) * escala, 25 + (y0 - p[1]) * escala)

            def anillo(a, color, ancho_linea, estilo=Qt.SolidLine):
                pintor.setPen(QPen(QColor(color), ancho_linea, estilo))
                pintor.setBrush(Qt.NoBrush)
                pintor.drawPolygon(QPolygonF([punto(p) for p in a]))

            for vecino in self.colindantes:
                anillo(vecino, "#8a97a0", 1)
            if self.catastral:
                anillo(self.catastral, "#e67e22", 1.5, Qt.DashLine)
            if self.parcela:
                anillo(self.parcela, "#1f5fa8", 2)
                for enclave in self.enclaves:
                    anillo(enclave, "#1f5fa8", 2)
                for numero, p in enumerate(self.parcela, start=1):
                    rojo = numero - 1 in self.marcados
                    pintor.setPen(QPen(QColor("#c0392b" if rojo else "#1f5fa8"), 1))
                    pintor.setBrush(QColor("#c0392b" if rojo else "#1f5fa8"))
                    centro = punto(p)
                    pintor.drawEllipse(centro, 3.5 if rojo else 2.5, 3.5 if rojo else 2.5)
                    pintor.drawText(centro + QPointF(5, -5), str(numero))

    return Figura()


def formulario(ctx, cerradas):
    """``cerradas``: [(entidad, anillo)] designadas; la primera es la parcela."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                                   QHBoxLayout, QLabel, QLineEdit, QListWidgetItem,
                                   QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)
    from .bim_dialogs import crear_dialogo as _dialog
    from .compat import document_of
    from .parcelario_tools import datos_de, enclaves_de

    dlg, layout, buttons = _dialog(
        ctx, "ARQBIM-CTEX — Parcela: vértices, coordenadas y validación gráfica",
        "Coordenadas en metros del dibujo (UTM del sistema elegido si la parcela procede de "
        "Catastro). Edite los vértices en la tabla; la figura y la validación se actualizan. "
        "Importe el GML de la parcela descargado de la Sede del Catastro para compararla; las "
        "demás polilíneas designadas son las colindantes, salvo las que quedan dentro de la "
        "parcela: son enclaves y se descuentan.")
    estado = {"catastrales": [], "catastral": [], "enclaves": [], "propias": set()}
    dibujo = getattr(document_of(ctx), "doc", None)
    cuerpo = QHBoxLayout()
    izquierda = QVBoxLayout()
    cuerpo.addLayout(izquierda, 3)
    datos = QFormLayout()
    elegir = QComboBox()
    for indice, (entidad, anillo) in enumerate(cerradas):
        elegir.addItem(f"Polilínea {indice + 1} ({entidad.dxf.layer}, {len(anillo)} vértices)", indice)
    if not cerradas:
        elegir.addItem("Nueva parcela (se dibuja al aceptar)", None)
    referencia = QLineEdit()
    referencia.setPlaceholderText("14 o 20 caracteres")
    sistema = QComboBox()
    for epsg, nombre in PA.SISTEMAS.items():
        sistema.addItem(f"EPSG {epsg} — {nombre}", epsg)
    oficial = QDoubleSpinBox()
    oficial.setRange(0, 1e9)
    oficial.setDecimals(2)
    oficial.setSuffix(" m²")
    oficial.setSpecialValueText("Sin dato")
    datos.addRow("Parcela", elegir)
    datos.addRow("Referencia catastral", referencia)
    datos.addRow("Sistema de referencia", sistema)
    datos.addRow("Superficie catastral", oficial)
    izquierda.addLayout(datos)
    tabla = QTableWidget(0, 4)
    tabla.setHorizontalHeaderLabels(["Nº", "X (m)", "Y (m)", "Lado (m)"])
    tabla.verticalHeader().setVisible(False)
    tabla.horizontalHeader().setStretchLastSection(True)
    tabla.setColumnWidth(0, 40)
    tabla.setColumnWidth(1, 150)
    tabla.setColumnWidth(2, 150)
    izquierda.addWidget(tabla, 1)
    filas = QHBoxLayout()
    nuevo, quitar, primero, invertir = (QPushButton(t) for t in (
        "Añadir vértice", "Quitar vértice", "Empezar en este vértice", "Invertir sentido"))
    for boton in (nuevo, quitar, primero, invertir):
        filas.addWidget(boton)
    izquierda.addLayout(filas)
    gml = QHBoxLayout()
    importar, usar, exportar = (QPushButton(t) for t in (
        "Importar GML de Catastro…", "Usar la geometría catastral", "Exportar GML de la parcela…"))
    for boton in (importar, usar, exportar):
        gml.addWidget(boton)
    izquierda.addLayout(gml)
    cuadro = QCheckBox("Numerar los vértices y colocar el cuadro de coordenadas (capa ARQ-COORD)")
    dibujar = QCheckBox("Dibujar las parcelas catastrales importadas (capa ARQ-CATASTRO)")
    izquierda.addWidget(cuadro)
    izquierda.addWidget(dibujar)
    derecha = QVBoxLayout()
    figura = _figura(dlg)
    derecha.addWidget(figura, 3)
    derecha.addWidget(QLabel("Validación gráfica"))
    lista = _lista_contraste()
    lista.setWordWrap(True)
    derecha.addWidget(lista, 2)
    cuerpo.addLayout(derecha, 2)
    layout.addLayout(cuerpo)
    layout.addWidget(buttons)
    mensaje = QLabel()
    mensaje.setWordWrap(True)
    layout.insertWidget(layout.count() - 1, mensaje)

    def vertices():
        salida = []
        for fila in range(tabla.rowCount()):
            try:
                salida.append((_numero(tabla.item(fila, 1).text()), _numero(tabla.item(fila, 2).text())))
            except (AttributeError, ValueError):
                raise ValueError(f"Coordenada no numérica en el vértice {fila + 1}") from None
        return salida

    def poner(anillo):
        bloqueado = tabla.blockSignals(True)
        tabla.setRowCount(len(anillo))
        for fila, (x, y) in enumerate(anillo):
            numero = QTableWidgetItem(str(fila + 1))
            numero.setFlags(numero.flags() & ~Qt.ItemIsEditable)
            tabla.setItem(fila, 0, numero)
            tabla.setItem(fila, 1, QTableWidgetItem(repr(float(x))))
            tabla.setItem(fila, 2, QTableWidgetItem(repr(float(y))))
            lado = QTableWidgetItem("")
            lado.setFlags(lado.flags() & ~Qt.ItemIsEditable)
            tabla.setItem(fila, 3, lado)
        tabla.blockSignals(bloqueado)
        actualizar()

    def colindantes():
        propia = elegir.currentData()
        vecinos = [a for i, (e, a) in enumerate(cerradas) if i != propia and id(e) not in estado["propias"]]
        return vecinos + [p["anillo"] for p in estado["catastrales"][1:]]

    def aviso_enclaves():
        propios, catastro = estado["enclaves"], (estado["catastrales"] or [{}])[0].get("interiores") or []
        texto = (f"{len(propios)} enclave(s) de {sum(map(PA.superficie, propios)):.2f} m² descontados."
                 if propios else "")
        if len(catastro) != len(propios) and estado["catastrales"]:
            texto += (f" La parcela catastral tiene {len(catastro)} enclave(s): "
                      "«Usar la geometría catastral» los trae.")
        return texto.strip()

    def actualizar(*_):
        lista.clear()
        try:
            anillo = PA.limpiar(vertices())
        except ValueError as error:
            mensaje.setText(str(error))
            buttons.button(buttons.StandardButton.Ok).setEnabled(False)
            return
        mensaje.setText(aviso_enclaves())
        bloqueado = tabla.blockSignals(True)
        for fila, lado in enumerate(PA.lados(anillo) if len(anillo) == tabla.rowCount() else []):
            tabla.item(fila, 3).setText(f"{lado:.3f}")
        tabla.blockSignals(bloqueado)
        comprobaciones = PA.validar(anillo, catastral=estado["catastral"] or None,
                                    superficie_catastral=oficial.value() or None,
                                    colindantes=colindantes(), interiores=estado["enclaves"],
                                    catastral_interiores=(estado["catastrales"] or [{}])[0].get("interiores") or ())
        for c in comprobaciones:
            elemento = QListWidgetItem(c["texto"])
            elemento.setData(Qt.UserRole, c["nivel"])
            lista.addItem(elemento)
        lista.theme_changed()
        marcados = {i for c in comprobaciones if c["nivel"] != "correcto" for i in c["vertices"]}
        figura.mostrar(anillo, estado["catastral"], colindantes(), marcados, estado["enclaves"])
        # Un solape con una colindante se acepta (se avisa); un anillo roto, no.
        valido = (len(anillo) >= 3 and not PA.autointersecciones(anillo)
                  and not PA.enclaves_impropios(anillo, estado["enclaves"]))
        buttons.button(buttons.StandardButton.Ok).setEnabled(valido)
        dlg._arq["comprobaciones"] = comprobaciones

    def cargar_parcela(*_):
        indice = elegir.currentData()
        if indice is None:
            poner([])
            return
        entidad, anillo = cerradas[indice]
        guardados = datos_de(entidad)
        referencia.setText(guardados.get("referencia", referencia.text()))
        sistema.setCurrentIndex(max(0, sistema.findData(guardados.get("epsg", PA.SISTEMA_INICIAL))))
        oficial.setValue(guardados.get("superficie_catastral") or oficial.value())
        enclaves = enclaves_de(dibujo, entidad, anillo, cerradas)
        estado["enclaves"], estado["propias"] = [a for _e, a in enclaves], {id(e) for e, _a in enclaves}
        poner(anillo)

    def fila_actual():
        return tabla.currentRow() if tabla.currentRow() >= 0 else tabla.rowCount() - 1

    def al_anadir():
        actual = vertices()
        fila = fila_actual()
        if len(actual) >= 2 and fila >= 0:
            a, b = actual[fila], actual[(fila + 1) % len(actual)]
            actual.insert(fila + 1, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
        else:
            actual.append(actual[-1] if actual else (0.0, 0.0))
        poner(actual)
        tabla.setCurrentCell(min(fila + 1, tabla.rowCount() - 1), 1)

    def al_quitar():
        actual = vertices()
        fila = fila_actual()
        if 0 <= fila < len(actual):
            del actual[fila]
            poner(actual)

    def al_primero():
        actual = vertices()
        fila = fila_actual()
        if 0 <= fila < len(actual):
            poner(actual[fila:] + actual[:fila])

    def al_invertir():
        actual = vertices()
        poner(actual[:1] + actual[1:][::-1])

    def al_importar(*_, nombre=None):
        if nombre is None:
            nombre, _filtro = QFileDialog.getOpenFileName(dlg, "GML de parcela catastral", "",
                                                         "GML (*.gml *.xml)")
            if not nombre:
                return
        try:
            from .lectura_acotada import leer_fichero

            parcelas = PA.leer_gml(leer_fichero(nombre, 32 * 1024 * 1024).decode('utf-8-sig'))
        except (OSError, ValueError) as error:
            mensaje.setText(f"No se pudo leer el GML: {error}")
            return
        estado["catastrales"] = parcelas
        estado["catastral"] = parcelas[0]["anillo"]
        if parcelas[0]["referencia"] and not referencia.text().strip():
            referencia.setText(parcelas[0]["referencia"])
        if parcelas[0]["superficie"]:
            oficial.setValue(parcelas[0]["superficie"])
        if parcelas[0]["epsg"] in PA.SISTEMAS:
            seleccionar_dato(sistema, parcelas[0]["epsg"])
        dibujar.setChecked(True)
        actualizar()

    def al_usar():
        if estado["catastral"]:
            estado["enclaves"] = list(estado["catastrales"][0]["interiores"])
            poner(estado["catastral"])

    def al_exportar(*_, nombre=None):
        try:
            texto = PA.escribir_gml(vertices(), epsg=sistema.currentData(),
                                    referencia=referencia.text().strip(),
                                    interiores=estado["enclaves"])
        except ValueError as error:
            mensaje.setText(f"No se puede exportar: {error}")
            return
        if nombre is None:
            nombre, _filtro = QFileDialog.getSaveFileName(
                dlg, "GML de la parcela", (referencia.text().strip() or "parcela") + ".gml",
                "GML (*.gml)")
            if not nombre:
                return
        try:
            escribir_gml(nombre, texto)
        except OSError as error:
            mensaje.setText(f"No se pudo escribir el GML: {error}")
            return
        mensaje.setText(f"GML escrito: {nombre}")

    def leer():
        indice = elegir.currentData()
        return {"entidad": None if indice is None else cerradas[indice][0],
                "anillo": PA.limpiar(vertices()), "enclaves": list(estado["enclaves"]),
                "referencia": referencia.text().strip(),
                "epsg": sistema.currentData(),
                "superficie_catastral": oficial.value() or None,
                "cuadro": cuadro.isChecked(),
                "dibujar_catastrales": estado["catastrales"] if dibujar.isChecked() else []}

    dlg._arq = {"tabla": tabla, "parcela": elegir, "referencia": referencia, "sistema": sistema,
                "oficial": oficial, "cuadro": cuadro, "dibujar": dibujar, "figura": figura,
                "lista": lista, "mensaje": mensaje, "anadir": al_anadir, "quitar": al_quitar,
                "primero": al_primero, "invertir": al_invertir, "importar": al_importar,
                "usar": al_usar, "exportar": al_exportar, "comprobaciones": []}
    tabla.itemChanged.connect(actualizar)
    oficial.valueChanged.connect(actualizar)
    elegir.currentIndexChanged.connect(cargar_parcela)
    nuevo.clicked.connect(al_anadir)
    quitar.clicked.connect(al_quitar)
    primero.clicked.connect(al_primero)
    invertir.clicked.connect(al_invertir)
    importar.clicked.connect(lambda *_: al_importar())
    usar.clicked.connect(al_usar)
    exportar.clicked.connect(lambda *_: al_exportar())
    seleccionar_dato(sistema, PA.SISTEMA_INICIAL)
    cargar_parcela()
    dlg.resize(1100, 680)
    return dlg, leer


def ficha(ctx, cerradas):
    from PySide6.QtWidgets import QDialog

    dlg, leer = formulario(ctx, cerradas)
    return leer() if dlg.exec() == QDialog.Accepted else None


def escribir_gml(ruta, texto):
    """El GML sustituye al anterior solo cuando está escrito entero."""
    from .escritura import abrir_atomico

    with abrir_atomico(ruta, encoding="utf-8", newline="\n") as archivo:
        archivo.write(texto)
