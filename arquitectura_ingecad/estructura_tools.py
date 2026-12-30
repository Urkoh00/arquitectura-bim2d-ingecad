# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comparte configuración, diagnóstico y propuesta entre ficha y variante de texto.
from .controles import seleccionar_dato
from copy import deepcopy
from pathlib import Path

from tools.base import Tool

from . import cubiertas as C
from . import cubiertas_cad as CAD
from . import estructura_apoyos as apoyos
from . import estructura_catalogo as catalogo
from . import estructura_modelo as modelo_estructural
from . import estructura_secciones as secciones
from .estructura_modelo import COLUMNAS, TITULOS, lineas
from .compat import require_document
from .cubiertas_estructura import PAPELES
from .cubiertas_estructura_tools import seleccionar
from .linea_campos import Campo, PreguntasTexto

ACCIONES = (
    ("Verificar", "verificar"),
    ("Configurar", "configurar"),
    ("Proponer perfiles", "proponer"),
    ("Aplicar propuesta", "aplicar"),
    ("CSV", "csv"),
)


def campos(modelo):
    from .biblioteca_termica import cargar

    try:
        biblioteca = cargar()
    except (OSError, ValueError):
        biblioteca = None
    config = modelo_estructural.configuracion(modelo, biblioteca)
    valores = {
        "action": "verificar",
        "path": "",
        "snow": config["snow"],
        "wind": config["wind"],
        "ratio": config["deflection_ratio"],
    }

    def editar(valores):
        return valores["action"] == "configurar"

    lista = [
        Campo("action", "Acción", "opcion", ACCIONES),
        Campo("path", "Ruta escrita del CSV", cuando=lambda v: v["action"] == "csv"),
        Campo(
            "snow",
            "Nieve descendente por proyección horizontal (kN/m²)",
            "real",
            minimo=0,
            cuando=editar,
            decimales=None,
        ),
        Campo(
            "wind",
            "Viento vertical descendente equivalente por proyección (kN/m²)",
            "real",
            minimo=0,
            cuando=editar,
            decimales=None,
        ),
        Campo(
            "ratio",
            "Límite de flecha",
            "opcion",
            (("L/300", 300), ("L/400", 400)),
            cuando=editar,
        ),
    ]
    for indice, material in enumerate(
        dict.fromkeys(c["material"] for c in modelo["layers"])
    ):
        clave = "density." + str(indice)
        valores[clave] = config["densities"].get(material, 0)
        lista.append(
            Campo(
                clave,
                material + ": densidad de proyecto (kg/m³; 0=sin datos)",
                "real",
                minimo=0,
                cuando=editar,
                decimales=None,
            )
        )
    opciones = (
        ("Sin clase resistente", "sin"),
        ("Rectangular a medida C24", "medida:C24"),
        ("Rectangular a medida GL24h", "medida:GL24h"),
        ("Rectangular a medida S275", "medida:S275"),
    ) + tuple((p["code"], p["code"]) for p in catalogo.catalogo())
    for papel in PAPELES:
        perfil = modelo["structure"]["profiles"][papel]
        valores["family." + papel] = config["families"][papel]
        lista.append(
            Campo(
                "family." + papel,
                papel + ": familias admisibles para proponer",
                "opcion",
                modelo_estructural.FAMILIAS,
                cuando=editar,
            )
        )
        valores["section." + papel] = (
            "mantener"
            if perfil.get("section_scale", 1.0) != 1.0
            else perfil.get("catalogue_code")
        ) or (
            "medida:" + perfil["resistance_class"]
            if perfil.get("resistance_class")
            else "sin"
        )
        valores["rho." + papel] = perfil["density"]
        lista.append(
            Campo(
                "section." + papel,
                papel + ": sección y clase",
                "opcion",
                (("Conservar sección actual escalada", "mantener"),) + opciones,
                cuando=editar,
            )
        )
        lista.append(
            Campo(
                "rho." + papel,
                papel + ": densidad del rectángulo a medida (kg/m³)",
                "real",
                minimo=1e-6,
                decimales=None,
                cuando=lambda v, p=papel: (
                    editar(v) and v["section." + p].startswith("medida:")
                ),
            )
        )
    return lista, valores


def configurar(modelo, valores):
    nuevo = deepcopy(modelo)
    config = modelo_estructural.configuracion(modelo)
    config.update(
        snow=valores["snow"], wind=valores["wind"], deflection_ratio=valores["ratio"]
    )
    for indice, material in enumerate(
        dict.fromkeys(c["material"] for c in modelo["layers"])
    ):
        config["densities"][material] = valores["density." + str(indice)]
    for papel in PAPELES:
        config["families"][papel] = valores["family." + papel]
    modelo_estructural.validar_configuracion(config)
    nuevo["structure"]["verification"] = config
    for papel in PAPELES:
        eleccion = valores["section." + papel]
        perfil = nuevo["structure"]["profiles"][papel]
        if eleccion == "mantener":
            continue
        if eleccion == "sin":
            if perfil.get("catalogue_code", "").startswith(
                ("IPE", "HEB", "UPN", "SHS", "RHS")
            ):
                raise ValueError(
                    "Para cambiar este perfil elija otra sección; no se convierte en macizo"
                )
            perfil.pop("catalogue_code", None)
            perfil.pop("section_scale", None)
            perfil.pop("resistance_class", None)
        elif eleccion.startswith("medida:"):
            perfil.pop("catalogue_code", None)
            perfil.pop("section_scale", None)
            perfil["resistance_class"] = eleccion.split(":")[1]
            perfil["material"] = (
                "acero" if perfil["resistance_class"] == "S275" else "madera"
            )
            perfil["density"] = valores["rho." + papel]
        else:
            nuevo["structure"]["profiles"][papel] = secciones.asignar(eleccion)
    for papel in PAPELES:
        if not modelo_estructural.candidatos(nuevo, papel):
            raise ValueError(
                "La familia admisible de "
                + papel
                + " no tiene perfiles del material elegido"
            )
    return C.resolver(nuevo)


def formulario(ctx, modelo, resolver_apoyos):
    from PySide6.QtWidgets import (
        QComboBox,
        QDialogButtonBox,
        QFormLayout,
        QLabel,
        QLineEdit,
        QScrollArea,
        QTableWidget,
        QTableWidgetItem,
        QWidget,
    )
    from .bim_dialogs import crear_dialogo as _dialog

    lista, iniciales = campos(modelo)
    cuadro, disposicion, botones = _dialog(
        ctx,
        "ARQBIM-CTEX — Comprobación previa de subestructura",
        "Esquema par-hilera. Reacciones puntuales y carga triangular de limas. "
        + modelo_estructural.calculo.ALCANCE,
    )
    area = QScrollArea()
    area.setWidgetResizable(True)
    cuerpo = QWidget()
    filas = QFormLayout(cuerpo)
    controles = {}
    for campo in lista:
        if campo.tipo == "opcion":
            control = QComboBox()
            for etiqueta, dato in campo.opciones:
                control.addItem(etiqueta, dato)
            seleccionar_dato(control, iniciales[campo.clave])
        else:
            control = QLineEdit(campo.mostrar(iniciales[campo.clave]))
        controles[campo.clave] = control
        filas.addRow(campo.titulo, control)
    area.setWidget(cuerpo)
    disposicion.addWidget(area)
    tabla = QTableWidget()
    disposicion.addWidget(tabla)
    aviso = QLabel()
    aviso.setWordWrap(True)
    disposicion.addWidget(aviso)
    disposicion.addWidget(botones)
    propuestas = None
    ultima_accion = None

    def leer():
        valores = dict(iniciales)
        for campo in lista:
            control = controles[campo.clave]
            if isinstance(control, QComboBox):
                valores[campo.clave] = control.currentData()
            elif campo.visible(valores):
                valores[campo.clave] = campo.leer(control.text(), valores)
        if valores["action"] == "configurar":
            configurar(modelo, valores)
        if valores["action"] == "csv" and (
            not valores["path"].strip()
            or Path(valores["path"]).suffix.lower() != ".csv"
        ):
            raise ValueError("Indique una ruta escrita terminada en .csv")
        return valores

    def actualizar(*_):
        nonlocal propuestas, ultima_accion
        try:
            valores = leer()
            accion = valores["action"]
            area.setMaximumHeight(500 if accion == "configurar" else 90)
            if ultima_accion != accion:
                cuadro.resize(1300, 850 if accion == "configurar" else 550)
                ultima_accion = accion
            for campo in lista:
                controles[campo.clave].setVisible(campo.visible(valores))
                filas.labelForField(controles[campo.clave]).setVisible(
                    campo.visible(valores)
                )
            actual = configurar(modelo, valores) if accion == "configurar" else modelo
            resultado = modelo_estructural.verificar(actual, resolver_apoyos)
            tabla.setColumnCount(len(COLUMNAS))
            tabla.setHorizontalHeaderLabels(TITULOS)
            tabla.setRowCount(len(resultado["grupos"]))
            tabla.setEditTriggers(QTableWidget.NoEditTriggers)
            for indice, grupo in enumerate(resultado["grupos"]):
                for columna, clave in enumerate(COLUMNAS):
                    valor = grupo.get(clave, "")
                    tabla.setItem(
                        indice,
                        columna,
                        QTableWidgetItem(
                            f"{valor:.5g}" if isinstance(valor, float) else str(valor)
                        ),
                    )
            tabla.resizeColumnsToContents()
            if accion in ("proponer", "aplicar"):
                if propuestas is None:
                    propuestas = modelo_estructural.proponer(modelo, resolver_apoyos)
                aviso.setText(
                    "Propuesta por área creciente; sin asignar: "
                    + "; ".join(p["papel"] + " → " + p["codigo"] for p in propuestas)
                    + (
                        ". Aceptar aplica estos perfiles en un único Deshacer."
                        if accion == "aplicar"
                        else ""
                    )
                )
            else:
                aviso.setText(
                    "Densidades guardadas con la cubierta; 0 significa SIN DATOS."
                )
            botones.button(QDialogButtonBox.Ok).setEnabled(True)
        except (ValueError, OSError, TypeError) as error:
            aviso.setText(str(error))
            botones.button(QDialogButtonBox.Ok).setEnabled(False)

    for control in controles.values():
        if isinstance(control, QComboBox):
            control.currentIndexChanged.connect(actualizar)
        else:
            control.editingFinished.connect(actualizar)
    actualizar()
    cuadro._arq = controles
    cuadro._arq_tabla = tabla
    cuadro.resize(1300, 550)
    return cuadro, leer


class EstructuraVerificarTool(Tool):
    name = "ESTRUCTURAVERIFICAR"
    wants_selection = True
    sin_dialogos = False

    def start(self):
        from . import perfiles

        if not perfiles.incluye(perfiles.perfil_activo(), perfiles.BIM):
            self.ctx.echo(perfiles.mensaje_no_disponible(self.name))
            self.ctx.finish()

    def selection_prompt(self):
        return "Designe una cubierta resuelta o una barra de su subestructura:"

    def on_selection(self, entidades):
        try:
            self.entidad, self.modelo = seleccionar(self.ctx, entidades)
            if not self.modelo.get("structure", {}).get("enabled"):
                raise ValueError("Genere primero la subestructura de cubierta")
            self.apoyos = apoyos.resolver(require_document(self.ctx).doc, self.modelo)
            if self.sin_dialogos:
                self.preguntar(*campos(self.modelo), self._aceptar)
            else:
                cuadro, leer = formulario(self.ctx, self.modelo, self.apoyos)
                if cuadro.exec() == 1:
                    self._aceptar(leer())
                else:
                    self.ctx.finish()
        except (ValueError, OSError) as error:
            self.ctx.echo(str(error))
            self.ctx.finish()

    def _aceptar(self, valores):
        if CAD.leer(self.entidad) != self.modelo:
            raise ValueError(
                "La cubierta ha cambiado: repita la orden; la propuesta queda invalidada"
            )
        self.apoyos = apoyos.resolver(require_document(self.ctx).doc, self.modelo)
        accion = valores["action"]
        actual = self.modelo
        if accion == "configurar":
            actual = configurar(actual, valores)
        elif accion in ("proponer", "aplicar"):
            propuestas = modelo_estructural.proponer(actual, self.apoyos)
            for propuesta in propuestas:
                self.ctx.echo(propuesta["papel"] + " → " + propuesta["codigo"])
            if accion == "aplicar" and propuestas:
                actual = deepcopy(actual)
                for propuesta in propuestas:
                    actual["structure"]["profiles"][propuesta["papel"]] = propuesta[
                        "perfil"
                    ]
                actual = C.resolver(actual)
                grupos = modelo_estructural.verificar(actual, self.apoyos)["grupos"]
                if any(
                    g["estado"] != "OK"
                    for g in grupos
                    if g["papel"] in {p["papel"] for p in propuestas}
                ):
                    raise ValueError(
                        "La propuesta conjunta no pasa; no se ha asignado ningún perfil"
                    )
        if actual != self.modelo:
            from .transactions import apply_architectural_change

            apply_architectural_change(
                self.ctx, CAD.editar(self.entidad, actual), kind="roof"
            )
            self.modelo = CAD.leer(self.entidad)
        if accion == "csv":
            from .cubiertas_estructura_cad import escribir_csv

            ruta = Path(valores["path"])
            if not valores["path"].strip() or ruta.suffix.lower() != ".csv":
                from .linea_campos import ErrorValidacionCampo

                raise ErrorValidacionCampo(
                    "Indique una ruta escrita terminada en .csv", clave="path"
                )
            try:
                escribir_csv(self.modelo, ruta, self.apoyos)
            except OSError as error:
                raise ValueError(f"No se pudo escribir el CSV '{ruta}': {error}") from error
        for linea in lineas(modelo_estructural.verificar(self.modelo, self.apoyos)):
            self.ctx.echo(linea)
        self.ctx.finish()


class EstructuraVerificarTexto(PreguntasTexto, EstructuraVerificarTool):
    name = "-ESTRUCTURAVERIFICAR"
    sin_dialogos = True
