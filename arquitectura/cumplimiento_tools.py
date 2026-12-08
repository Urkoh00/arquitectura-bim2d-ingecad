# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CUMPLIMIENTOCTE y -CUMPLIMIENTOCTE: panel con semáforo por exigencia y salto al elemento.
"""Órdenes CUMPLIMIENTOCTE (panel) y -CUMPLIMIENTOCTE (línea de órdenes).

El panel es una ventana no modal: se puede seguir dibujando con él abierto y
pulsar «Actualizar». Un doble clic en un elemento del detalle lo selecciona y
encuadra en el dibujo (``integrity.highlight``). La línea de órdenes numera
esos elementos; escribir el número hace lo mismo. Los datos salen de
``cumplimiento.evaluar``.
"""
from tools.base import Tool

from . import cumplimiento as C
from .compat import require_document
from .linea_campos import ContextoLinea

COLORES = {"rojo": "#d32f2f", "ambar": "#f9a825", "verde": "#388e3c", "gris": "#9e9e9e"}
COLUMNAS = ("Exigencia", "Estado", "Valor", "Límite", "Apartado")
#: Panel abierto (uno por sesión): se reutiliza en vez de abrir otro.
_PANEL = {}


def _icono(semaforo):
    from PySide6.QtGui import QColor, QIcon, QPixmap

    mapa = QPixmap(12, 12)
    mapa.fill(QColor(COLORES[semaforo]))
    return QIcon(mapa)


def _texto_resumen(filas):
    total = C.resumen(filas)
    cuenta = total["cuenta"]
    return (f"Estado global: {total['estado']} · {cuenta.get('rojo', 0)} en rojo, "
            f"{cuenta.get('ambar', 0)} en ámbar, {cuenta.get('verde', 0)} en verde, "
            f"{cuenta.get('gris', 0)} sin comprobar o sin aplicar. "
            "Las filas grises no se dan por cumplidas; el panel no certifica el proyecto.")


def rellenar(arbol, etiqueta, filas):
    """Vuelca las filas en el QTreeWidget; cada detalle guarda sus handles."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QTreeWidgetItem

    arbol.clear()
    for f in filas:
        nombre = f["exigencia"] + (" (ayuda)" if f["ayuda"] else "")
        padre = QTreeWidgetItem([nombre, f["estado"], f["valor"], f["limite"], f["articulo"]])
        padre.setIcon(0, _icono(f["semaforo"]))
        padre.setToolTip(0, f["alcance"])
        arbol.addTopLevelItem(padre)
        for d in f["detalle"]:
            hijo = QTreeWidgetItem([d["texto"], d["estado"]])
            hijo.setIcon(0, _icono(C.SEMAFORO[d["estado"]]))
            hijo.setData(0, Qt.UserRole, d["handles"])
            if d["handles"]:
                hijo.setToolTip(0, "Doble clic: seleccionar y encuadrar en el dibujo")
            padre.addChild(hijo)
        padre.setExpanded(f["semaforo"] in ("rojo", "ambar"))
    for columna in range(len(COLUMNAS)):
        arbol.resizeColumnToContents(columna)
    etiqueta.setText(_texto_resumen(filas))


def panel(ctx):
    """Abre (o trae al frente) el panel no modal y lo rellena."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDialogButtonBox, QLabel, QPushButton, QTreeWidget

    from .bim_dialogs import _dialog
    from .integrity import highlight

    abierto = _PANEL.get("cuadro")
    if abierto is not None and abierto.isVisible():
        _PANEL["actualizar"]()
        abierto.raise_()
        abierto.activateWindow()
        return abierto
    cuadro, disposicion, botones = _dialog(
        ctx, "Arquitectura — Cumplimiento CTE",
        "Una fila por exigencia con las comprobaciones que hace el plugin. "
        "Doble clic en un elemento para ir a él.")
    cuadro.setModal(False)
    cuadro.setAttribute(Qt.WA_DeleteOnClose)
    arbol = QTreeWidget()
    arbol.setHeaderLabels(list(COLUMNAS))
    arbol.setMinimumSize(820, 420)
    disposicion.addWidget(arbol)
    etiqueta = QLabel()
    etiqueta.setWordWrap(True)
    disposicion.addWidget(etiqueta)
    # Un panel no se acepta ni se cancela: solo se cierra.
    botones.setStandardButtons(QDialogButtonBox.NoButton)
    botones.addButton(QPushButton("Cerrar"), QDialogButtonBox.RejectRole)
    actualizar = QPushButton("Actualizar")
    botones.addButton(actualizar, QDialogButtonBox.ActionRole)
    disposicion.addWidget(botones)

    def recalcular():
        try:
            rellenar(arbol, etiqueta, C.evaluar(require_document(ctx)))
        except (ValueError, RuntimeError) as error:
            arbol.clear()
            etiqueta.setText(f"No se pudo evaluar el dibujo: {error}")

    def ir(elemento, _columna):
        handles = elemento.data(0, Qt.UserRole)
        if handles and not highlight(ctx, handles):
            etiqueta.setText("El elemento ya no existe; pulse Actualizar.")

    def cerrar():
        _PANEL.clear()

    actualizar.clicked.connect(recalcular)
    arbol.itemDoubleClicked.connect(ir)
    botones.rejected.connect(cuadro.close)
    cuadro.finished.connect(cerrar)
    _PANEL.update(cuadro=cuadro, actualizar=recalcular)
    recalcular()
    cuadro.show()
    return cuadro


class CumplimientoTool(Tool):
    name = "CUMPLIMIENTOCTE"
    solo_texto = False

    def start(self):
        self.name = type(self).name
        if self.solo_texto:
            self.ctx = ContextoLinea(self.ctx)
        from .bim_dialogs import available

        if not self.solo_texto and available(self.ctx):
            panel(self.ctx)
            self.ctx.finish()
            return
        self._informe()

    def _informe(self):
        try:
            self.filas = C.evaluar(require_document(self.ctx))
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return
        for linea in C.lineas_texto(self.filas):
            self.ctx.echo(linea)
        self._preguntar()

    def _preguntar(self):
        cuantos = len(C.localizables(self.filas))
        rango = f"número 1-{cuantos} para ir al elemento/" if cuantos else ""
        self.prompt(f"{self.name} [{rango}Actualizar] <Salir>:")

    def on_option(self, texto):
        palabra = str(texto).strip().casefold()
        if palabra in ("a", "actualizar"):
            self._informe()
            return True
        if not palabra.isdigit():
            return False
        from .integrity import highlight

        lista = C.localizables(self.filas)
        numero = int(palabra)
        if not 1 <= numero <= len(lista):
            self.ctx.echo(f"{self.name}: no hay elemento número {numero} (hay {len(lista)}).")
        else:
            fila, detalle = lista[numero - 1]
            hecho = highlight(self.ctx, detalle["handles"])
            estado = "seleccionado y encuadrado" if hecho else "no se pudo seleccionar (sin ventana o borrado)"
            self.ctx.echo(f"{self.name} {numero}: {estado} — {fila['exigencia']}: {detalle['texto']}")
        self._preguntar()
        return True

    def on_enter(self):
        self.ctx.finish()
        return True


class CumplimientoTexto(CumplimientoTool):
    name = "-CUMPLIMIENTOCTE"
    solo_texto = True
