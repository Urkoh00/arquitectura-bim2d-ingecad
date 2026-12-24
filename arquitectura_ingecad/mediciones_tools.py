# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: MEDICIONESARQ: mide el modelo, asigna partidas de la base BC3 y exporta las mediciones.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Órdenes MEDICIONESARQ y -MEDICIONESARQ.

La ficha lista los grupos medidos y busca en la base del usuario las partidas
que les corresponden. Los cambios se guardan en el dibujo con un solo Deshacer,
al pulsar Guardar o Exportar. La línea de órdenes hace lo mismo por pasos.
"""
from __future__ import annotations
from . import calculos_orden

from pathlib import Path

from tools.base import Tool

from . import bc3
from . import mediciones as M
from .compat import document_of, require_document
from .incidencias_ejecucion import ERRORES_ORDEN
from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto


def cifra(valor):
    return f"{valor:,.2f}".replace(",", "\N{NO-BREAK SPACE}").replace(".", ",")


def texto_huecos(valor, general):
    """«todos», «ninguno» o «> 2,00 m²»; con asterisco, si la partida no lo dice y rige el valor general."""
    nota, valor = ("*", general) if valor is None else ("", valor)
    return ("todos" if not valor else "ninguno" if valor >= M.SIN_DESCONTAR else f"> {cifra(valor)} m²") + nota


HUECOS = (("Lo que diga la partida", "partida"), ("Todos", 0.0), ("Los de más de 1 m²", 1.0), ("Los de más de 2 m²", 2.0),
          ("Los de más de 3 m²", 3.0), ("Los de más de 4 m²", 4.0), ("Ninguno", M.SIN_DESCONTAR))


def ruta_sugerida(documento):
    ruta = getattr(documento, "path", None)
    return Path(ruta).with_name(Path(ruta).stem + "_mediciones.bc3") if ruta else Path("mediciones.bc3")


def exportar(ctx, ruta):
    """Escribe el BC3 y cuenta el resultado en la línea de órdenes. Devuelve una frase para la ficha."""
    ruta = Path(ruta)
    if ruta.suffix.lower() != ".bc3":
        ruta = ruta.with_name(ruta.name + ".bc3")
    try:
        hecho = calculos_orden.exportar_mediciones(require_document(ctx), ruta)
    except ERRORES_ORDEN as error:
        ctx.echo(f"MEDICIONESARQ: no se exporta ({error})")
        return f"No se exporta: {error}"
    frase = f"{hecho['partidas']} partidas en {ruta}"
    ctx.echo("MEDICIONESARQ: " + frase)
    for aviso in hecho["avisos"]:
        ctx.echo("    · " + aviso)
    if hecho["sin_base"]:
        ctx.echo(f"    · Sin partida de la base, con código propio: {'; '.join(hecho['sin_base'])}")
        frase += f". {len(hecho['sin_base'])} sin partida de la base"
    return frase


class MedicionesTool(PreguntasTexto, Tool):
    name = "MEDICIONESARQ"
    solo_texto = False

    def start(self):
        from .bim_dialogs import available
        from .parameters_arq import load_defaults

        self.name, self._campos_texto = type(self).name, None
        try:
            self.documento = require_document(self.ctx)
            self.valores = load_defaults(self.documento)
            self._medir()
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return
        if not self.grupos:
            self.ctx.echo(f"{self.name}: no hay nada que medir en el dibujo")
            self.ctx.finish()
            return
        if not self.solo_texto and available(self.ctx):
            formulario(self.ctx, self.valores).exec()
            self.ctx.finish()
            return
        self._lista()
        self._opciones()

    def _medir(self):
        self.grupos, avisos = calculos_orden.medir(self.documento.doc)
        for aviso in avisos:
            self.ctx.echo(f"{self.name}: {aviso}")

    def _lista(self):
        datos = M.config(self.valores["general"])
        asignadas = datos["asignaciones"]
        for i, g in enumerate(self.grupos, 1):
            partidas = ", ".join(p["codigo"] for p in asignadas.get(g.clave, [])) or "sin partida"
            self.ctx.echo(f"[{i}] {g.resumen}: {cifra(g.cantidad(descuento=datos['descuento']))} {g.unidad}; {partidas}")

    def _opciones(self):
        self.prompt(f"{self.name} [Lista/Base/Partida/Quitar/Descuento/Exportar] <Salir>:")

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
        opcion = next((n for n in ("lista", "base", "partida", "quitar", "descuento", "exportar") if pedido and n.startswith(pedido)), None)
        if opcion is None:
            return False
        numero = Campo("numero", "Número del elemento en la lista", "entero", minimo=1, maximo=len(self.grupos))
        if opcion == "lista":
            self._lista()
            self._opciones()
        elif opcion == "base":
            self.preguntar([Campo("ruta", "Ruta de la base (.bc3 o .zip)")], {"ruta": M.ruta_base()}, self._base)
        elif opcion == "partida":
            self.preguntar([numero, Campo("texto", "Código de la partida, o palabras para buscarla"),
                            Campo("factor", "Veces que se cuenta", "real", minimo=0.01, maximo=1000.0),
                            Campo("huecos", "Huecos que descuenta", "opcion", HUECOS)],
                           {"numero": 1, "texto": "", "factor": 1.0, "huecos": "partida"}, self._partida)
        elif opcion == "quitar":
            self.preguntar([numero, Campo("codigo", "Código que quita; vacío, todas")], {"numero": 1, "codigo": ""}, self._quitar)
        elif opcion == "descuento":
            self.preguntar([Campo("m2", "Si la partida no lo dice, se descuentan los huecos de más de, en m²", "real", minimo=0.0, maximo=100.0)],
                           {"m2": M.config(self.valores["general"])["descuento"]}, self._descuento)
        else:
            self.preguntar([Campo("ruta", "Ruta del fichero BC3")], {"ruta": str(ruta_sugerida(self.documento))}, self._exportar)
        return True

    def _guardar(self, nuevo):
        from .parameters_arq import guardar_parametros

        if nuevo != self.valores:
            guardar_parametros(self.ctx, nuevo)
            self.valores = nuevo
        self._opciones()

    def _base(self, v):
        try:
            base = M.elegir_base(v["ruta"].strip())
        except (ValueError, OSError) as error:
            raise ErrorValidacionCampo(str(error), clave="ruta") from error
        self.ctx.echo(f"{self.name}: base con {len(base.partidas)} partidas")
        self._opciones()

    def _partida(self, v):
        base, grupo = M.abrir_base(), self.grupos[v["numero"] - 1]
        if v["texto"].strip().rstrip("#") in base.partidas:
            try:
                nueva = M.asignar(self.valores, grupo, M.partida(base, v["texto"], v["factor"], None if v["huecos"] == "partida" else v["huecos"]))
            except ValueError as error:
                raise ErrorValidacionCampo(str(error), clave="texto") from error
            self.ctx.echo(f"{self.name}: {v['texto'].strip()} asignada a «{grupo.resumen}»")
            self._guardar(nueva)
            return
        hallados = base.buscar(v["texto"] or grupo.busqueda, grupo.unidades, 20, grupo.capitulo == "DEM")
        for c in hallados:
            self.ctx.echo(f"    {c.codigo} · {c.unidad} · {c.resumen}")
        raise ErrorValidacionCampo("Escriba el código de una de estas partidas" if hallados else "Ninguna partida tiene esas palabras",
                                   clave="texto")

    def _quitar(self, v):
        self._guardar(M.quitar(self.valores, self.grupos[v["numero"] - 1].clave, v["codigo"].strip() or None))

    def _descuento(self, v):
        datos = M.config(self.valores["general"])
        datos["descuento"] = v["m2"]
        self._guardar(M.con(self.valores, datos))
        self._lista()

    def _exportar(self, v):
        exportar(self.ctx, v["ruta"].strip())
        self._opciones()


class MedicionesTexto(MedicionesTool):
    name = "-MEDICIONESARQ"
    solo_texto = True


def formulario(ctx, valores):
    """Ficha de mediciones. ``_arq`` da acceso a sus controles y funciones."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QHBoxLayout, QHeaderView,
                                   QLabel, QLineEdit, QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout)

    from .bim_dialogs import padre_dialogo as _parent
    from .parameters_arq import guardar_parametros

    documento = document_of(ctx)
    estado = {"valores": valores, "guardados": valores, "grupos": [], "base": None}
    cuadro = QDialog(_parent(ctx))
    cuadro.setWindowTitle("ARQBIM-CTEX — Mediciones del modelo")
    principal = QVBoxLayout(cuadro)

    def tabla(cabeceras, ancha, multiple=False):
        arbol = QTreeWidget()
        arbol.setHeaderLabels(cabeceras)
        arbol.setRootIsDecorated(False)
        arbol.setUniformRowHeights(True)
        arbol.setAlternatingRowColors(True)
        arbol.setSelectionMode(QAbstractItemView.ExtendedSelection if multiple else QAbstractItemView.SingleSelection)
        for i in range(len(cabeceras)):
            arbol.header().setSectionResizeMode(i, QHeaderView.Stretch if i == ancha else QHeaderView.ResizeToContents)
        arbol.header().setStretchLastSection(False)
        return arbol

    fila = QHBoxLayout()
    rotulo_base, elegir = QLabel(), QPushButton("Elegir base…")
    fila.addWidget(rotulo_base, 1)
    fila.addWidget(elegir)
    principal.addLayout(fila)
    elementos = tabla(["Capítulo", "Elementos del modelo", "Cantidad", "Ud", "Partidas de la base"], 1, True)
    principal.addWidget(elementos, 3)
    fila = QHBoxLayout()
    fila.addWidget(QLabel("Partidas de lo señalado:"), 1)
    descuento = QDoubleSpinBox()
    descuento.setRange(0.0, 100.0)
    descuento.setDecimals(2)
    descuento.setSingleStep(0.5)
    descuento.setValue(M.config(valores["general"])["descuento"])
    fila.addWidget(QLabel("Si la partida no lo dice (*), se descuentan los huecos de más de (m²):"))
    fila.addWidget(descuento)
    principal.addLayout(fila)
    asignadas = tabla(["Código", "Ud", "Resumen", "Descuenta huecos", "Veces", "Cantidad"], 2)
    principal.addWidget(asignadas, 1)
    fila = QHBoxLayout()
    busqueda, buscar, veces = QLineEdit(), QPushButton("Buscar"), QDoubleSpinBox()
    busqueda.setPlaceholderText("Código o palabras de la partida")
    veces.setRange(0.01, 1000.0)
    veces.setValue(1.0)
    veces.setToolTip("Por ejemplo, 2 para un enfoscado por las dos caras del muro")
    huecos = QComboBox()
    for titulo, valor in HUECOS:
        huecos.addItem(titulo, valor)
    asignar, quitar = QPushButton("Asignar"), QPushButton("Quitar")
    for control in (QLabel("Buscar en la base:"), busqueda, buscar, QLabel("Huecos:"), huecos, QLabel("Veces:"), veces, asignar, quitar):
        fila.addWidget(control, 1 if control is busqueda else 0)
    principal.addLayout(fila)
    resultados = tabla(["Código", "Ud", "Resumen"], 2)
    principal.addWidget(resultados, 2)
    nota = QLabel("Señale uno o varios elementos, busque su partida y pulse Asignar. Un elemento puede llevar varias partidas.")
    nota.setWordWrap(True)
    nota.setMinimumHeight(nota.sizeHint().height() * 3)
    nota.setAlignment(Qt.AlignTop)
    principal.addWidget(nota)
    fila = QHBoxLayout()
    fila.addStretch(1)
    exportar_, guardar_, cerrar = QPushButton("Exportar BC3…"), QPushButton("Guardar"), QPushButton("Cancelar")
    for boton in (exportar_, guardar_, cerrar):
        fila.addWidget(boton)
    principal.addLayout(fila)
    for boton in cuadro.findChildren(QPushButton):
        boton.setAutoDefault(False)

    def senalados():
        return [estado["grupos"][e.data(0, Qt.UserRole)] for e in elementos.selectedItems()]

    def ver_base():
        try:
            estado["base"] = M.abrir_base()
            rotulo_base.setText(f"Base: {Path(M.ruta_base()).name} · {len(estado['base'].partidas)} partidas")
        except (ValueError, OSError) as error:
            estado["base"] = None
            rotulo_base.setText(f"Base: {error}" if M.ruta_base() else "Base: sin elegir. Pulse «Elegir base…» y busque su .bc3 o .zip")

    def pintar(medir=False):
        datos, antes = M.config(estado["valores"]["general"]), [g.clave for g in senalados()]
        if medir:
            estado["grupos"], avisos = calculos_orden.medir(documento.doc)
            if avisos:
                nota.setText(" · ".join(avisos))
        elementos.blockSignals(True)
        elementos.clear()
        for i, g in enumerate(estado["grupos"]):
            codigos = ", ".join(p["codigo"] for p in datos["asignaciones"].get(g.clave, []))
            item = QTreeWidgetItem([M.CAPITULOS[g.capitulo], g.resumen, cifra(g.cantidad(descuento=datos["descuento"])), g.unidad, codigos])
            item.setTextAlignment(2, Qt.AlignRight | Qt.AlignVCenter)
            item.setData(0, Qt.UserRole, i)
            elementos.addTopLevelItem(item)
            item.setSelected(g.clave in antes)
        elementos.blockSignals(False)
        ver_partidas()

    def ver_partidas():
        asignadas.clear()
        grupos, datos = senalados(), M.config(estado["valores"]["general"])
        if len(grupos) != 1:
            return
        for p in datos["asignaciones"].get(grupos[0].clave, []):
            medida = bc3.unidad(p["unidad"])
            limite = M.descuento_de(p, datos["descuento"])
            cantidad = cifra(grupos[0].cantidad(medida, p["factor"], limite)) if medida in grupos[0].unidades else "ya no se mide así"
            item = QTreeWidgetItem([p["codigo"], p["unidad"], p["resumen"], texto_huecos(p["huecos"], datos["descuento"]), cifra(p["factor"]), cantidad])
            asignadas.addTopLevelItem(item)

    def al_senalar():
        ver_partidas()
        grupos = senalados()
        if grupos and estado["base"] is not None:
            busqueda.setText(grupos[0].busqueda)
            hacer_busqueda()

    def hacer_busqueda():
        resultados.clear()
        if estado["base"] is None:
            nota.setText("Elija primero su base de precios.")
            return
        grupos = senalados()
        unidades = [u for u in (grupos[0].unidades if grupos else ()) if all(u in g.unidades for g in grupos)]
        hallados = estado["base"].buscar(busqueda.text(), unidades, 300, bool(grupos) and grupos[0].capitulo == "DEM")
        for c in hallados:
            resultados.addTopLevelItem(QTreeWidgetItem([c.codigo, c.unidad, c.resumen]))
        nota.setText(f"{len(hallados)}{' o más' if len(hallados) == 300 else ''} partidas. Señale una para leer su texto.")

    def ver_texto():
        item = resultados.currentItem()
        if item is not None and estado["base"] is not None:
            texto = " ".join(estado["base"].textos.get(item.text(0), item.text(2)).split())
            nota.setText(texto[:420] + ("…" if len(texto) > 420 else ""))
            nota.setToolTip(texto)

    def hacer_asignar(*_):
        grupos, item = senalados(), resultados.currentItem()
        if not grupos or item is None:
            nota.setText("Señale un elemento del modelo y una partida de la base.")
            return
        try:
            nuevos = estado["valores"]
            for g in grupos:
                cuales = None if huecos.currentData() == "partida" else huecos.currentData()
                nuevos = M.asignar(nuevos, g, M.partida(estado["base"], item.text(0), veces.value(), cuales))
        except ValueError as error:
            nota.setText(str(error))
            return
        estado["valores"] = nuevos
        codigo = item.text(0)
        veces.setValue(1.0)
        huecos.setCurrentIndex(0)
        pintar()
        nota.setText(f"{codigo} asignada.")

    def traer(item, *_):
        """Lleva una partida ya asignada a los controles, para cambiar sus veces o sus huecos."""
        grupos = senalados()
        if not grupos:
            nota.setText("Señale primero un grupo de elementos.")
            return
        asignadas = M.config(estado["valores"]["general"])["asignaciones"].get(grupos[0].clave) or []
        p = next((p for p in asignadas if p["codigo"] == item.text(0)), None)
        if p is None:
            nota.setText(f"La partida {item.text(0)} ya no está asignada a este grupo.")
            return
        busqueda.setText(p["codigo"])
        hacer_busqueda()
        for i in range(resultados.topLevelItemCount()):
            if resultados.topLevelItem(i).text(0) == p["codigo"]:
                resultados.setCurrentItem(resultados.topLevelItem(i))
        veces.setValue(p["factor"])
        huecos.setCurrentIndex(max(0, huecos.findData(p["huecos"])))

    def hacer_quitar():
        grupos, item = senalados(), asignadas.currentItem()
        if len(grupos) != 1 or item is None:
            nota.setText("Señale un solo elemento y la partida que quiere quitar.")
            return
        estado["valores"] = M.quitar(estado["valores"], grupos[0].clave, item.text(0))
        pintar()

    def cambiar_descuento(valor):
        datos = M.config(estado["valores"]["general"])
        datos["descuento"] = float(valor)
        estado["valores"] = M.con(estado["valores"], datos)
        pintar()

    def elegir_base():
        ruta, _filtro = QFileDialog.getOpenFileName(cuadro, "Base de precios", M.ruta_base(), "Base de precios (*.bc3 *.BC3 *.zip)")
        if ruta:
            poner_base(ruta)

    def poner_base(ruta):
        try:
            M.elegir_base(ruta)
        except (ValueError, OSError) as error:
            nota.setText(str(error))
            return
        ver_base()
        al_senalar()

    def guardar():
        if document_of(ctx) is not documento:
            nota.setText("Ha cambiado el dibujo activo: vuelva a él para guardar.")
            return False
        if estado["valores"] != estado["guardados"]:
            try:
                guardar_parametros(ctx, estado["valores"])
            except ERRORES_ORDEN as error:
                nota.setText(str(error))
                return False
            estado["guardados"] = estado["valores"]
        return True

    def hacer_exportar():
        if not guardar():
            return
        ruta, _filtro = QFileDialog.getSaveFileName(cuadro, "Exportar mediciones", str(ruta_sugerida(documento)), "Mediciones BC3 (*.bc3)")
        if ruta:
            nota.setText(exportar(ctx, ruta))

    elegir.clicked.connect(elegir_base)
    elementos.itemSelectionChanged.connect(al_senalar)
    buscar.clicked.connect(hacer_busqueda)
    busqueda.returnPressed.connect(hacer_busqueda)
    resultados.currentItemChanged.connect(lambda *_: ver_texto())
    resultados.itemDoubleClicked.connect(hacer_asignar)
    asignar.clicked.connect(hacer_asignar)
    asignadas.itemClicked.connect(traer)
    quitar.clicked.connect(hacer_quitar)
    descuento.valueChanged.connect(cambiar_descuento)
    exportar_.clicked.connect(hacer_exportar)
    guardar_.clicked.connect(lambda: guardar() and cuadro.accept())
    cerrar.clicked.connect(cuadro.reject)
    ver_base()
    pintar(medir=True)
    cuadro.resize(980, 760)
    cuadro._arq = {"elementos": elementos, "asignadas": asignadas, "resultados": resultados, "busqueda": busqueda, "buscar": hacer_busqueda,
                   "asignar": hacer_asignar, "traer": traer, "quitar": hacer_quitar, "descuento": descuento, "veces": veces, "huecos": huecos, "base": poner_base,
                   "guardar": guardar, "nota": nota, "estado": estado}
    return cuadro
