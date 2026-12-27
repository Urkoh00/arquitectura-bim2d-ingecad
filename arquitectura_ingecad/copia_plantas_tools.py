# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: COPIARPLANTA y -COPIARPLANTA: elegir qué se copia y a qué plantas.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Órdenes de copia entre plantas (las reglas están en ``copia_plantas.py``).

Si hay elementos seleccionados al empezar, se propone copiar solo esos; si no,
toda la planta activa. La ficha y la variante por texto hacen las mismas
preguntas y llaman a la misma operación.
"""
from tools.base import Tool

from . import copia_plantas as CP
from .architectural import metadata
from .compat import require_document
from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto

SELECCION = "seleccion"


def _preseleccion(ctx, documento):
    """Entidades ya seleccionadas en el plano al lanzar la orden."""
    marcas = getattr(getattr(ctx, "services", None), "selection", None) or ()
    base = documento.doc.entitydb
    return [e for e in (base.get(h) for h in marcas if isinstance(h, str))
            if e is not None and e.is_alive and metadata(e)]


class Opciones:
    """Lo que se puede elegir en este dibujo, y los valores de partida."""

    def __init__(self, ctx):
        self.documento = require_document(ctx)
        dibujo = self.documento.doc
        self.niveles = CP.niveles(dibujo)
        self.todo = CP.inventario(dibujo)
        elegidas = _preseleccion(ctx, self.documento)
        self.seleccion = CP.inventario(dibujo, elegidas) if elegidas else {}
        activo = CP.load(dibujo)["active"]
        self.origenes = [(f"Toda la planta «{v['name']}»", v["id"]) for v in self.niveles]
        self.inicial = activo
        if self.seleccion:
            total = sum(len(lista) for clases in self.seleccion.values() for lista in clases.values())
            self.origenes.insert(0, (f"Solo lo seleccionado ({total} elementos)", SELECCION))
            self.inicial = SELECCION

    def grupos(self, origen, clases=None):
        if origen == SELECCION:
            return CP.filtrar(self.seleccion, None, clases)
        return CP.filtrar(self.todo, origen, clases)

    def recuento(self, origen):
        """{clase: cuántos} de lo que se copiaría."""
        salida = {}
        for clases in self.grupos(origen).values():
            for clase, lista in clases.items():
                if clase in CP.CLASES:
                    salida[clase] = salida.get(clase, 0) + len(lista)
        return salida

    def destinos(self, origen):
        """Las plantas a las que se puede copiar: todas menos la de origen."""
        propias = set(self.grupos(origen)) if origen == SELECCION else {origen}
        return [v for v in self.niveles if len(propias) > 1 or v["id"] not in propias]

    def siguiente(self, origen):
        """La planta que se propone: la de encima; en la última, la de debajo."""
        lista = self.destinos(origen)
        alturas = {v["id"]: v["elevation"] for v in self.niveles}
        desde = max(alturas[n] for n in self.grupos(origen)) if self.grupos(origen) else 0.0
        encima = [v for v in lista if v["elevation"] > desde]
        return (encima[0] if encima else lista[-1])["id"]


def informar(ctx, nombre, orden):
    partes = [f"{n} {CP.CLASES[c].lower()}" for c, n in orden.recuento().items()]
    ctx.echo(f"{nombre}: copiado " + ", ".join(partes) + ". Un solo Deshacer lo retira.")
    if orden.omitidos:
        ctx.echo(f"{nombre}: {orden.omitidos} elementos ya estaban en la planta de destino y no se repiten.")
    for aviso in orden.avisos:
        ctx.echo(f"{nombre}: {aviso}.")


class CopiarPlantaTool(Tool):
    name = "COPIARPLANTA"

    def start(self):
        self.name = type(self).name
        try:
            self.opciones = Opciones(self.ctx)
            self.configurar()
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}.")
            self.ctx.finish()

    def configurar(self):
        from .bim_dialogs import available
        if not available(self.ctx):
            raise ValueError("la ficha requiere una ventana; use -COPIARPLANTA para responder por texto")
        cuadro, leer = formulario(self.ctx, self.opciones)
        if cuadro.exec() == 1:
            self.copiar(leer())
        self.ctx.finish()

    def copiar(self, valores):
        grupos = self.opciones.grupos(valores["origen"], valores["clases"])
        orden = CP.copiar(self.ctx, grupos, valores["destinos"], valores["ajustar"])
        informar(self.ctx, self.name, orden)

    def on_enter(self):
        self.ctx.finish()


class CopiarPlantaTexto(PreguntasTexto, CopiarPlantaTool):
    name = "-COPIARPLANTA"

    def configurar(self):
        o = self.opciones

        def destinos(valores):
            lista = o.destinos(valores["origen"])
            return (("Todas", "todas"), *((v["name"], v["id"]) for v in lista))

        def hay(clase):
            return lambda valores: clase in o.recuento(valores["origen"])

        def aceptar(valores):
            clases = [c for c in CP.CLASES if valores["clase." + c] and c in o.recuento(valores["origen"])]
            if not clases:
                raise ErrorValidacionCampo("Elija al menos una clase de elementos", None)
            ids = [v["id"] for v in o.destinos(valores["origen"])]
            self.copiar({"origen": valores["origen"], "clases": clases, "ajustar": valores["ajustar"],
                         "destinos": ids if valores["destino"] == "todas" else [valores["destino"]]})
            self.ctx.finish()

        def cambiar(clave, valor, candidata):
            if clave == "origen":
                candidata["destino"] = o.siguiente(valor)

        valores = {"origen": o.inicial, "ajustar": True, "destino": o.siguiente(o.inicial),
                   **{"clase." + c: True for c in CP.CLASES}}
        self.preguntar([Campo("origen", "Qué se copia", "opcion", tuple(o.origenes)),
                        Campo("destino", "Planta de destino", "opcion", destinos),
                        *(Campo("clase." + c, titulo, "logico", cuando=hay(c)) for c, titulo in CP.CLASES.items()),
                        Campo("ajustar", "Ajustar alturas a la planta de destino", "logico")],
                       valores, aceptar, cambiar)


def formulario(ctx, opciones):
    """(cuadro, función que devuelve lo elegido)."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QListWidget,
                                   QListWidgetItem, QVBoxLayout)
    from .bim_dialogs import crear_dialogo as _dialog

    cuadro, disposicion, botones = _dialog(
        ctx, "ARQBIM-CTEX — Copiar a otras plantas",
        "Cada copia es un elemento nuevo, en el mismo sitio de la planta de destino. "
        "Lo que ya esté allí no se repite.")
    origen = QComboBox()
    for titulo, dato in opciones.origenes:
        origen.addItem(titulo, dato)
    origen.setCurrentIndex(max(0, origen.findData(opciones.inicial)))
    fila = QFormLayout()
    fila.addRow("Qué se copia:", origen)
    disposicion.addLayout(fila)
    columnas = QHBoxLayout()
    grupo_destinos, grupo_clases = QGroupBox("A qué plantas"), QGroupBox("Qué elementos")
    plantas = QListWidget()
    caja = QVBoxLayout(grupo_destinos)
    caja.addWidget(plantas)
    caja = QVBoxLayout(grupo_clases)
    casillas = {}
    for clase, titulo in CP.CLASES.items():
        casillas[clase] = QCheckBox(titulo)
        casillas[clase].setChecked(True)
        caja.addWidget(casillas[clase])
    caja.addStretch()
    columnas.addWidget(grupo_destinos)
    columnas.addWidget(grupo_clases)
    disposicion.addLayout(columnas)
    ajustar = QCheckBox("Ajustar las alturas si la planta de destino es más alta o más baja")
    ajustar.setChecked(True)
    disposicion.addWidget(ajustar)
    aviso = QLabel()
    aviso.setWordWrap(True)
    disposicion.addWidget(aviso)
    disposicion.addWidget(botones)

    def refrescar(*_):
        elegido = origen.currentData()
        plantas.clear()
        for nivel in reversed(opciones.destinos(elegido)):       # la más alta, arriba
            cota = f"{nivel['elevation']:+.2f}".replace(".", ",")
            fila_ = QListWidgetItem(f"{nivel['name']}   ({cota} m)")
            fila_.setData(Qt.UserRole, nivel["id"])
            fila_.setFlags(fila_.flags() | Qt.ItemIsUserCheckable)
            fila_.setCheckState(Qt.Unchecked)
            plantas.addItem(fila_)
        cuenta = opciones.recuento(elegido)
        for clase, casilla in casillas.items():
            casilla.setText(f"{CP.CLASES[clase]} ({cuenta.get(clase, 0)})")
            casilla.setEnabled(clase in cuenta)
        aviso.clear()

    def huecos(*_):
        # Una carpintería no puede ir sin su muro.
        con_muros = casillas["wall"].isChecked() and casillas["wall"].isEnabled()
        casillas["opening"].setEnabled(con_muros and "opening" in opciones.recuento(origen.currentData()))

    def leer():
        return {"origen": origen.currentData(), "ajustar": ajustar.isChecked(),
                "clases": [c for c, casilla in casillas.items() if casilla.isChecked() and casilla.isEnabled()],
                "destinos": [plantas.item(i).data(Qt.UserRole) for i in range(plantas.count())
                             if plantas.item(i).checkState() == Qt.Checked]}

    def aceptar():
        valores = leer()
        try:
            if not valores["destinos"]:
                raise ValueError("Marque al menos una planta de destino")
            if not valores["clases"]:
                raise ValueError("Marque al menos una clase de elementos")
            CP.CopiarPlantas(opciones.documento, opciones.grupos(valores["origen"], valores["clases"]),
                             valores["destinos"], valores["ajustar"])       # solo prepara: no escribe nada
        except ValueError as error:
            aviso.setText(str(error))
            return
        cuadro.accept()

    origen.currentIndexChanged.connect(refrescar)
    origen.currentIndexChanged.connect(huecos)
    casillas["wall"].toggled.connect(huecos)
    botones.accepted.disconnect(cuadro.accept)
    botones.accepted.connect(aceptar)
    refrescar()
    huecos()
    cuadro._arq = {"origen": origen, "plantas": plantas, "clases": casillas, "ajustar": ajustar, "aviso": aviso}
    cuadro.resize(620, 470)
    return cuadro, leer
