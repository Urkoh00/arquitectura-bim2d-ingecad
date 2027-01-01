# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera la subestructura y su cuadro o CSV con ficha o preguntas compartidas.
from .controles import seleccionar_dato
from copy import deepcopy
from pathlib import Path

from tools.base import Tool

from . import cubiertas_cad as CAD
from . import cubiertas_estructura as E
from .architectural import metadata
from .compat import require_document
from .linea_campos import Campo, PreguntasTexto

ACCIONES = (
    ("Generar / actualizar", "generar"),
    ("Cuadro en planta", "cuadro"),
    ("CSV", "csv"),
    ("Retirar estructura", "retirar"),
)


def campos(modelo):
    from .perfiles import BIM, incluye, perfil_activo

    config = deepcopy(modelo.get("structure") or E.configuracion())
    valores = {
        "action": "generar",
        "path": "",
        **{
            k: config[k]
            for k in (
                "spacing_s",
                "spacing_d",
                "pares",
                "correas",
                "limas",
                "brochales",
                "offset",
            )
        },
    }
    valores["table_include_bim"] = config.get("table_include_bim", False)
    con_bim = incluye(perfil_activo(), BIM)
    acciones = tuple(opcion for opcion in ACCIONES if con_bim or opcion[1] != "csv")
    configurar = lambda v: v["action"] in ("generar", "cuadro")
    lista = [
        Campo("action", "Acción", "opcion", acciones),
        Campo("path", "Ruta escrita del CSV", cuando=lambda v: v["action"] == "csv"),
        Campo(
            "spacing_s",
            "Separación de pares en s (m)",
            "numero",
            minimo=1e-6,
            cuando=configurar,
            decimales=None,
        ),
        Campo(
            "spacing_d",
            "Separación de correas en d (m)",
            "numero",
            minimo=1e-6,
            cuando=configurar,
            decimales=None,
        ),
        Campo(
            "offset",
            "Descenso adicional bajo cubierta (m)",
            "numero",
            minimo=0.0,
            cuando=configurar,
            decimales=None,
        ),
    ]
    for clave, titulo in (
        ("pares", "Pares"),
        ("correas", "Correas"),
        ("limas", "Vigas de lima"),
        ("brochales", "Brochales de patios, ventanas y buhardillas"),
    ):
        lista.append(Campo(clave, titulo, "logico", cuando=configurar))
    for papel in E.PAPELES:
        perfil = config["profiles"][papel]
        valores.update({papel + "." + clave: valor for clave, valor in perfil.items()})
        if incluye(perfil_activo(), BIM):
            lista.extend(
                [
                    Campo(
                        papel + ".material",
                        papel + ": material",
                        "opcion",
                        (("Madera", "madera"), ("Acero", "acero")),
                        cuando=configurar,
                    ),
                    Campo(
                        papel + ".width",
                        papel + ": ancho (m)",
                        "numero",
                        minimo=1e-6,
                        cuando=configurar,
                        decimales=None,
                    ),
                    Campo(
                        papel + ".height",
                        papel + ": canto (m)",
                        "numero",
                        minimo=1e-6,
                        cuando=configurar,
                        decimales=None,
                    ),
                    Campo(
                        papel + ".density",
                        papel + ": densidad (kg/m³)",
                        "real",
                        minimo=1e-6,
                        cuando=configurar,
                        decimales=None,
                    ),
                ]
            )
    if con_bim:
        lista.append(
            Campo(
                "table_include_bim",
                "Cuadro con sección, material y cubicación",
                "logico",
                cuando=lambda v: v["action"] == "cuadro",
            )
        )
    return lista, valores


def cambiar(clave, valor, valores):
    if clave.endswith(".material") and valores.get(clave) != valor:
        valores[clave.rsplit(".", 1)[0] + ".density"] = {
            "madera": 500.0,
            "acero": 7850.0,
        }[valor]


def configurar(modelo, valores):
    config = deepcopy(modelo.get("structure") or E.configuracion())
    config["enabled"] = valores["action"] != "retirar"
    if valores["action"] in ("generar", "cuadro"):
        for clave in (
            "spacing_s",
            "spacing_d",
            "pares",
            "correas",
            "limas",
            "brochales",
            "offset",
        ):
            config[clave] = valores[clave]
        config["table_include_bim"] = valores["table_include_bim"]
        for papel in E.PAPELES:
            anterior = config["profiles"][papel]
            if any(
                valores[papel + "." + clave] != anterior[clave]
                for clave in ("width", "height", "material", "density")
            ):
                if anterior.get("catalogue_code") and anterior[
                    "catalogue_code"
                ].startswith(("IPE", "HEB", "UPN", "SHS", "RHS")):
                    raise ValueError(
                        "Cambie este perfil desde ESTRUCTURAVERIFICAR; no se convierte en macizo"
                    )
                anterior.pop("catalogue_code", None)
                anterior.pop("section_scale", None)
                if valores[papel + ".material"] != anterior["material"]:
                    anterior.pop("resistance_class", None)
            for clave in ("width", "height", "material", "density"):
                config["profiles"][papel][clave] = valores[papel + "." + clave]
    E.validar(config)
    return config


def formulario(ctx, modelo):
    from PySide6.QtWidgets import (
        QComboBox,
        QDialogButtonBox,
        QFormLayout,
        QLabel,
        QLineEdit,
        QScrollArea,
        QWidget,
    )

    from .bim_dialogs import crear_dialogo as _dialog

    lista, iniciales = campos(modelo)
    cuadro, disposicion, botones = _dialog(
        ctx,
        "ARQBIM-CTEX — Subestructura de cubierta",
        "Las barras derivan de los paños. La separación se mide en planta; "
        "secciones reales perpendiculares al eje. Cubicación bruta, sin descontar encuentros.",
    )
    area = QScrollArea()
    area.setWidgetResizable(True)
    cuerpo = QWidget()
    filas = QFormLayout(cuerpo)
    controles = {}
    for campo in lista:
        valor = iniciales[campo.clave]
        if campo.tipo in ("opcion", "logico"):
            control = QComboBox()
            opciones = (
                campo.opciones
                if campo.tipo == "opcion"
                else (("Sí", True), ("No", False))
            )
            for etiqueta, dato in opciones:
                control.addItem(etiqueta, dato)
            seleccionar_dato(control, valor)
        else:
            control = QLineEdit(campo.mostrar(valor))
        filas.addRow(campo.titulo, control)
        controles[campo.clave] = control
    area.setWidget(cuerpo)
    disposicion.addWidget(area)
    aviso = QLabel()
    aviso.setWordWrap(True)
    disposicion.addWidget(aviso)
    disposicion.addWidget(botones)

    def leer():
        valores = deepcopy(iniciales)
        for campo in lista:
            control = controles[campo.clave]
            if isinstance(control, QComboBox):
                valores[campo.clave] = control.currentData()
            elif campo.visible(valores):
                valores[campo.clave] = campo.leer(control.text(), valores)
        configurar(modelo, valores)
        return valores

    def actualizar_visibilidad(*_):
        accion = controles["action"].currentData()
        valores = {**iniciales, "action": accion}
        for campo in lista:
            visible = campo.visible(valores)
            controles[campo.clave].setVisible(visible)
            filas.labelForField(controles[campo.clave]).setVisible(visible)

    def material_cambiado(papel):
        valores = {}
        cambiar(
            papel + ".material", controles[papel + ".material"].currentData(), valores
        )
        controles[papel + ".density"].setText(str(valores[papel + ".density"]))

    def validar_entrada(*_):
        try:
            valores = leer()
            if valores["action"] == "csv" and not valores["path"].strip():
                raise ValueError("Indique la ruta escrita del CSV")
            aviso.setText("")
            valido = True
        except (ValueError, TypeError, KeyError) as error:
            aviso.setText(str(error))
            valido = False
        botones.button(QDialogButtonBox.Ok).setEnabled(valido)

    for papel in E.PAPELES:
        if papel + ".material" in controles:
            controles[papel + ".material"].currentIndexChanged.connect(
                lambda _indice, actual=papel: material_cambiado(actual)
            )
    controles["action"].currentIndexChanged.connect(actualizar_visibilidad)
    for control in controles.values():
        if isinstance(control, QComboBox):
            control.currentIndexChanged.connect(validar_entrada)
        else:
            control.textChanged.connect(validar_entrada)
    actualizar_visibilidad()
    validar_entrada()
    cuadro._arq = controles
    cuadro.resize(700, 720)
    return cuadro, leer


def seleccionar(ctx, entidades):
    from .unidades_exportacion import exigir_metros

    dibujo = require_document(ctx).doc
    exigir_metros(dibujo, "Estructura de cubierta")
    candidatas = {}
    for entidad in entidades:
        datos = metadata(entidad) or {}
        ident = datos.get("id") if datos.get("kind") == "roof" else datos.get("roof_id")
        fuente = next(
            (
                e
                for e in dibujo.modelspace()
                if (metadata(e) or {}).get("kind") == "roof"
                and metadata(e).get("id") == ident
            ),
            None,
        )
        if fuente is not None:
            candidatas[ident] = fuente
    if len(candidatas) != 1:
        raise ValueError("Designe una única cubierta resuelta.")
    entidad = next(iter(candidatas.values()))
    return entidad, CAD.leer(entidad)


class EstructuraCubiertaTool(Tool):
    name = "ESTRUCTURACUBIERTA"
    wants_selection = True
    sin_dialogos = False

    def start(self):
        self.name = type(self).name
        self.pendiente_cuadro = False

    def selection_prompt(self):
        return "Designe una cubierta resuelta o una barra de su subestructura:"

    def on_selection(self, entidades):
        try:
            self.entidad, self.modelo = seleccionar(self.ctx, entidades)
        except ValueError as error:
            self.ctx.echo(str(error))
            self.ctx.finish()
            return
        if self.sin_dialogos:
            lista, valores = campos(self.modelo)
            self.preguntar(lista, valores, self._aceptar, cambiar)
            return
        cuadro, leer = formulario(self.ctx, self.modelo)
        if cuadro.exec() == 1:
            try:
                self._aceptar(leer())
            except (ValueError, OSError) as error:
                self.ctx.echo(str(error))
                self.ctx.finish()
        else:
            self.ctx.finish()

    def _aceptar(self, valores):
        if valores["action"] == "csv":
            from .cubiertas_estructura_cad import escribir_csv

            if not valores["path"].strip():
                raise ValueError("Indique la ruta escrita del CSV")
            if Path(valores["path"]).suffix.lower() != ".csv":
                raise ValueError("La ruta del despiece debe terminar en .csv")
            if not self.modelo.get("structure"):
                raise ValueError("Genere la estructura antes de exportar su despiece")
            try:
                escribir_csv(self.modelo, Path(valores["path"]))
            except OSError as error:
                raise ValueError("No se pudo escribir el CSV: " + str(error)) from error
            self.ctx.echo("CSV de subestructura guardado en " + valores["path"])
            self.ctx.finish()
            return
        self.nuevo = deepcopy(self.modelo)
        self.nuevo["structure"] = configurar(self.modelo, valores)
        if valores["action"] == "cuadro":
            self.pendiente_cuadro = True
            self.prompt("ESTRUCTURACUBIERTA: punto de inserción del cuadro:")
            return
        self._aplicar()

    def on_point(self, punto):
        if not self.pendiente_cuadro:
            return
        self.nuevo["structure"]["table_insert"] = [
            float(punto[i]) - self.modelo["origin_xy"][i] for i in range(2)
        ]
        self.pendiente_cuadro = False
        try:
            self._aplicar()
        except ValueError as error:
            self.ctx.echo(str(error))
            self.pendiente_cuadro = True
            self.prompt("ESTRUCTURACUBIERTA: punto de inserción del cuadro:")

    def _aplicar(self):
        from .transactions import apply_architectural_change

        apply_architectural_change(
            self.ctx, CAD.editar(self.entidad, self.nuevo), kind="roof"
        )
        from .perfiles import BIM, incluye, perfil_activo

        cantidad = E.medir(CAD.leer(self.entidad))
        texto = f"Subestructura: {cantidad['piezas']} piezas."
        if incluye(perfil_activo(), BIM):
            texto += (
                f" Madera {cantidad['volumen_madera']:.4f} m³; "
                f"acero {cantidad['masa_acero']:.3f} kg."
            )
        self.ctx.echo(texto)
        self.ctx.finish()


class EstructuraCubiertaTexto(PreguntasTexto, EstructuraCubiertaTool):
    name = "-ESTRUCTURACUBIERTA"
    sin_dialogos = True
