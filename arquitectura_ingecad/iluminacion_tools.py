# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ILUMINACIONARQ: uso, potencia, iluminancia, control y luz natural de los recintos designados (DB-HE 3).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Órdenes ILUMINACIONARQ y -ILUMINACIONARQ.

Se designan recintos, o se hace clic dentro de ellos, y se declaran sus datos en
una ficha o por línea. Un dato que no es igual en todos sale como «varios» y, si
no se toca, cada recinto conserva el suyo. Todo se guarda en un solo Deshacer.
"""
from __future__ import annotations
from .controles import seleccionar_dato

from tools.base import Tool

from . import cte_usos
from . import iluminacion_datos as I
from .architectural import metadata
from .compat import require_document
from .linea_campos import Campo, PreguntasTexto

VARIOS = "(varios)"


def campos():
    """Las mismas preguntas en la ficha y en la línea de órdenes."""
    varios = ((VARIOS, VARIOS),)
    usos = (("Sin declarar", ""), *((u, u) for u in cte_usos.LABELS["HE3"]))
    return [
        Campo("uso", "Uso del recinto (tabla 3.1 del DB-HE 3)", "opcion", usos + varios),
        Campo("potencia", "Potencia de cada recinto con equipos auxiliares, en W, o por superficie (6/m2)"),
        Campo("lux", "Iluminancia media mantenida, en lux"),
        Campo("control", "Control del encendido", "opcion", I.CONTROL + varios),
        Campo("natural", "Aprovechamiento de la luz natural", "opcion", I.NATURAL + varios),
    ]


def planos(registro):
    """Los datos de un recinto como los muestran los campos."""
    datos = I.datos_de(registro)
    return {"uso": (registro.get("cte") or {}).get("HE3", ""), "potencia": I.mostrar_potencia(datos),
            "lux": I.mostrar_numero(datos["lux"]) if "lux" in datos else "", "control": datos.get("control", ""),
            "natural": datos.get("natural", "")}


def comunes(por_id):
    """Los datos que comparten todos; los demás, «(varios)»."""
    todos = [planos(metadata(e)) for e in por_id.values()]
    return {c: v if all(t[c] == v for t in todos) else VARIOS for c, v in todos[0].items()}


def _lux(texto):
    from .linea_campos import numero

    return numero(texto, unidades=False) if texto else None


def aplicar(registro, cambios):
    """Registro con los campos cambiados; ValueError si alguno no vale."""
    nuevo, todo = dict(registro), {**planos(registro), **cambios}
    datos = I.validar({**I.leer_potencia(todo["potencia"]), "lux": _lux(todo["lux"]), "control": todo["control"],
                       "natural": todo["natural"]})
    nuevo.pop(I.CAMPO, None)
    if datos:
        nuevo[I.CAMPO] = datos
    if "uso" in cambios:
        etiquetas = {**(registro.get("cte") or {}), "HE3": cambios["uso"]}
        nuevo["cte"] = cte_usos.validate(etiquetas)
        if not nuevo["cte"]:
            nuevo.pop("cte")
    return nuevo


def guardar(ctx, por_id, valores):
    """Aplica lo que no sea «(varios)». Devuelve cuántos recintos cambian."""
    from .architectural_v10 import EditArchitecturalCommand
    from .level_layers import require_unlocked
    from .transactions import SafeArchitecturalCommand

    documento, pasos = require_document(ctx), []
    cambios = {c: v for c, v in valores.items() if v != VARIOS}
    for entidad in por_id.values():
        registro = metadata(entidad)
        nuevo = aplicar(registro, cambios)
        if nuevo != registro:
            require_unlocked(documento, entidad)
            pasos.append(EditArchitecturalCommand(entidad, nuevo))
    if pasos:
        ctx.execute(SafeArchitecturalCommand("ARQ iluminación", pasos))
    return len(pasos)


def informe(documento):
    """Estado de las filas HE 3 del panel."""
    from . import cumplimiento as C
    from .parameters_arq import load_defaults

    filas = C.bloque_recintos(documento.doc, load_defaults(documento), C.manejadores_de(documento.doc))
    salida = []
    for f in filas:
        if f["clave"].startswith("he3"):
            salida.append(f"[{f['estado']}] {f['exigencia']}")
            salida += [f"    · {d['texto']}" for d in f["detalle"] if d["estado"] != "CUMPLE"]
    return salida


def formulario(ctx, valores, cuantos):
    """(diálogo, leer) con los datos de los recintos designados."""
    from PySide6.QtWidgets import QComboBox, QFormLayout, QLabel, QLineEdit

    from .bim_dialogs import crear_dialogo as _dialog

    cuadro, disposicion, botones = _dialog(
        ctx, "ARQBIM-CTEX — Iluminación de los recintos",
        f"{cuantos} recinto{'' if cuantos == 1 else 's'}. Lo que aparezca como «{VARIOS}» conserva el valor de cada uno. "
        "CUMPLIMIENTOCTE calcula el VEEI y la potencia por m².")
    forma, controles, ancho = QFormLayout(), {}, 0
    for campo in campos():
        valor = valores[campo.clave]
        if campo.tipo == "opcion":
            control = QComboBox()
            for titulo, dato in campo.opciones:
                if dato != VARIOS or valor == VARIOS:
                    control.addItem(titulo, dato)
            seleccionar_dato(control, valor)
            control.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        else:
            control = QLineEdit(valor)
            control.setPlaceholderText("Sin declarar")
        control.setMinimumWidth(300)
        rotulo = QLabel(campo.titulo + ":")
        ancho = max(ancho, rotulo.sizeHint().width())
        controles[campo.clave] = (campo, control)
        forma.addRow(rotulo, control)
    disposicion.addLayout(forma)
    disposicion.addWidget(botones)
    cuadro.setMinimumWidth(ancho + 370)

    def leer():
        return {c: w.currentData() if campo.tipo == "opcion" else w.text().strip() for c, (campo, w) in controles.items()}

    cuadro._arq = {c: w for c, (_campo, w) in controles.items()}
    return cuadro, leer


class _Iluminacion(Tool):
    name = "ILUMINACIONARQ"
    wants_selection = True
    solo_texto = False

    def start(self):
        self.name = type(self).name
        self._campos_texto = None
        self.paso, self.por_id = "seleccion", {}

    def on_selection(self, entidades):
        from .arq_properties import resolve_arch_entity

        documento = require_document(self.ctx)
        for entidad in entidades:
            if (metadata(entidad) or {}).get("kind") != "space":
                entidad = resolve_arch_entity(documento, entidad)[0]
            registro = (metadata(entidad) or {}) if entidad is not None else {}
            if registro.get("kind") == "space":
                self.por_id[registro["id"]] = entidad
        if self.por_id:
            self._empieza()
        elif entidades:
            self.ctx.echo(f"{self.name}: la selección no tiene recintos")
            self.ctx.finish()
        else:
            self.paso = "clic"
            self.ctx.prompt(f"{self.name}: haga clic dentro de cada recinto; Intro para seguir [Todos]:")

    def on_point(self, punto):
        from .unidades_tools import recinto_en_punto as _en_punto

        if self.paso != "clic":
            return
        entidad = _en_punto(require_document(self.ctx), punto[:2])
        if entidad is None:
            self.ctx.echo(f"{self.name}: ahí no hay ningún recinto de la planta activa")
            return
        self.por_id[metadata(entidad)["id"]] = entidad
        self.ctx.echo(f"{self.name}: {metadata(entidad).get('name') or 'Recinto'} añadido")

    def on_option(self, texto):
        if self.paso != "clic" or str(texto).strip().lower() not in ("todos", "t"):
            return False
        from .unidades_tools import recintos

        self.por_id = {m["id"]: e for e, m in recintos(require_document(self.ctx))
                       if (m.get("enclosure") or "interior") == "interior"}
        if self.por_id:
            self._empieza()
        else:
            self.ctx.echo(f"{self.name}: no hay recintos interiores en el dibujo")
            self.ctx.finish()
        return True

    def on_enter(self):
        if self.paso == "clic" and self.por_id:
            self._empieza()
        else:
            self.ctx.finish()

    def on_cancel(self):
        self.ctx.finish()

    def _empieza(self):
        from .bim_dialogs import available

        self.paso = "datos"
        valores = comunes(self.por_id)
        if self.solo_texto or not available(self.ctx):
            self.preguntar(campos(), valores, self._guardar)
            return
        from PySide6.QtWidgets import QDialog, QMessageBox

        cuadro, leer = formulario(self.ctx, valores, len(self.por_id))
        while cuadro.exec() == QDialog.Accepted:
            try:
                self._guardar(leer())
                return
            except ValueError as error:
                QMessageBox.warning(cuadro, self.name, str(error))
        self.ctx.finish()

    def _guardar(self, valores):
        cambiados = guardar(self.ctx, self.por_id, valores)
        self.ctx.echo(f"{self.name}: {cambiados} recinto{'' if cambiados == 1 else 's'} cambiado{'' if cambiados == 1 else 's'}")
        for linea in informe(require_document(self.ctx)):
            self.ctx.echo(linea)
        self.ctx.finish()


class IluminacionTool(PreguntasTexto, _Iluminacion):
    pass


class IluminacionTexto(IluminacionTool):
    name = "-ILUMINACIONARQ"
    solo_texto = True
