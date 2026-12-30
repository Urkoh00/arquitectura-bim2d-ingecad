# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: RAMPAARQ y -RAMPAARQ: inserción, ficha y edición de una rampa BIM.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Órdenes RAMPAARQ y -RAMPAARQ.

Piden el arranque del primer tramo (en el eje de la rampa) y la dirección de
subida. La orden de crear y la de editar son las de la escalera, con los datos de
``rampas``: un solo Deshacer y la misma identidad tras DESPLAZA, GIRA o SIMETRÍA.
Al insertarla se informa del DB-SUA 1, 4.3.
"""
from __future__ import annotations
from .controles import seleccionar_dato

import math
from copy import deepcopy

from tools.base import Tool

from . import rampas as RA
from .escalera_tools import CrearEscalera
from .escaleras_edicion import EditarEscalera
from .incidencias_ejecucion import ERRORES_ORDEN
from .linea_campos import Campo, PreguntasTexto
from .incidencias_ejecucion import primero

#: (palabras de la opción, [claves que pregunta])
OPCIONES = (
    (("tipo", "ti"), ("ramp_type", "radius", "gap")),
    (("anchura", "a"), ("width",)),
    (("desnivel", "d"), ("rise",)),
    (("pendiente", "pe"), ("slope",)),
    (("accesible", "ac"), ("accessible",)),
    (("uso", "u"), ("use",)),
    (("tramo", "t"), ("max_run",)),
    (("mesetas", "m"), ("landing", "start_landing", "end_landing")),
    (("pasamanos", "pa"), ("handrails", "railing_type", "handrail_height", "handrail_extend")),
    (("zocalo", "z"), ("kerb", "kerb_height")),
    (("transversal", "tr"), ("cross_slope",)),
    (("espesor", "e"), ("waist",)),
    (("nombre", "n"), ("name",)),
)
CAMPOS = (("ramp_type", "Tipo"), ("radius", "Radio del eje (m)"), ("gap", "Ojo entre los brazos (m)"),
          ("width", "Anchura (m)"), ("rise", "Desnivel que salva (m)"), ("slope", "Pendiente (%)"),
          ("accessible", "En un itinerario accesible"), ("use", "Uso"),
          ("max_run", "Longitud máxima de tramo (m; 0 = la de la norma)"),
          ("landing", "Meseta entre tramos; en L y en U, la de giro (m)"), ("start_landing", "Superficie horizontal al principio (m)"),
          ("end_landing", "Superficie horizontal al final (m)"), ("handrails", "Pasamanos"),
          ("handrail_height", "Altura del pasamanos (m)"), ("handrail_extend", "Prolongación del pasamanos (m)"),
          ("railing_type", "Soporte del pasamanos"), ("kerb", "Zócalo de protección"),
          ("kerb_height", "Altura del zócalo (m)"), ("cross_slope", "Pendiente transversal (%)"),
          ("waist", "Espesor de la losa (m)"), ("name", "Nombre"))
TABLAS = {"ramp_type": RA.TIPOS, "use": RA.USOS, "handrails": RA.PASAMANOS, "railing_type": RA.SOPORTES,
          "kerb": RA.ZOCALOS}
#: Cuándo se pregunta cada dato que solo vale para un tipo.
CUANDO = {"radius": lambda v: v.get("ramp_type") == "curva", "gap": lambda v: v.get("ramp_type") == "u",
          "railing_type": lambda v: v.get("handrails", "ambos") != "ninguno",
          "kerb_height": lambda v: v.get("kerb", "ninguno") != "ninguno"}


def campos_edicion():
    """La línea de órdenes, la ficha y -PROPIEDADESARQ comparten estos campos."""
    salida = []
    for clave, titulo in CAMPOS:
        if clave in TABLAS:
            salida.append(Campo(clave, titulo, "opcion", opciones=tuple((t, v) for v, t in TABLAS[clave].items()),
                                cuando=CUANDO.get(clave)))
        elif clave == "accessible":
            salida.append(Campo(clave, titulo, "logico"))
        elif clave == "name":
            salida.append(Campo(clave, titulo, "texto"))
        elif clave == "slope":
            salida.append(Campo(clave, titulo, "real", minimo=0.01, maximo=100.0, decimales=None))
        else:
            salida.append(Campo(clave, titulo, "numero", minimo=0.0, decimales=None, cuando=CUANDO.get(clave)))
    return salida


class CrearRampa(CrearEscalera):
    modulo, titulo = RA, "rampa"


class EditarRampa(EditarEscalera):
    name = "ARQ editar rampa"
    modulo = RA


def insertar(ctx, punto, angulo, valores):
    """Valida antes de mutar; capa, bloque y referencia en un solo Deshacer."""
    from core.layers import NewLayerCommand

    from .compat import require_document
    from .level_layers import RouteLevels
    from .transactions import SafeArchitecturalCommand

    documento = require_document(ctx)
    orden = CrearRampa(RA.registro(punto, angulo, valores))
    pasos = [] if RA.CAPA in documento.doc.layers else [NewLayerCommand(RA.CAPA, color=8)]
    ctx.execute(SafeArchitecturalCommand("ARQ rampa", [*pasos, orden, RouteLevels()]))
    return orden


def resumen(datos):
    n = RA.tramos(datos)
    tipo = RA.TIPOS[datos["ramp_type"]].lower() + (
        f" de radio {datos['radius']:.2f} m" if datos["ramp_type"] == "curva" else "")
    return (f"{tipo}, anchura {datos['width']:.2f} m, desnivel {datos['rise']:.2f} m, "
            f"pendiente {datos['slope']:g} %, {n} tramo{'s' if n > 1 else ''} de "
            f"{RA.longitud_inclinada(datos) / n:.2f} m, longitud {RA.longitud_total(datos):.2f} m, "
            f"{'itinerario accesible' if datos['accessible'] else 'no accesible'}, "
            f"pasamanos {RA.PASAMANOS[datos['handrails']].lower()}").replace(".", ",")


class RampaTool(Tool):
    name = "RAMPAARQ"

    def start(self):
        from .bim_dialogs import available
        from .compat import require_document
        from .levels import load

        self.name = type(self).name
        self.arranque = None
        self.documento = require_document(self.ctx)
        catalogo = load(self.documento.doc)
        planta = primero((v for v in catalogo["levels"] if v["id"] == catalogo["active"]), "el nivel no figura en el catálogo de niveles")
        self.values = {**RA.POR_DEFECTO, **getattr(self.documento, "_arq_opciones_rampa", {}),
                       "base": float(planta["elevation"]), "level_id": planta["id"], "level": planta["name"]}
        if self.name == "RAMPAARQ" and available(self.ctx):
            ficha, leer = formulario(self.ctx, self.values)
            if ficha.exec() != 1:
                self.ctx.finish()
                return
            self.values = leer()
        self._prompt()

    def _prompt(self):
        try:
            self.ctx.echo(f"{self.name}: " + resumen(RA.normalizar(self.values)))
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
        self.prompt(f"{self.name}: " + (
            "arranque del primer tramo, en el eje, o "
            "[TIpo/Anchura/Desnivel/PEndiente/ACcesible/Uso/Tramo/Mesetas/PAsamanos/Espesor/Nombre/Fin]:"
            if self.arranque is None else "dirección de subida:"))

    def _angulo(self, punto):
        dx, dy = punto[0] - self.arranque[0], punto[1] - self.arranque[1]
        if math.hypot(dx, dy) <= RA.TOLERANCIA:
            raise ValueError("la dirección debe ser distinta del arranque")
        return math.degrees(math.atan2(dy, dx))

    def on_point(self, p):
        if self.arranque is None:
            self.arranque = (float(p[0]), float(p[1]))
            self._prompt()
            return
        try:
            orden = insertar(self.ctx, self.arranque, self._angulo(p), self.values)
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: no se inserta ({error})")
            self.arranque = None
            self._prompt()
            return
        self.documento._arq_opciones_rampa = {
            k: orden.datos[k] for k in RA.POR_DEFECTO if k not in ("rotation", "base", "name", "mirrored")}
        self.ctx.echo(f"{self.name}: rampa insertada, " + resumen(orden.datos))
        for criterio, valor, limite, estado in RA.comprobaciones(orden.datos):
            if estado != "CUMPLE":
                self.ctx.echo(f"  DB-SUA 1, 4.3 ({estado.lower()}): {criterio.lower()} {valor} (límite {limite})")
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
            if campo.clave not in claves or not campo.visible(self.values):
                continue
            valor = self._pedir(campo)
            if valor is not None:
                self.values[campo.clave] = valor
        self._prompt()
        return True

    def _pedir(self, campo):
        actual = self.values[campo.clave]
        if campo.tipo == "opcion":
            tabla = TABLAS[campo.clave]
            elegido = self.ctx.ask_choice(campo.titulo, list(tabla.values()), tabla[actual])
            return next((k for k, v in tabla.items() if v == elegido), None)
        if campo.tipo == "logico":
            elegido = self.ctx.ask_choice(campo.titulo, ["Sí", "No"], "Sí" if actual else "No")
            return None if elegido is None else elegido == "Sí"
        texto = self.ctx.ask_text(campo.titulo, str(actual).replace(".", ",") if campo.tipo != "texto" else actual)
        if texto is None:
            return None
        try:
            return campo.leer(texto, self.values)
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            return None

    def preview_segments(self, cursor):
        try:
            punto, angulo = (cursor, 0.0) if self.arranque is None else (self.arranque, self._angulo(cursor))
            datos = {**RA.normalizar(self.values), "position": [punto[0], punto[1]], "rotation": angulo}
        except ValueError:
            return []
        segmentos = []
        for trazo in RA.simbolo(datos):
            puntos = [RA.a_planta(datos, p) for p in trazo["points"]]
            segmentos.extend(zip(puntos, puntos[1:] + puntos[:1] if trazo["closed"] else puntos[1:]))
        return segmentos

    def on_enter(self):
        self.ctx.finish()

    def on_cancel(self):
        self.ctx.finish()


class RampaTexto(PreguntasTexto, RampaTool):
    """Cada opción pide sus valores en la línea."""
    name = "-RAMPAARQ"

    def on_option(self, text):
        if getattr(self, "_campos_texto", None) is not None:
            return PreguntasTexto.on_option(self, text)
        claves = next((c for palabras, c in OPCIONES if str(text).strip().casefold() in palabras), None)
        if claves is None:
            return RampaTool.on_option(self, text)

        def aceptar(valores):
            candidata = {**self.values, **{k: valores[k] for k in claves}}
            RA.normalizar(candidata)
            self.values = candidata
            self._prompt()

        self.preguntar([c for c in campos_edicion() if c.clave in claves], {k: self.values[k] for k in claves}, aceptar)
        return True


def formulario(ctx, valores):
    """(diálogo, leer) con la sección de la rampa y su comprobación del DB-SUA 1, 4.3."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
                                   QLabel, QLineEdit, QVBoxLayout, QWidget)

    from .bim_dialogs import padre_dialogo as _parent

    inicial = {**RA.POR_DEFECTO, **deepcopy(valores)}
    ficha = QDialog(_parent(ctx))
    ficha.setWindowTitle("ARQBIM-CTEX — Rampa")
    principal = QVBoxLayout(ficha)
    principal.addWidget(QLabel(f"Arranque: {inicial.get('level', 'planta activa')} · {inicial['base']:.2f} m"
                               .replace(".", ",")))
    forma, controles = QFormLayout(), {}
    for campo in campos_edicion():
        if campo.tipo == "opcion":
            control = QComboBox()
            for titulo, valor in campo.opciones:
                control.addItem(titulo, valor)
            seleccionar_dato(control, inicial[campo.clave])
        elif campo.tipo == "logico":
            control = QCheckBox()
            control.setChecked(bool(inicial[campo.clave]))
        elif campo.tipo == "texto":
            control = QLineEdit(str(inicial[campo.clave]))
        else:
            control = QDoubleSpinBox()
            control.setDecimals(3)
            control.setSingleStep(0.5 if campo.clave == "slope" else 0.05)
            control.setRange(0.0, 100.0 if campo.clave == "slope" else 1000.0)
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
            elif campo.tipo == "logico":
                datos[campo.clave] = control.isChecked()
            elif campo.tipo == "texto":
                datos[campo.clave] = control.text()
            elif abs(control.value() - inicial[campo.clave]) > 5e-4:      # sin tocar, la medida no se redondea
                datos[campo.clave] = control.value()
        return RA.normalizar(datos)

    class Vista(QWidget):
        """Sección longitudinal: tramos, mesetas y losa, a escala."""

        def paintEvent(self, _evento):
            pintor = QPainter(self)
            pintor.setRenderHint(QPainter.Antialiasing)
            pintor.fillRect(self.rect(), QColor("white"))
            try:
                datos = leer()
                if RA.con_giro(datos):
                    self._planta(pintor, datos)
                    return
                seccion = RA.perfil(datos)
            except ValueError:
                pintor.drawText(self.rect(), Qt.AlignCenter, "Revise las medidas")
                return
            xs, zs = zip(*seccion)
            ancho, alto = max(xs) - min(xs), max(max(zs) - min(zs), 1e-6)
            # Escala vertical exagerada hasta ×5 para que una pendiente pequeña se vea.
            from .escala_dibujo import escala_libre
            ex = escala_libre(self.width() - 20, ancho)
            ez = escala_libre(self.height() - 20, alto)
            if ex is None or ez is None:
                return
            ez = min(ez, ex * 5)
            pintor.setPen(QPen(QColor("#34495e"), 1.2))
            q = [QPointF(10 + (x - min(xs)) * ex, self.height() - 10 - (z - min(zs)) * ez) for x, z in seccion]
            for a, b in zip(q, q[1:] + q[:1]):
                pintor.drawLine(a, b)

        def _planta(self, pintor, datos):
            """En L, en U y curva: la planta, que es lo que cambia con el tipo."""
            datos = {**datos, "position": [0.0, 0.0], "rotation": 0.0}
            trazos = [(t["points"], t["closed"]) for t in RA.simbolo(datos)]
            xs, ys = zip(*(p for puntos, _c in trazos for p in puntos))
            from .escala_dibujo import escala as _escala
            escala = _escala(self.width() - 20, self.height() - 20, max(xs) - min(xs), max(ys) - min(ys))
            if escala is None:
                return
            pintor.setPen(QPen(QColor("#34495e"), 1.0))
            for puntos, cerrado in trazos:
                q = [QPointF(10 + (x - min(xs)) * escala, self.height() - 10 - (y - min(ys)) * escala)
                     for x, y in puntos]
                for a, b in zip(q, q[1:] + q[:1] if cerrado else q[1:]):
                    pintor.drawLine(a, b)

    vista = Vista()
    vista.setMinimumSize(320, 160)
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
            botones.button(QDialogButtonBox.Ok).setEnabled(False)
        else:
            aviso.setText(resumen(datos) + ". DB-SUA 1, 4.3: " + "; ".join(
                f"{c.lower()} {v}, {e.lower()} ({limite})" for c, v, limite, e in RA.comprobaciones(datos)))
            botones.button(QDialogButtonBox.Ok).setEnabled(True)
        vista.update()

    for control in controles.values():
        senal = (getattr(control, "valueChanged", None) or getattr(control, "currentIndexChanged", None)
                 or getattr(control, "toggled", None) or control.textChanged)
        senal.connect(actualizar)
    ficha._arq = {**controles, "aviso": aviso}
    ficha.resize(520, 720)
    actualizar()
    return ficha, leer
