# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CUMPLIMIENTOCTE y -CUMPLIMIENTOCTE: panel con semáforo por exigencia y salto al elemento.
"""Órdenes CUMPLIMIENTOCTE (panel) y -CUMPLIMIENTOCTE (línea de órdenes).

El panel es una ventana no modal: se puede seguir dibujando con él abierto y
pulsar «Actualizar». Un doble clic en un elemento del detalle lo selecciona y
encuadra en el dibujo (``integrity.highlight``). La línea de órdenes numera
esos elementos; escribir el número hace lo mismo. Los datos salen de
``cumplimiento.evaluar``. «Exportar informe…» (opción Informe en la línea de
órdenes) guarda la justificación en HTML o CSV con ``informe_cte``.
"""
from pathlib import Path

from tools.base import Tool

from . import cumplimiento as C
from . import calculos_orden
from .compat import require_document
from .linea_campos import ContextoLinea

COLORES = {"rojo": "#d32f2f", "ambar": "#f9a825", "verde": "#388e3c", "gris": "#9e9e9e"}
COLUMNAS = ("Exigencia", "Estado", "Valor", "Límite", "Apartado")
#: Panel abierto (uno por sesión): se reutiliza en vez de abrir otro.
_PANEL = {}
FILTROS = {"Informe HTML (*.html)": ".html", "Tabla CSV (*.csv)": ".csv"}


def ruta_sugerida(documento, extension=".html"):
    """Junto al dibujo, con su nombre: «casa_justificacion_CTE.html»."""
    dibujo = getattr(documento, "path", None)
    if dibujo:
        dibujo = Path(dibujo)
        return dibujo.with_name(f"{dibujo.stem}_justificacion_CTE{extension}")
    return Path.home() / f"justificacion_CTE{extension}"


def ruta_escrita(documento, texto):
    """Ruta indicada en la línea de órdenes: ~ se expande; una relativa va junto al dibujo."""
    ruta = Path(str(texto).strip().strip('"')).expanduser()
    if not ruta.is_absolute():
        ruta = ruta_sugerida(documento).parent / ruta
    return ruta


def exportar(ctx, ruta):
    """Guarda el informe y devuelve el mensaje para el usuario."""
    from . import version_actual
    from .informe_cte import exportar as escribir

    try:
        tipo, filas = escribir(require_document(ctx), ruta, version=version_actual())
    except (ValueError, OSError) as error:
        return f"No se ha guardado el informe: {error}"
    return f"Informe {tipo.upper()} guardado en {ruta} ({C.resumen(filas)['estado']})."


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
    from PySide6.QtWidgets import QDialogButtonBox, QFileDialog, QLabel, QPushButton, QTreeWidget

    from .bim_dialogs import crear_dialogo as _dialog
    from .compat import dialog_parent, document_of
    from .integrity import highlight

    abierto = _PANEL.get("cuadro")
    if abierto is not None and abierto.isVisible():
        if abierto.parent() is dialog_parent(ctx):
            _PANEL["estado"]["contexto"] = ctx
            _PANEL["actualizar"]()
            abierto.raise_()
            abierto.activateWindow()
            return abierto
        # Un panel pertenece a su ventana, incluso si hay dos anfitriones en el proceso.
        abierto.close()
    estado = {"contexto": ctx, "documento": None}
    cuadro, disposicion, botones = _dialog(
        ctx, "ARQBIM-CTEX — Cumplimiento CTE",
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
    informe = QPushButton("Exportar informe…")
    informe.setToolTip("Justificación del CTE en HTML (imprimible, se abre en Word) o en CSV")
    botones.addButton(informe, QDialogButtonBox.ActionRole)
    disposicion.addWidget(botones)

    def recalcular():
        try:
            documento = require_document(estado["contexto"])
            rellenar(arbol, etiqueta, calculos_orden.evaluar_cumplimiento(documento))
        except (ValueError, RuntimeError) as error:
            estado["documento"] = None
            arbol.clear()
            etiqueta.setText(f"No se pudo evaluar el dibujo: {error}")
            return False
        estado["documento"] = documento
        return True

    def ir(elemento, _columna):
        contexto = estado["contexto"]
        try:
            documento = require_document(contexto)
        except RuntimeError:
            recalcular()
            return
        if documento is not estado["documento"]:
            # Un manejador DXF puede existir en ambos dibujos y nombrar objetos distintos.
            if recalcular():
                etiqueta.setText("Ha cambiado el dibujo; seleccione un elemento del informe actualizado.")
            return
        handles = elemento.data(0, Qt.UserRole)
        if handles and not highlight(contexto, handles):
            etiqueta.setText("El elemento ya no existe; pulse Actualizar.")

    def exportar_informe():
        contexto = estado["contexto"]
        try:
            documento = require_document(contexto)
        except RuntimeError:
            recalcular()
            return
        if documento is not estado["documento"] and not recalcular():
            return
        nombre, filtro = QFileDialog.getSaveFileName(
            cuadro, "Exportar informe de cumplimiento CTE", str(ruta_sugerida(documento)),
            ";;".join(FILTROS))
        if not nombre:
            return
        if document_of(contexto) is not documento:
            recalcular()
            etiqueta.setText("No se guardó el informe: cambió el dibujo durante la elección de ruta.")
            return
        ruta = Path(nombre)
        if ruta.suffix.casefold() not in (".html", ".htm", ".csv"):
            ruta = ruta.with_suffix(FILTROS.get(filtro, ".html"))
        etiqueta.setText(exportar(contexto, ruta))

    def cerrar():
        if _PANEL.get("cuadro") is cuadro:
            _PANEL.clear()

    informe.clicked.connect(exportar_informe)
    actualizar.clicked.connect(recalcular)
    arbol.itemDoubleClicked.connect(ir)
    botones.rejected.connect(cuadro.close)
    cuadro.finished.connect(cerrar)
    cuadro.destroyed.connect(cerrar)
    _PANEL.update(cuadro=cuadro, actualizar=recalcular, estado=estado)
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
        self._pide_ruta = False
        try:
            self.filas = calculos_orden.evaluar_cumplimiento(require_document(self.ctx))
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return
        for linea in C.lineas_texto(self.filas):
            self.ctx.echo(linea)
        self._preguntar()

    def _preguntar(self):
        cuantos = len(C.localizables(self.filas))
        rango = f"número 1-{cuantos} para ir al elemento o " if cuantos else ""
        self.prompt(f"{self.name}: {rango}[Actualizar/Informe] <Salir>:")

    def on_option(self, texto):
        if self._pide_ruta:
            self._pide_ruta = False
            if str(texto).strip():
                self.ctx.echo(f"{self.name}: " + exportar(
                    self.ctx, ruta_escrita(require_document(self.ctx), texto)))
            self._preguntar()
            return True
        palabra = str(texto).strip().casefold()
        if palabra in ("i", "informe"):
            self._pide_ruta = True
            sugerida = ruta_sugerida(require_document(self.ctx))
            self.prompt(f"{self.name}: ruta del informe (.html o .csv) <{sugerida}>:")
            return True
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
        if self._pide_ruta:
            return self.on_option(str(ruta_sugerida(require_document(self.ctx))))
        self.ctx.finish()
        return True


class CumplimientoTexto(CumplimientoTool):
    name = "-CUMPLIMIENTOCTE"
    solo_texto = True
