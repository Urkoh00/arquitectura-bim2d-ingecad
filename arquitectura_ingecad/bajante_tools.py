# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: BAJANTEARQ: inserción, ficha y edición de una bajante de aguas residuales.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Órdenes BAJANTEARQ y -BAJANTEARQ.

Cada punto señalado es una bajante desde la planta activa hasta la cubierta. La
orden sigue hasta Fin: el nombre avanza solo (B1, B2…). La creación y la edición
son las de la escalera, con los datos de ``bajantes``.
"""
from __future__ import annotations
from .controles import seleccionar_dato

from copy import deepcopy

from tools.base import Tool

from . import bajantes as BA
from .escalera_tools import CrearEscalera
from .escaleras_edicion import EditarEscalera
from .incidencias_ejecucion import ERRORES_ORDEN
from .linea_campos import Campo, PreguntasTexto
from .saneamiento_hs5 import DIAMETROS
from .incidencias_ejecucion import primero

#: (palabras de la opción, [claves que pregunta])
OPCIONES = (
    (("diámetro", "diametro", "d"), ("diameter",)),
    (("altura", "a"), ("rise",)),
    (("ventilación", "ventilacion", "v"), ("ventilation", "extension", "walkable")),
    (("nombre", "n"), ("name",)),
)


def campos_edicion():
    """La línea de órdenes, la ficha y -PROPIEDADESARQ comparten estos campos."""
    sale = lambda v: v.get("ventilation") != "aireacion"
    return [
        Campo("name", "Nombre"),
        Campo("diameter", "Diámetro nominal (mm)", "opcion", tuple((str(d), d) for d in DIAMETROS)),
        Campo("rise", "Altura desde su planta hasta la cubierta (m)", "numero", decimales=None),
        Campo("ventilation", "Ventilación", "opcion", tuple((t, v) for v, t in BA.VENTILACION.items())),
        Campo("extension", "Prolongación sobre la cubierta (m)", "numero", decimales=None, cuando=sale),
        Campo("walkable", "Cubierta transitable", "logico", cuando=sale),
    ]


class CrearBajante(CrearEscalera):
    modulo, titulo = BA, "bajante"


class EditarBajante(EditarEscalera):
    name = "ARQ editar bajante"
    modulo = BA


def insertar(ctx, punto, valores):
    """Valida antes de mutar; capa, bloque, referencia y regeneración en un solo Deshacer."""
    from core.layers import NewLayerCommand

    from .compat import require_document
    from .level_layers import RouteLevels
    from .transactions import ArchitecturalRegeneration, SafeArchitecturalCommand

    documento = require_document(ctx)
    orden = CrearBajante(BA.registro(punto, 0.0, valores))
    pasos = [] if BA.CAPA in documento.doc.layers else [NewLayerCommand(BA.CAPA, color=30)]
    ctx.execute(SafeArchitecturalCommand("ARQ bajante", [*pasos, orden, RouteLevels(), ArchitecturalRegeneration()]))
    return orden


def resumen(dibujo, datos):
    from .levels import load

    plantas = BA.plantas(datos, [float(n["elevation"]) for n in load(dibujo)["levels"]])
    salida = ("" if datos["ventilation"] == "aireacion" else
              f", {datos['extension']:.2f} m sobre la cubierta{' transitable' if datos['walkable'] else ''}")
    return (f"{datos['name']}, DN {datos['diameter']}, de {datos['base']:.2f} a {datos['base'] + datos['rise']:.2f} m, "
            f"{len(plantas)} planta{'' if len(plantas) == 1 else 's'}; ventilación "
            f"{BA.VENTILACION[datos['ventilation']].lower()}{salida}").replace(".", ",")


def altura_por_defecto(dibujo, cota):
    """Desde ``cota`` hasta el muro o el forjado más alto del modelo; None si no hay ninguno encima."""
    from .architectural import metadata

    altos = []
    for entidad in dibujo.modelspace():
        datos = metadata(entidad) or {}
        if datos.get("kind") == "wall":
            altos.append(float(datos.get("base", 0.0)) + float(datos.get("height", 0.0)))
        elif datos.get("kind") == "slab":
            altos.append(float(datos.get("base", 0.0)) + float(datos.get("thickness", 0.0)))
    alto = max(altos, default=cota) - cota
    return alto if alto > BA.TOL else None


def siguiente_nombre(dibujo):
    usados = {d["name"] for d, _h in BA.del_dibujo(dibujo, [])}
    return primero((f"B{i}" for i in range(1, len(usados) + 2) if f"B{i}" not in usados), "no se encuentra el dato buscado")


class BajanteTool(Tool):
    name = "BAJANTEARQ"

    def start(self):
        from .bim_dialogs import available
        from .compat import require_document
        from .levels import load

        self.name = type(self).name
        self.documento = require_document(self.ctx)
        catalogo = load(self.documento.doc)
        planta = primero((v for v in catalogo["levels"] if v["id"] == catalogo["active"]), "el nivel no figura en el catálogo de niveles")
        cota = float(planta["elevation"])
        self.values = {**BA.POR_DEFECTO, "base": cota, "level_id": planta["id"], "level": planta["name"],
                       **getattr(self.documento, "_arq_opciones_bajante", {}),
                       "name": siguiente_nombre(self.documento.doc)}
        altura = altura_por_defecto(self.documento.doc, cota)
        if altura is not None:
            self.values["rise"] = altura
        if self.name == "BAJANTEARQ" and available(self.ctx):
            ficha, leer = formulario(self.ctx, self.values)
            if ficha.exec() != 1:
                self.ctx.finish()
                return
            self.values = leer()
        self._prompt()

    def _prompt(self):
        self.ctx.echo(f"{self.name}: " + resumen(self.documento.doc, BA.normalizar(self.values)))
        self.prompt(f"{self.name}: centro de la bajante o [Diámetro/Altura/Ventilación/Nombre/Fin]:")

    def on_point(self, p):
        try:
            orden = insertar(self.ctx, (float(p[0]), float(p[1])), self.values)
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: no se inserta ({error})")
            self._prompt()
            return
        self.documento._arq_opciones_bajante = {
            k: orden.datos[k] for k in ("diameter", "ventilation", "extension", "walkable")}
        self.ctx.echo(f"{self.name}: insertada " + resumen(self.documento.doc, orden.datos))
        self.values["name"] = siguiente_nombre(self.documento.doc)
        self._prompt()

    def on_option(self, text):
        opcion = str(text).strip().casefold()
        if opcion in ("fin", "f"):
            self.ctx.finish()
            return True
        claves = next((c for palabras, c in OPCIONES if opcion in palabras), None)
        if claves is None:
            return False
        for campo in campos_edicion():
            if campo.clave in claves and campo.visible(self.values):
                self._pedir(campo)
        self._prompt()
        return True

    def _pedir(self, campo):
        actual = self.values[campo.clave]
        opciones = (("Sí", True), ("No", False)) if campo.tipo == "logico" else campo.opciones
        if opciones:
            titulos = {v: t for t, v in opciones}
            texto = self.ctx.ask_choice(campo.titulo, [t for t, _v in opciones], titulos[actual])
        else:
            texto = self.ctx.ask_text(campo.titulo, str(actual).replace(".", ",") if campo.tipo == "numero" else actual)
        if texto is None:
            return
        try:
            candidata = {**self.values, campo.clave: campo.leer(texto, self.values)}
            BA.normalizar(candidata)
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            return
        self.values = candidata

    def preview_segments(self, cursor):
        datos = {**BA.normalizar(self.values), "position": [cursor[0], cursor[1]]}
        segmentos = []
        for trazo in BA.simbolo(datos):
            puntos = [BA.a_planta(datos, p) for p in trazo["points"]]
            segmentos.extend(zip(puntos, puntos[1:] + puntos[:1] if trazo["closed"] else puntos[1:]))
        return segmentos

    def on_enter(self):
        self.ctx.finish()

    def on_cancel(self):
        self.ctx.finish()


class BajanteTexto(PreguntasTexto, BajanteTool):
    """Cada opción pide sus valores en la línea."""
    name = "-BAJANTEARQ"

    def on_option(self, text):
        if getattr(self, "_campos_texto", None) is not None:
            return PreguntasTexto.on_option(self, text)
        claves = next((c for palabras, c in OPCIONES if str(text).strip().casefold() in palabras), None)
        if claves is None:
            return BajanteTool.on_option(self, text)

        def aceptar(valores):
            candidata = {**self.values, **{k: valores[k] for k in claves if k in valores}}
            BA.normalizar(candidata)
            self.values = candidata
            self._prompt()

        self.preguntar([c for c in campos_edicion() if c.clave in claves], {k: self.values[k] for k in claves}, aceptar)
        return True


def formulario(ctx, valores):
    """(diálogo, leer) con los datos de la bajante."""
    from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QLabel,
                                   QLineEdit, QVBoxLayout)

    from .bim_dialogs import padre_dialogo as _parent

    inicial = {**BA.POR_DEFECTO, **deepcopy(valores)}
    ficha = QDialog(_parent(ctx))
    ficha.setWindowTitle("Bajante de aguas residuales")
    principal = QVBoxLayout(ficha)
    principal.addWidget(QLabel(f"Planta más baja: {inicial.get('level', 'planta activa')} · {inicial['base']:.2f} m"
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
            control.setChecked(inicial[campo.clave])
        elif campo.tipo == "texto":
            control = QLineEdit(str(inicial[campo.clave]))
        else:
            control = QDoubleSpinBox()
            control.setDecimals(3)
            control.setSingleStep(0.1)
            control.setRange(0.0, 1000)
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
        return BA.normalizar(datos)

    aviso = QLabel("CUMPLIMIENTOCTE comprueba el diámetro, la ventilación y la distancia a los aparatos (DB-HS 5).")
    aviso.setWordWrap(True)
    principal.addWidget(aviso)
    botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    botones.accepted.connect(ficha.accept)
    botones.rejected.connect(ficha.reject)
    principal.addWidget(botones)

    def actualizar(*_):
        sale = controles["ventilation"].currentData() != "aireacion"
        controles["extension"].setEnabled(sale)
        controles["walkable"].setEnabled(sale)
        botones.button(QDialogButtonBox.Ok).setEnabled(controles["rise"].value() > 0)

    controles["ventilation"].currentIndexChanged.connect(actualizar)
    controles["rise"].valueChanged.connect(actualizar)
    ficha._arq = {**controles, "aviso": aviso}
    ficha.resize(480, 360)
    actualizar()
    return ficha, leer
