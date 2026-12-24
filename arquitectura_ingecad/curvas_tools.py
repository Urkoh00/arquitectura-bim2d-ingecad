# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CURVAS3D: cota de cada curva de nivel, rótulos y perspectiva del terreno
#   dibujada en 2D junto al plano, con su ficha y vista previa.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Designe las polilíneas de las curvas de nivel. La ficha lista cada curva
con su cota (la que ya tenga o la asignada por orden con base y
equidistancia), dibuja la perspectiva que se obtendrá y la coloca a la
derecha del plano, como ALZADOARQ coloca un alzado. Elevar las curvas, sus
rótulos Z y la perspectiva forman un solo paso de Deshacer. Sin ventana
informa por la línea de órdenes; -CURVAS3D conserva el trazado punto a punto.
"""
from core.commands import Command
from tools.base import Tool

from .transactions import SafeArchitecturalCommand

from . import curvas_nivel as CN
from .parcelario_tools import AsegurarCapa, Entidades

CAPA_CURVAS = "ARQ-CURVAS3D"
CAPA_VISTA = "ARQ-VISTA-TERRENO"


def curva_de(entidad):
    """``{"puntos", "z", "cerrada"}`` de una polilínea, o None."""
    tipo = entidad.dxftype()
    if tipo == "LWPOLYLINE":
        puntos = [(x, y) for x, y in entidad.get_points("xy")]
        return {"puntos": puntos, "z": float(entidad.dxf.elevation), "cerrada": bool(entidad.closed)}
    if tipo == "POLYLINE" and (entidad.is_2d_polyline or entidad.is_3d_polyline):
        vertices = [v.dxf.location for v in entidad.vertices]
        if not vertices:
            return None
        z = (float(vertices[0][2]) if entidad.is_3d_polyline
             else float(entidad.dxf.elevation[2]))
        return {"puntos": [(v[0], v[1]) for v in vertices], "z": z, "cerrada": bool(entidad.is_closed)}
    return None


class ElevarCurvas(Command):
    """Pone a cada polilínea su cota; Deshacer devuelve las anteriores."""

    name = "ARQ cotas de curvas de nivel"

    def __init__(self, pares):
        self.pares = [(e, float(z)) for e, z in pares]
        self.antes = None

    @staticmethod
    def _leer(entidad):
        if entidad.dxftype() == "LWPOLYLINE":
            return float(entidad.dxf.elevation)
        if entidad.is_3d_polyline:
            return [tuple(v.dxf.location) for v in entidad.vertices]
        return tuple(entidad.dxf.elevation)

    @staticmethod
    def _poner(entidad, valor):
        if entidad.dxftype() == "LWPOLYLINE":
            entidad.dxf.elevation = valor
        elif entidad.is_3d_polyline:
            for vertice, punto in zip(entidad.vertices, valor):
                vertice.dxf.location = punto
        else:
            entidad.dxf.elevation = valor

    def do(self, document):
        if self.antes is None:
            self.antes = [self._leer(e) for e, _z in self.pares]
        for entidad, z in self.pares:
            if entidad.dxftype() == "LWPOLYLINE":
                self._poner(entidad, z)
            elif entidad.is_3d_polyline:
                self._poner(entidad, [(p[0], p[1], z) for p in self._leer(entidad)])
            else:
                self._poner(entidad, (0.0, 0.0, z))
        document.dirty = True

    def undo(self, document):
        for (entidad, _z), valor in zip(self.pares, self.antes):
            self._poner(entidad, valor)
        document.dirty = True


def orden(pares, opciones):
    """``pares``: [(entidad, curva con su z final)]. Un solo paso de Deshacer."""
    curvas = [c for _e, c in pares]
    pasos = []
    if opciones.get("elevar"):
        pasos.append(ElevarCurvas((e, c["z"]) for e, c in pares))
    x0, y0, x1, y1, _z0, _z1 = CN.limites(curvas)
    altura = max(0.2, min(2.0, max(x1 - x0, y1 - y0) / 80))
    fabricas = []
    if opciones.get("rotular"):
        for curva in curvas:
            medio = curva["puntos"][len(curva["puntos"]) // 2]
            fabricas.append(lambda e, p=medio, z=curva["z"]: e.add_text(
                f"Z={z:.2f}", dxfattribs={"layer": CAPA_CURVAS, "height": altura, "insert": p}))
    if fabricas:
        pasos += [AsegurarCapa(CAPA_CURVAS), Entidades(fabricas)]
    if opciones.get("perspectiva"):
        vista = CN.perspectiva(curvas, **opciones["vista"])
        origen = (x1 + 0.15 * max(x1 - x0, y1 - y0, 1.0), y0)
        trazos = [[(origen[0] + x, origen[1] + y) for x, y in l] for l in vista["lineas"]]
        titulo = (f"Perspectiva {CN.TIPOS[vista['tipo']].split(' ')[0].lower()} del terreno — "
                  f"exageración vertical ×{opciones['vista'].get('exageracion', 1.0):g}")
        pasos += [AsegurarCapa(CAPA_VISTA), Entidades(
            [lambda e, t=t: e.add_lwpolyline(t, dxfattribs={"layer": CAPA_VISTA}) for t in trazos]
            + [lambda e: e.add_text(titulo, dxfattribs={
                "layer": CAPA_VISTA, "height": altura,
                "insert": (origen[0], origen[1] - 2 * altura)})])]
    if not pasos:
        raise ValueError("No hay nada que hacer: marque elevar, rotular o perspectiva")
    return SafeArchitecturalCommand("ARQ curvas de nivel", pasos)


def _figura(parent=None):
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import QWidget

    class Vista(QWidget):
        def __init__(self):
            super().__init__(parent)
            self.setMinimumSize(420, 320)
            self.lineas, self.error = [], ""

        def mostrar(self, lineas, error=""):
            self.lineas, self.error = lineas, error
            self.update()

        def paintEvent(self, _evento):
            pintor = QPainter(self)
            pintor.setRenderHint(QPainter.Antialiasing)
            pintor.fillRect(self.rect(), QColor("#fafbfc"))
            if self.error or not self.lineas:
                pintor.drawText(self.rect().adjusted(16, 16, -16, -16), Qt.TextWordWrap,
                                self.error or "Sin curvas")
                return
            ancho, alto = CN.medidas(self.lineas)
            from .escala_dibujo import escala as _escala
            escala = _escala(self.width() - 30, self.height() - 30, ancho, alto)
            if escala is None:
                return
            pintor.setPen(QPen(QColor("#5b4636"), 1))
            for linea in self.lineas:
                puntos = [QPointF(15 + x * escala, self.height() - 15 - y * escala) for x, y in linea]
                for a, b in zip(puntos, puntos[1:]):
                    pintor.drawLine(a, b)

    return Vista()


def formulario(ctx, pares):
    """(diálogo, leer). ``pares``: [(entidad, curva)] en el orden designado."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QGroupBox,
                                   QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem,
                                   QVBoxLayout)
    from .bim_dialogs import crear_dialogo as _dialog

    dlg, layout, buttons = _dialog(
        ctx, "ARQBIM-CTEX — Curvas de nivel y perspectiva del terreno",
        "Cada curva lleva su cota (la que ya tenga la polilínea, o la que asigne con base y "
        "equidistancia en el orden de la tabla). La perspectiva se dibuja en 2D a la derecha "
        "del plano, como un alzado: es una vista de alambre, sin ocultar curvas.")
    orden_actual = list(range(len(pares)))
    cuerpo = QHBoxLayout()
    izquierda = QVBoxLayout()
    cuerpo.addLayout(izquierda, 1)
    tabla = QTableWidget(0, 4)
    tabla.setHorizontalHeaderLabels(["Nº", "Capa", "Vértices", "Cota Z (m)"])
    tabla.verticalHeader().setVisible(False)
    tabla.horizontalHeader().setStretchLastSection(True)
    tabla.setMinimumHeight(160)
    izquierda.addWidget(tabla, 1)
    mover = QHBoxLayout()
    subir, bajar = QPushButton("Subir"), QPushButton("Bajar")
    mover.addWidget(subir)
    mover.addWidget(bajar)
    izquierda.addLayout(mover)
    automatica = QGroupBox("Cotas por orden")
    fa = QFormLayout(automatica)
    base, paso = QDoubleSpinBox(), QDoubleSpinBox()
    for control, valor in ((base, 0.0), (paso, 1.0)):
        control.setRange(-1e5, 1e5)
        control.setDecimals(3)
        control.setSuffix(" m")
        control.setValue(valor)
    asignar = QPushButton("Asignar cotas en el orden de la tabla")
    fa.addRow("Cota de la primera curva", base)
    fa.addRow("Equidistancia", paso)
    fa.addRow(asignar)
    izquierda.addWidget(automatica)
    grupo = QGroupBox("Perspectiva")
    fp = QFormLayout(grupo)
    tipo = QComboBox()
    for clave, nombre in CN.TIPOS.items():
        tipo.addItem(nombre, clave)
    azimut, inclinacion, exageracion = QDoubleSpinBox(), QDoubleSpinBox(), QDoubleSpinBox()
    azimut.setRange(0, 359.9)
    azimut.setValue(225)
    azimut.setSuffix(" °")
    inclinacion.setRange(5, 85)
    inclinacion.setValue(30)
    inclinacion.setSuffix(" °")
    exageracion.setRange(0.1, 50)
    exageracion.setValue(1.0)
    exageracion.setPrefix("× ")
    zocalo = QCheckBox("Zócalo (caja del terreno)")
    zocalo.setChecked(True)
    fp.addRow("Tipo", tipo)
    fp.addRow("Mirada desde (azimut; 0 = este)", azimut)
    fp.addRow("Altura de la mirada", inclinacion)
    fp.addRow("Exageración vertical", exageracion)
    fp.addRow(zocalo)
    izquierda.addWidget(grupo)
    elevar = QCheckBox("Elevar las curvas a su cota")
    rotular = QCheckBox("Rotular Z= en cada curva")
    dibujar = QCheckBox("Dibujar la perspectiva junto al plano")
    for c in (elevar, rotular, dibujar):
        c.setChecked(True)
        izquierda.addWidget(c)
    vista = _figura(dlg)
    cuerpo.addWidget(vista, 1)
    layout.addLayout(cuerpo)
    mensaje = QLabel()
    layout.addWidget(mensaje)
    layout.addWidget(buttons)

    def poner():
        bloqueado = tabla.blockSignals(True)
        tabla.setRowCount(len(orden_actual))
        for fila, indice in enumerate(orden_actual):
            entidad, curva = pares[indice]
            for columna, texto in enumerate((str(fila + 1), entidad.dxf.layer,
                                             str(len(curva["puntos"])), repr(curva["z"]))):
                item = QTableWidgetItem(texto)
                if columna != 3:
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                tabla.setItem(fila, columna, item)
        tabla.blockSignals(bloqueado)
        actualizar()

    def leer_cotas():
        for fila, indice in enumerate(orden_actual):
            texto = tabla.item(fila, 3).text().strip().replace(",", ".")
            try:
                pares[indice][1]["z"] = CN.finito(texto, f"Cota de la curva {fila + 1}")
            except ValueError:
                raise ValueError(f"Cota no numérica en la curva {fila + 1}") from None

    def opciones_vista():
        return {"tipo": tipo.currentData(), "azimut": azimut.value(),
                "inclinacion": inclinacion.value(), "exageracion": exageracion.value(),
                "zocalo": zocalo.isChecked()}

    def actualizar(*_):
        try:
            leer_cotas()
            resultado = CN.perspectiva([c for _e, c in pares], **opciones_vista())
        except ValueError as error:
            vista.mostrar([], str(error))
            mensaje.setText(str(error))
            buttons.button(buttons.StandardButton.Ok).setEnabled(False)
            return
        mensaje.setText("")
        vista.mostrar(resultado["lineas"])
        buttons.button(buttons.StandardButton.Ok).setEnabled(True)

    def al_asignar():
        try:
            cotas = CN.cotas_automaticas(len(orden_actual), base.value(), paso.value())
        except ValueError as error:
            mensaje.setText(str(error))
            return
        for indice, z in zip(orden_actual, cotas):
            pares[indice][1]["z"] = z
        poner()

    def al_mover(delta):
        fila = tabla.currentRow()
        destino = fila + delta
        if 0 <= fila < len(orden_actual) and 0 <= destino < len(orden_actual):
            leer_cotas()
            orden_actual[fila], orden_actual[destino] = orden_actual[destino], orden_actual[fila]
            poner()
            tabla.setCurrentCell(destino, 3)

    def leer():
        leer_cotas()
        return {"elevar": elevar.isChecked(), "rotular": rotular.isChecked(),
                "perspectiva": dibujar.isChecked(), "vista": opciones_vista()}

    tabla.itemChanged.connect(actualizar)
    for control in (azimut, inclinacion, exageracion):
        control.valueChanged.connect(actualizar)
    tipo.currentIndexChanged.connect(actualizar)
    zocalo.toggled.connect(actualizar)
    asignar.clicked.connect(al_asignar)
    subir.clicked.connect(lambda *_: al_mover(-1))
    bajar.clicked.connect(lambda *_: al_mover(1))
    # Sin cotas propias (todas iguales), se proponen por orden desde el principio.
    if len({c["z"] for _e, c in pares}) == 1 and len(pares) > 1:
        base.setValue(pares[0][1]["z"])
        al_asignar()
    else:
        poner()
    dlg._arq = {"tabla": tabla, "base": base, "paso": paso, "asignar": al_asignar,
                "tipo": tipo, "azimut": azimut, "inclinacion": inclinacion,
                "exageracion": exageracion, "vista": vista, "elevar": elevar,
                "rotular": rotular, "perspectiva": dibujar, "mover": al_mover}
    dlg.resize(1000, 640)
    return dlg, leer


class CurvasNivelTool(Tool):
    name = "CURVAS3D"
    wants_selection = True

    def start(self):
        self.name = type(self).name

    def selection_prompt(self):
        return f"{self.name}: designe las polilíneas de las curvas de nivel:"

    def on_selection(self, entidades):
        from .bim_dialogs import available

        pares = [(e, c) for e in entidades if (c := curva_de(e)) is not None and len(c["puntos"]) >= 2]
        if not pares:
            self.ctx.echo(f"{self.name}: designe polilíneas (o use -CURVAS3D para dibujarlas).")
            self.ctx.finish()
            return
        if not available(self.ctx):
            for numero, (entidad, curva) in enumerate(pares, start=1):
                self.ctx.echo(f"  curva {numero}: {len(curva['puntos'])} vértices, Z={curva['z']:.3f} "
                              f"({entidad.dxf.layer})")
            self.ctx.finish()
            return
        dlg, leer = formulario(self.ctx, pares)
        if dlg.exec():
            try:
                self.ctx.execute(orden(pares, leer()))
            except ValueError as error:
                self.ctx.echo(f"{self.name}: {error}")
            else:
                self.ctx.echo(f"{self.name}: {len(pares)} curva(s) procesadas.")
        self.ctx.finish()

    def on_enter(self):
        self.ctx.finish()
