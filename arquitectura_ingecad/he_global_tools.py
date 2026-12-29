# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: HEGLOBAL y -HEGLOBAL: K y qsol,jul del edificio con puentes térmicos, y sus datos de proyecto.
"""Orden HEGLOBAL.

Mide la envolvente (``he_global_modelo``), calcula K y qsol,jul
(``he_global``) y escribe el resultado, las hipótesis y lo que falta. La
opción «Datos» declara lo que el modelo no puede deducir: tipo de
intervención, grupo del atlas de cada familia de encuentros y U de suelos y
cubierta sin composición. Ficha y texto comparten campos; se guarda con
``parameters_arq.guardar_parametros`` (un Deshacer).
"""
from copy import deepcopy

from tools.base import Tool

from .compat import require_document
from .linea_campos import Campo, ContextoLinea, PreguntasTexto

MAX_PENDIENTES = 12


def campos():
    from . import he_global as G
    from . import puentes_termicos as T

    lista = [Campo("intervencion", "Tipo de intervención", "opcion", tuple(G.INTERVENCIONES))]
    for familia in T.ELEGIBLES:
        supuesto = T.desfavorable(familia)
        opciones = ((f"Sin declarar (se supone el grupo {supuesto})", 0),) + tuple(
            (f"Grupo {g}: {d}", g) for g, d in T.grupos(familia))
        lista.append(Campo("psi." + familia, T.ATLAS[familia][0], "opcion", opciones))
    for clave, titulo in G.DECLARABLES:
        lista.append(Campo(clave, titulo + " (W/m²K; Sin_fijar)", "opcional", minimo=0.05, maximo=10.0))
    lista.append(Campo("referencia", "Referencia de las U y grupos declarados", "texto"))
    return lista


def valores_iniciales(general):
    from . import he_global as G

    datos = G.config(general)
    planos = {k: v for k, v in datos.items() if k != "psi"}
    from . import puentes_termicos as T

    planos.update({"psi." + f: datos["psi"].get(f, 0) for f in T.ELEGIBLES})
    return planos


def aplicar(valores_arq, planos):
    """Copia de la configuración con los datos HE globales de ``planos``, validada."""
    from . import he_global as G

    nuevo = deepcopy(valores_arq)
    datos = {k: v for k, v in planos.items() if not k.startswith("psi.")}
    datos["psi"] = {k[4:]: v for k, v in planos.items() if k.startswith("psi.") and v}
    nuevo["general"]["he_global"] = G.validar_config({**G.DEFECTOS, **datos})
    return nuevo


def _num(valor, decimales=2):
    return "—" if valor is None else f"{valor:.{decimales}f}".replace(".", ",")


def informe(documento):
    """Líneas del informe HEGLOBAL para la línea de órdenes."""
    from . import he_global as G
    from . import puentes_termicos as T
    from .he_global_modelo import medir
    from .parameters_arq import load_defaults

    valores = load_defaults(documento)
    general, uso = valores["general"], valores["usos"]["uso_dbhe"]
    medicion = medir(documento.doc)
    r = G.calcular(medicion, general, uso)
    lineas = [
        f"HEGLOBAL: recintos interiores {medicion['recintos']}; uso DB-HE {uso}; "
        + dict((v, t) for t, v in G.INTERVENCIONES)[r["intervencion"]].lower(),
        f"  A intercambio {_num(r['area_intercambio'])} m²; V {_num(r['volumen'])} m³; "
        f"V/A {_num(r['compacidad'])} m; A útil {_num(r['area_util'])} m²",
        f"  Σ A·U {_num(r['suma_AU'])} W/K; Σ ψ·L {_num(r['suma_psiL'])} W/K",
        f"  K = {_num(r['K'])} W/m²K ≤ Klim {_num(r['K_lim'])}: {r['estado_K']}",
        f"  qsol,jul = {_num(r['qsol_jul'])} kWh/m²·mes ≤ {_num(r['qsol_jul_lim'])}: {r['estado_qsol']}",
    ]
    if r.get("FF_simplificado"):
        lineas.append(f"  qsol,jul toma FF = 0,25 simplificado (DB-HE, Anejo A) en {r['FF_simplificado']} "
                      "hueco(s) sin fracción de vidrio declarada")
    familias = {}
    for e in medicion["encuentros"]:
        clave = (e["familia"], e["grupo"], e["supuesto"])
        total = familias.setdefault(clave, [0.0, 0.0, False])
        total[0] += e["longitud"]
        total[1] += (e["psi"] or 0.0) * e["longitud"]
        total[2] = total[2] or e["fuera_de_tabla"]
    if familias:
        lineas.append("  Puentes térmicos (Ψi del DA DB-HE/3):")
    for (familia, grupo, supuesto), (largo, psil, fuera) in sorted(familias.items()):
        nota = " (grupo supuesto: declárelo en Datos)" if supuesto else ""
        nota += " (fuera de la tabla: se toma el extremo)" if fuera else ""
        lineas.append(f"    {T.ATLAS[familia][0]}, grupo {grupo}: L {_num(largo)} m, ψ·L {_num(psil)} W/K{nota}")
    for titulo, lista in (("K", r["pendientes_K"]), ("qsol,jul", r["pendientes_qsol"])):
        for texto in lista[:MAX_PENDIENTES]:
            lineas.append(f"  Falta para {titulo}: {texto}")
        if len(lista) > MAX_PENDIENTES:
            lineas.append(f"  … y {len(lista) - MAX_PENDIENTES} datos más para {titulo}")
    lineas.append("  Medición por la cara interior de los recintos interiores; medianeras fuera (btr = 0); "
                  "no incluye umbrales ni puentes puntuales. Comprobación de ayuda: no certifica el proyecto.")
    return lineas


def formulario(ctx, planos):
    from PySide6.QtWidgets import QComboBox, QFormLayout, QLineEdit

    from .bim_dialogs import crear_dialogo as _dialog

    cuadro, disposicion, botones = _dialog(
        ctx, "ARQBIM-CTEX — Datos de K y qsol,jul",
        "Grupos del atlas de puentes térmicos (DA DB-HE/3) y U de suelos y cubierta sin capas.")
    lista = campos()
    controles = {}
    forma = QFormLayout()
    disposicion.addLayout(forma)
    for campo in lista:
        if campo.tipo == "opcion":
            control = QComboBox()
            for etiqueta, valor in campo.opciones_de(planos):
                control.addItem(etiqueta, valor)
            control.setCurrentIndex(max(0, control.findData(planos[campo.clave])))
        else:
            control = QLineEdit(campo.mostrar(planos[campo.clave], planos))
        controles[campo.clave] = control
        forma.addRow(campo.titulo, control)
    disposicion.addWidget(botones)

    def leer():
        salida = {}
        for campo in lista:
            control = controles[campo.clave]
            if campo.tipo == "opcion":
                salida[campo.clave] = control.currentData()
            elif campo.tipo == "opcional":
                texto = control.text().strip()
                salida[campo.clave] = campo.leer(texto, salida) if texto else None
            else:
                salida[campo.clave] = control.text().strip()
        return salida

    return cuadro, leer


class HeGlobalTool(PreguntasTexto, Tool):
    name = "HEGLOBAL"
    solo_texto = False

    def start(self):
        self.name = type(self).name
        self._campos_texto = None
        if self.solo_texto:
            self.ctx = ContextoLinea(self.ctx)
        self._informe()
        self.prompt(f"{self.name} [Datos] <Salir>:")

    def _informe(self):
        try:
            for linea in informe(require_document(self.ctx)):
                self.ctx.echo(linea)
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")

    def _datos(self):
        from .bim_dialogs import available
        from .parameters_arq import load_defaults

        self._valores = load_defaults(require_document(self.ctx))
        planos = valores_iniciales(self._valores["general"])
        if self.solo_texto or not available(self.ctx):
            self.preguntar(campos(), planos, self._guardar)
            return
        from PySide6.QtWidgets import QDialog

        cuadro, leer = formulario(self.ctx, planos)
        while cuadro.exec() == QDialog.Accepted:
            try:
                self._guardar(leer())
                return
            except ValueError as error:
                from PySide6.QtWidgets import QMessageBox

                QMessageBox.warning(cuadro, "HEGLOBAL", str(error))
        self.ctx.finish()

    def _guardar(self, planos):
        from .parameters_arq import guardar_parametros

        nuevo = aplicar(self._valores, planos)
        guardar_parametros(self.ctx, nuevo)
        self._informe()
        self.ctx.finish()

    def on_enter(self):
        if self._campos_texto is not None:
            return super().on_enter()
        self.ctx.finish()
        return True

    def on_option(self, texto):
        if self._campos_texto is not None:
            return super().on_option(texto)
        if str(texto).strip().casefold() in ("datos", "d"):
            try:
                self._datos()
            except ValueError as error:
                self.ctx.echo(f"{self.name}: {error}")
                self.ctx.finish()
            return True
        return False


class HeGlobalTexto(HeGlobalTool):
    name = "-HEGLOBAL"
    solo_texto = True
