# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: órdenes BALCON y -BALCON: ficha, dos puntos del frente sobre la fachada y el lado hacia el que vuela.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
from __future__ import annotations
from .controles import seleccionar_dato

from copy import deepcopy

from tools.base import Tool

from . import balcones as B
from .compat import require_document
from .incidencias_ejecucion import ERRORES_ORDEN
from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto

TITULOS = {"vuelo": "Vuelo desde la fachada (m)", "canto": "Canto del forjado (m)",
           "cota": "Cara superior sobre el nivel activo (m)", "barandilla": "Borde",
           "altura_barandilla": "Altura de la barandilla (m)", "name": "Nombre"}
OPCIONES_BORDE = (("Barandilla", "barandilla"), ("Balaustrada", "balaustrada"), ("Antepecho macizo", "antepecho"),
                  ("Sin defensa", "ninguna"))


def campos():
    salida = []
    for clave, titulo in TITULOS.items():
        if clave == "barandilla":
            salida.append(Campo(clave, titulo, "opcion", OPCIONES_BORDE))
        elif clave == "name":
            salida.append(Campo(clave, titulo))
        else:
            salida.append(Campo(clave, titulo, "numero", minimo=-10.0 if clave == "cota" else 0.01, maximo=100.0))
    return salida


def resumen(datos):
    borde = dict((v, t) for t, v in OPCIONES_BORDE)[datos["barandilla"]].lower()
    return (f"{datos['name']}: vuelo {datos['vuelo']:.2f} m, canto {datos['canto']:.2f} m, {borde}"
            + (f" de {datos['altura_barandilla']:.2f} m" if datos["barandilla"] != "ninguna" else "")).replace(".", ",")


class BalconTool(Tool):
    """BALCON: dos puntos del frente, sobre la cara de la fachada, y el lado hacia el que vuela."""
    name = "BALCON"
    sin_dialogos = False

    def start(self):
        from .bim_dialogs import available
        from .unidades_exportacion import exigir_metros

        self.name = type(self).name
        self.documento = require_document(self.ctx)
        self.valores = {**B.POR_DEFECTO, **getattr(self.documento, "_arq_balcon", {})}
        self.puntos = []
        try:
            exigir_metros(self.documento.doc, self.name)
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return
        if self.sin_dialogos:
            self.preguntar(campos(), self.valores, self._aceptar)
        elif not available(self.ctx) or self._ficha():
            self._pedir()
        else:
            self.ctx.finish()

    def _ficha(self):
        ficha, leer = formulario(self.ctx, self.valores)
        if ficha.exec() != 1:
            return False
        self.valores = leer()
        return True

    def _aceptar(self, valores):
        try:
            self.valores = B.normalizar({**self.valores, **valores})
        except ValueError as error:
            raise ErrorValidacionCampo(str(error)) from error
        self._pedir()

    def _pedir(self):
        que = ("primer punto del frente, sobre la cara de la fachada", "segundo punto del frente",
               "lado hacia el que vuela")[len(self.puntos)]
        self.prompt(f"{self.name}: {que} [Ficha/Fin]:")

    def on_option(self, texto):
        opcion = str(texto).strip().casefold()
        if opcion in ("fin", "f"):
            self.ctx.finish()
            return True
        if opcion in ("ficha", "i"):
            if self.sin_dialogos:
                self.preguntar(campos(), self.valores, self._aceptar)
            else:
                self._ficha()
                self._pedir()
            return True
        return False

    def on_point(self, punto):
        punto = (float(punto[0]), float(punto[1]))
        if len(self.puntos) < 2:
            self.puntos.append(punto)
            self._pedir()
            return
        from .level_layers import RouteLevels
        from .transactions import SafeArchitecturalCommand, apply_architectural_change

        try:
            pasos, datos = B.ordenes(self.documento, *self.puntos, punto, self.valores)
            apply_architectural_change(self.ctx, SafeArchitecturalCommand("ARQ balcón", [*pasos, RouteLevels()]))
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: no se crea ({error})")
            self.puntos = []
            self._pedir()
            return
        self.documento._arq_balcon = {k: v for k, v in datos.items() if k != "name"}
        self.ctx.echo(f"{self.name}: " + resumen(datos) + ". Edítelo como forjado y como defensa.")
        self.puntos = []
        self._pedir()

    def preview_segments(self, cursor):
        if not self.puntos or getattr(self, "_campos_texto", None) is not None:
            return []
        if len(self.puntos) == 1:
            return [(self.puntos[0], tuple(cursor[:2]))]
        try:
            contorno, _n = B.trazado(*self.puntos, cursor, float(self.valores["vuelo"]))
        except ValueError:
            return [tuple(self.puntos)]
        return list(zip(contorno, contorno[1:] + contorno[:1]))

    def on_enter(self):
        self.ctx.finish()

    def on_cancel(self):
        self.ctx.finish()


class BalconTexto(PreguntasTexto, BalconTool):
    name = "-BALCON"
    sin_dialogos = True


def formulario(ctx, valores):
    """(diálogo, leer) con los datos del balcón."""
    nota = ("Señale dos puntos del frente sobre la cara de la fachada y el lado hacia el que vuela. "
            "Es un forjado de la clase «balcón» con su defensa: sombrea las ventanas de debajo.")
    ficha, leer = ficha_campos(ctx, "Balcón o voladizo", campos(), {**B.POR_DEFECTO, **deepcopy(valores)},
                               B.normalizar, nota, resumen)
    controles = ficha._arq

    def defensa(*_):
        controles["altura_barandilla"].setEnabled(controles["barandilla"].currentData() != "ninguna")

    controles["barandilla"].currentIndexChanged.connect(defensa)
    defensa()
    return ficha, leer


def ficha_campos(ctx, titulo, lista, inicial, normalizar, nota="", resumen_=None):
    """(diálogo, leer) sencillo para una lista de ``Campo``: números, opciones y textos."""
    from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QLabel,
                                   QLineEdit, QVBoxLayout)

    from .bim_dialogs import padre_dialogo as _parent

    ficha = QDialog(_parent(ctx))
    ficha.setWindowTitle(titulo)
    principal = QVBoxLayout(ficha)
    forma, controles = QFormLayout(), {}
    for campo in lista:
        if campo.tipo == "opcion":
            control = QComboBox()
            for nombre, valor in campo.opciones:
                control.addItem(nombre, valor)
            seleccionar_dato(control, inicial[campo.clave])
        elif campo.tipo == "texto":
            control = QLineEdit(str(inicial[campo.clave]))
        else:
            control = QDoubleSpinBox()
            control.setDecimals(3)
            control.setSingleStep(0.05)
            control.setRange(campo.minimo if campo.minimo is not None else -1e5, campo.maximo or 1e5)
            control.setSuffix(" m")
            control.setValue(inicial[campo.clave])
        controles[campo.clave] = control
        forma.addRow(campo.titulo, control)
    principal.addLayout(forma)
    if nota:
        texto = QLabel(nota)
        texto.setWordWrap(True)
        principal.addWidget(texto)
    aviso = QLabel()
    aviso.setWordWrap(True)
    principal.addWidget(aviso)
    botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    botones.accepted.connect(ficha.accept)
    botones.rejected.connect(ficha.reject)
    principal.addWidget(botones)

    def leer():
        datos = {}
        for campo in lista:
            control = controles[campo.clave]
            if campo.tipo == "opcion":
                datos[campo.clave] = control.currentData()
            elif campo.tipo == "texto":
                datos[campo.clave] = control.text()
            else:
                datos[campo.clave] = control.value()
        return normalizar({**inicial, **datos})

    def actualizar(*_):
        try:
            datos = leer()
            aviso.setText(resumen_(datos) if resumen_ else "")
            botones.button(QDialogButtonBox.Ok).setEnabled(True)
        except ValueError as error:
            aviso.setText(str(error))
            botones.button(QDialogButtonBox.Ok).setEnabled(False)

    for control in controles.values():
        senal = getattr(control, "valueChanged", None) or getattr(control, "currentIndexChanged", None) \
            or control.textChanged
        senal.connect(actualizar)
    ficha._arq = {**controles, "aviso": aviso}
    ficha.resize(420, 300 + 30 * len(lista))
    actualizar()
    return ficha, leer
