# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ASCENSORARQ: inserción, ficha y edición de un ascensor BIM.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Órdenes ASCENSORARQ y -ASCENSORARQ.

Piden el centro del embarque, en la cara interior del muro delantero del hueco,
y la dirección hacia dentro. El recorrido propuesto llega a la planta más alta.
La orden de crear y la de editar son las de la escalera, con los datos de
``ascensores``; además regeneran la planta, porque el ascensor se dibuja en
todas sus paradas y descuenta superficie en cada una.
"""
from __future__ import annotations
from .controles import seleccionar_dato

import math
from copy import deepcopy

from tools.base import Tool

from . import ascensores as AS
from .escalera_tools import CrearEscalera
from .escaleras_edicion import EditarEscalera
from .incidencias_ejecucion import ERRORES_ORDEN
from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto
from .incidencias_ejecucion import primero

#: (palabras de la opción, [claves que pregunta])
OPCIONES = (
    (("hueco", "h"), ("shaft_width", "shaft_depth")),
    (("cabina", "c"), ("cabin_width", "cabin_depth", "cabin_height")),
    (("puerta", "p"), ("door_width",)),
    (("embarques", "e"), ("doors",)),
    (("recorrido", "r"), ("rise",)),
    (("nombre", "n"), ("name",)),
)
CAMPOS = (("shaft_width", "Ancho del hueco (m)"), ("shaft_depth", "Fondo del hueco (m)"),
          ("cabin_width", "Ancho de la cabina (m)"), ("cabin_depth", "Fondo de la cabina (m)"),
          ("cabin_height", "Altura de la cabina (m)"), ("door_width", "Paso libre de la puerta (m)"),
          ("doors", "Embarques"), ("rise", "Recorrido hasta la última parada (m)"), ("name", "Nombre"))


def campos_edicion():
    """La línea de órdenes, la ficha y -PROPIEDADESARQ comparten estos campos."""
    tipos = {"doors": "opcion", "name": "texto"}
    return [Campo(clave, titulo, tipos.get(clave, "numero"), decimales=None,
                  opciones=tuple((t, v) for v, t in AS.PUERTAS.items()) if clave == "doors" else ())
            for clave, titulo in CAMPOS]


class CrearAscensor(CrearEscalera):
    modulo, titulo = AS, "ascensor"


class EditarAscensor(EditarEscalera):
    name = "ARQ editar ascensor"
    modulo = AS


def insertar(ctx, punto, angulo, valores):
    """Valida antes de mutar; capa, bloque, referencia y regeneración en un solo Deshacer."""
    from core.layers import NewLayerCommand

    from .compat import require_document
    from .level_layers import RouteLevels
    from .transactions import ArchitecturalRegeneration, SafeArchitecturalCommand

    documento = require_document(ctx)
    orden = CrearAscensor(AS.registro(punto, angulo, valores))
    pasos = [] if AS.CAPA in documento.doc.layers else [NewLayerCommand(AS.CAPA, color=1)]
    ctx.execute(SafeArchitecturalCommand("ARQ ascensor", [*pasos, orden, RouteLevels(), ArchitecturalRegeneration()]))
    return orden


def resumen(dibujo, datos):
    cotas = AS.paradas_del_dibujo(dibujo, datos)
    return (f"hueco {datos['shaft_width']:.2f} × {datos['shaft_depth']:.2f} m, cabina {datos['cabin_width']:.2f} × "
            f"{datos['cabin_depth']:.2f} m, paso {datos['door_width']:.2f} m, {AS.PUERTAS[datos['doors']].lower()}; "
            f"{len(cotas)} paradas: " + "; ".join(f"{c:.2f}" for c in cotas) + " m").replace(".", ",")


def recorrido_por_defecto(dibujo):
    """(recorrido hasta la planta más alta o None, planta activa)."""
    from .levels import load

    catalogo = load(dibujo)
    activo = primero((v for v in catalogo["levels"] if v["id"] == catalogo["active"]), "el nivel no figura en el catálogo de niveles")
    alto = max(float(v["elevation"]) for v in catalogo["levels"]) - float(activo["elevation"])
    return (alto if alto > AS.TOL_PARADA else None), activo


class AscensorTool(Tool):
    name = "ASCENSORARQ"

    def start(self):
        from .bim_dialogs import available
        from .compat import require_document

        self.name = type(self).name
        self.embarque = None
        self.documento = require_document(self.ctx)
        recorrido, planta = recorrido_por_defecto(self.documento.doc)
        self.values = {**AS.POR_DEFECTO, **getattr(self.documento, "_arq_opciones_ascensor", {}),
                       "base": float(planta["elevation"]), "level_id": planta["id"], "level": planta["name"]}
        if recorrido is not None:
            self.values["rise"] = recorrido
        if self.name == "ASCENSORARQ" and available(self.ctx):
            ficha, leer = formulario(self.ctx, self.values)
            if ficha.exec() != 1:
                self.ctx.finish()
                return
            self.values = leer()
        self._prompt()

    def _prompt(self):
        try:
            self.ctx.echo(f"{self.name}: " + resumen(self.documento.doc, AS.normalizar(self.values)))
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
        self.prompt(f"{self.name}: " + (
            "centro del embarque, en la cara interior del hueco, o "
            "[Hueco/Cabina/Puerta/Embarques/Recorrido/Nombre/Fin]:" if self.embarque is None
            else "dirección hacia dentro del hueco:"))

    def _angulo(self, punto):
        dx, dy = punto[0] - self.embarque[0], punto[1] - self.embarque[1]
        if math.hypot(dx, dy) <= AS.TOLERANCIA:
            raise ValueError("la dirección debe ser distinta del embarque")
        return math.degrees(math.atan2(dy, dx))

    def on_point(self, p):
        if self.embarque is None:
            self.embarque = (float(p[0]), float(p[1]))
            self._prompt()
            return
        try:
            orden = insertar(self.ctx, self.embarque, self._angulo(p), self.values)
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: no se inserta ({error})")
            self.embarque = None
            self._prompt()
            return
        self.documento._arq_opciones_ascensor = {
            k: orden.datos[k] for k in AS.POR_DEFECTO if k not in ("rotation", "base", "name", "rise", "mirrored")}
        self.ctx.echo(f"{self.name}: ascensor insertado, " + resumen(self.documento.doc, orden.datos))
        for criterio, valor, limite, estado in AS.comprobaciones(orden.datos):
            if estado != "CUMPLE":
                self.ctx.echo(f"  No es accesible (DB-SUA, Anejo A): {criterio.lower()} {valor} (límite {limite})")
        self.ctx.finish()

    def on_option(self, text):
        opcion = str(text).strip().casefold()
        if opcion in ("fin", "f"):
            self.ctx.finish()
            return True
        claves = next((c for palabras, c in OPCIONES if opcion in palabras), None)
        if claves is None:
            return False
        for campo in campos_edicion():
            if campo.clave not in claves:
                continue
            valor = self._pedir(campo)
            if valor is not None:
                self.values[campo.clave] = valor
        self._prompt()
        return True

    def _pedir(self, campo):
        actual = self.values[campo.clave]
        if campo.tipo == "opcion":
            elegido = self.ctx.ask_choice(campo.titulo, list(AS.PUERTAS.values()), AS.PUERTAS[actual])
            return next((k for k, v in AS.PUERTAS.items() if v == elegido), None)
        texto = self.ctx.ask_text(campo.titulo, str(actual).replace(".", ",") if campo.tipo == "numero" else actual)
        if texto is None:
            return None
        try:
            return campo.leer(texto, self.values)
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            return None

    def preview_segments(self, cursor):
        try:
            punto, angulo = (cursor, 0.0) if self.embarque is None else (self.embarque, self._angulo(cursor))
            datos = {**AS.normalizar(self.values), "position": [punto[0], punto[1]], "rotation": angulo}
        except ValueError:
            return []
        segmentos = []
        for trazo in AS.simbolo(datos):
            puntos = [AS.a_planta(datos, p) for p in trazo["points"]]
            segmentos.extend(zip(puntos, puntos[1:] + puntos[:1] if trazo["closed"] else puntos[1:]))
        return segmentos

    def on_enter(self):
        self.ctx.finish()

    def on_cancel(self):
        self.ctx.finish()


class AscensorTexto(PreguntasTexto, AscensorTool):
    """Cada opción pide sus valores en la línea."""
    name = "-ASCENSORARQ"

    def on_option(self, text):
        if getattr(self, "_campos_texto", None) is not None:
            return PreguntasTexto.on_option(self, text)
        claves = next((c for palabras, c in OPCIONES if str(text).strip().casefold() in palabras), None)
        if claves is None:
            return AscensorTool.on_option(self, text)

        def aceptar(valores):
            candidata = {**self.values, **{k: valores[k] for k in claves}}
            # El hueco y la cabina se cambian por separado: la medida que no case se avisa, sin impedirla.
            for clave in claves:
                if clave in AS.TITULOS and not candidata[clave] > 0:
                    raise ErrorValidacionCampo(f"{AS.TITULOS[clave]}: debe ser positivo", clave)
            self.values = candidata
            self._prompt()

        self.preguntar([c for c in campos_edicion() if c.clave in claves], {k: self.values[k] for k in claves}, aceptar)
        return True


def formulario(ctx, valores):
    """(diálogo, leer) con la planta del ascensor y su comprobación."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QLabel,
                                   QLineEdit, QVBoxLayout, QWidget)

    from .bim_dialogs import padre_dialogo as _parent

    inicial = {**AS.POR_DEFECTO, **deepcopy(valores)}
    ficha = QDialog(_parent(ctx))
    ficha.setWindowTitle("Ascensor — hueco, cabina y recorrido")
    principal = QVBoxLayout(ficha)
    principal.addWidget(QLabel(f"Primera parada: {inicial.get('level', 'planta activa')} · {inicial['base']:.2f} m"
                               .replace(".", ",")))
    forma, controles = QFormLayout(), {}
    for campo in campos_edicion():
        if campo.tipo == "opcion":
            control = QComboBox()
            for titulo, valor in campo.opciones:
                control.addItem(titulo, valor)
            seleccionar_dato(control, inicial[campo.clave])
        elif campo.tipo == "texto":
            control = QLineEdit(str(inicial[campo.clave]))
        else:
            control = QDoubleSpinBox()
            control.setDecimals(3)
            control.setSingleStep(0.05)
            control.setRange(0.01, 1000)
            control.setValue(inicial[campo.clave])
        controles[campo.clave] = control
        forma.addRow(campo.titulo, control)
    principal.addLayout(forma)

    def leer():
        datos = deepcopy(inicial)
        for campo in campos_edicion():
            control = controles[campo.clave]
            if campo.tipo == "opcion":
                datos[campo.clave] = control.currentData()
            elif campo.tipo == "texto":
                datos[campo.clave] = control.text()
            elif abs(control.value() - inicial[campo.clave]) > 5e-4:      # sin tocar, la medida no se redondea
                datos[campo.clave] = control.value()
        return AS.normalizar(datos)

    class Vista(QWidget):
        def paintEvent(self, _evento):
            pintor = QPainter(self)
            pintor.setRenderHint(QPainter.Antialiasing)
            pintor.fillRect(self.rect(), QColor("white"))
            try:
                datos = {**leer(), "position": [0, 0], "rotation": 90}
            except ValueError:
                pintor.drawText(self.rect(), Qt.AlignCenter, "Revise las medidas")
                return
            trazos = [([AS.a_planta(datos, p) for p in t["points"]], t["closed"]) for t in AS.simbolo(datos)]
            xs, ys = zip(*(p for puntos, _c in trazos for p in puntos))
            from .escala_dibujo import escala as _escala
            escala = _escala(self.width() - 30, self.height() - 30, max(xs) - min(xs), max(ys) - min(ys))
            if escala is None:
                return
            pintor.setPen(QPen(QColor("#34495e"), 1.2))
            for puntos, cerrado in trazos:
                q = [QPointF(self.width() / 2 + (x - (max(xs) + min(xs)) / 2) * escala,
                             self.height() - 15 - (y - min(ys)) * escala) for x, y in puntos]
                for a, b in zip(q, q[1:] + q[:1] if cerrado else q[1:]):
                    pintor.drawLine(a, b)

    vista = Vista()
    vista.setMinimumSize(300, 220)
    principal.addWidget(vista, 1)
    aviso = QLabel()
    aviso.setWordWrap(True)
    principal.addWidget(aviso)
    botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    botones.accepted.connect(ficha.accept)
    botones.rejected.connect(ficha.reject)
    principal.addWidget(botones)

    def actualizar(*_):
        try:
            datos = leer()
        except ValueError as error:
            aviso.setText(str(error))
        else:
            aviso.setText("Accesibilidad (DB-SUA, Anejo A): " + "; ".join(
                f"{c.lower()} {v}, {e.lower()} ({limite})" for c, v, limite, e in AS.comprobaciones(datos)))
        botones.button(QDialogButtonBox.Ok).setEnabled(not aviso.text().startswith("Ascensor:"))
        vista.update()

    for control in controles.values():
        senal = getattr(control, "valueChanged", None) or getattr(control, "currentIndexChanged", None) \
            or control.textChanged
        senal.connect(actualizar)
    ficha._arq = {**controles, "aviso": aviso}
    ficha.resize(460, 660)
    actualizar()
    return ficha, leer
