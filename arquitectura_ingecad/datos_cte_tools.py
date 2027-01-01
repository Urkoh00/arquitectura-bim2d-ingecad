# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: DATOSCTE y -DATOSCTE: declaran los datos de radón, incendio, aparcamiento, rayo, saneamiento, agua caliente y fotovoltaica.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Orden DATOSCTE.

La ficha reúne los diez apartados de ``datos_cte`` en pestañas y los guarda
juntos, con un solo Deshacer. La línea de órdenes pregunta los de un apartado.
Las dos usan los mismos campos. Al terminar se escribe el estado de las
exigencias que dependen de ellos.
"""
from __future__ import annotations

from tools.base import Tool

from . import datos_cte as D
from .compat import require_document
from .linea_campos import ContextoLinea, PreguntasTexto


def informe(documento):
    """Líneas con el estado de las filas del panel que dependen de estos datos."""
    from . import cumplimiento as C
    from .parameters_arq import load_defaults

    filas = C.bloque_recintos(documento.doc, load_defaults(documento), C.manejadores_de(documento.doc))
    salida = []
    for f in filas:
        if not D.apartado_de(f["clave"]):
            continue
        salida.append(f"[{f['estado']}] {f['exigencia']}" + (f": {f['valor']}" if f["valor"] else ""))
        salida += [f"    · {d['texto']}" for d in f["detalle"] if d["estado"] not in ("CUMPLE", "NO APLICA")]
    return salida


def formulario(ctx, valores):
    """(diálogo, leer): ``leer()`` da PARAMETROSARQ con todos los apartados aplicados."""
    from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QLabel, QLineEdit, QTabWidget, QWidget

    from .bim_dialogs import crear_dialogo as _dialog

    cuadro, disposicion, botones = _dialog(
        ctx, "ARQBIM-CTEX — Datos del CTE que no están en el dibujo",
        "Radón, fachadas, instalaciones contra incendios, bomberos, aparcamiento, protección contra el rayo, saneamiento, "
        "agua caliente, fotovoltaica y ruido. "
        "Lo que deje sin declarar queda PENDIENTE en CUMPLIMIENTOCTE.")
    general, pestanas, apartados = valores["general"], QTabWidget(), {}
    ancho = 0
    for apartado, titulo in D.APARTADOS:
        pagina, planos, controles = QWidget(), D.planos(apartado, general), {}
        forma = QFormLayout(pagina)
        for campo in D.campos(apartado, general):
            valor = planos[campo.clave]
            if campo.tipo == "opcion":
                control = QComboBox()
                for etiqueta, dato in campo.opciones_de(planos):
                    control.addItem(etiqueta, dato)
                control.setCurrentIndex(max(0, control.findData(valor)))
            elif campo.tipo == "logico":
                control = QCheckBox(campo.titulo)
                control.setChecked(bool(valor))
            else:
                control = QLineEdit(campo.mostrar(valor, planos))
                control.setPlaceholderText("Sin declarar")
            controles[campo.clave] = (campo, control)
            if campo.tipo == "logico":
                forma.addRow(control)
            else:
                control.setMinimumWidth(250)
                rotulo = QLabel(campo.titulo.replace(" (Sin_fijar: sin declarar)", "") + ":")
                ancho = max(ancho, rotulo.sizeHint().width())
                forma.addRow(rotulo, control)
        pestanas.addTab(pagina, titulo)
        apartados[apartado] = (controles, forma)
    disposicion.addWidget(pestanas)
    disposicion.addWidget(botones)
    cuadro.setMinimumWidth(ancho + 320)       # sin esto Qt recorta los rótulos en pantallas pequeñas

    def vistos(controles):
        """Valores de las listas y casillas, que son los que muestran u ocultan otros campos."""
        return {c.clave: (w.currentData() if c.tipo == "opcion" else w.isChecked())
                for c, w in controles.values() if c.tipo in ("opcion", "logico")}

    def actualizar(*_):
        for controles, forma in apartados.values():
            ahora = vistos(controles)
            for campo, control in controles.values():
                if campo.cuando is not None:
                    forma.setRowVisible(control, bool(campo.visible(ahora)))

    for controles, _forma in apartados.values():
        for campo, control in controles.values():
            if campo.tipo == "opcion":
                control.currentIndexChanged.connect(actualizar)
    actualizar()

    def leer():
        salida = valores
        for (apartado, titulo), (controles, _forma) in zip(D.APARTADOS, apartados.values()):
            planos = vistos(controles)
            for campo, control in controles.values():
                if campo.tipo in ("opcion", "logico"):
                    continue
                texto = control.text().strip()
                try:
                    planos[campo.clave] = (campo.leer(texto, planos) if texto else None if campo.tipo == "opcional" else "")
                except ValueError as error:
                    raise ValueError(f"{titulo}, «{campo.titulo}»: {error}") from error
            salida = D.aplicar(salida, apartado, planos)
        return salida

    cuadro._arq = {a: {k: w for k, (_c, w) in c.items()} for a, (c, _f) in apartados.items()}
    return cuadro, leer


class DatosCteTool(PreguntasTexto, Tool):
    name = "DATOSCTE"
    solo_texto = False

    def start(self):
        from .bim_dialogs import available
        from .parameters_arq import load_defaults

        self.name = type(self).name
        self._campos_texto = None
        if self.solo_texto:
            self.ctx = ContextoLinea(self.ctx)
        try:
            self._valores = load_defaults(require_document(self.ctx))
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return
        if not self.solo_texto and available(self.ctx):
            self._ficha()
            return
        self._informe()
        self.prompt(f"{self.name} [{'/'.join(t for _c, t in D.APARTADOS)}] <Salir>:")

    def _ficha(self):
        from PySide6.QtWidgets import QDialog, QMessageBox

        cuadro, leer = formulario(self.ctx, self._valores)
        while cuadro.exec() == QDialog.Accepted:
            try:
                self._guardar(leer())
                return
            except ValueError as error:
                QMessageBox.warning(cuadro, self.name, str(error))
        self.ctx.finish()

    def _guardar(self, nuevo):
        from .parameters_arq import guardar_parametros

        if nuevo == self._valores:
            self.ctx.echo(f"{self.name}: sin cambios")
        else:
            guardar_parametros(self.ctx, nuevo)
        self._informe()
        self.ctx.finish()

    def _informe(self):
        for linea in informe(require_document(self.ctx)):
            self.ctx.echo(linea)

    def on_enter(self):
        if self._campos_texto is not None:
            return super().on_enter()
        self.ctx.finish()
        return True

    def on_option(self, texto):
        if self._campos_texto is not None:
            return super().on_option(texto)
        from .planta_recintos import llano

        pedido = llano(texto)
        apartado = next((c for c, t in D.APARTADOS if pedido and llano(t).startswith(pedido)), None)
        if apartado is None:
            return False
        general = self._valores["general"]
        self.preguntar(D.campos(apartado, general), D.planos(apartado, general),
                       lambda planos: self._guardar(D.aplicar(self._valores, apartado, planos)))
        return True


class DatosCteTexto(DatosCteTool):
    name = "-DATOSCTE"
    solo_texto = True
