# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ofrece el trazado o el dimensionado de pluviales por ficha y por texto.
from .controles import seleccionar_dato
from copy import deepcopy
import math
from pathlib import Path

from tools.base import Tool

from . import cubiertas_cad as CAD
from . import cubiertas_pluviales as P
from . import pluviales_hs5 as HS
from .architectural import metadata
from .compat import require_document
from .incidencias_ejecucion import ERRORES_DATOS, registrar
from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto


def campos(modelo):
    from .perfiles import BIM, incluye, perfil_activo

    config = deepcopy(modelo.get("drainage") or P.configuracion())
    valores = {**config, "action": "generar", "path": "", "accept_distribution": False}
    bim = incluye(perfil_activo(), BIM)
    acciones = [
        ("Generar / actualizar", "generar"),
        ("Cuadro en planta", "cuadro"),
        ("Retirar red", "retirar"),
    ]
    if bim:
        acciones.insert(2, ("CSV", "csv"))
    configurar = lambda v: v["action"] in ("generar", "cuadro")
    lista = [
        Campo("action", "Acción", "opcion", tuple(acciones)),
        Campo("path", "Ruta escrita del CSV", cuando=lambda v: v["action"] == "csv"),
        Campo(
            "max_run",
            "Máximo tramo entre recogidas (m)",
            "numero",
            minimo=0.01,
            decimales=None,
            cuando=configurar,
        ),
        Campo(
            "ground_offset",
            "Cota de suelo respecto al nivel (m)",
            "numero",
            decimales=None,
            cuando=configurar,
        ),
    ]
    if bim:
        lista.extend(
            [
                Campo(
                    "preset",
                    "Preajuste de intensidad (no zona geográfica CTE)",
                    "opcion",
                    tuple((f"{k} ({v:g} mm/h)", k) for k, v in HS.PREAJUSTES.items()),
                    cuando=configurar,
                ),
                Campo(
                    "intensity",
                    "Intensidad de proyecto (mm/h)",
                    "real",
                    minimo=0.01,
                    decimales=None,
                    cuando=configurar,
                ),
                Campo(
                    "slope_pct",
                    "Pendiente del canalón (%)",
                    "real",
                    decimales=None,
                    cuando=configurar,
                ),
                Campo(
                    "section",
                    "Sección de canalón",
                    "opcion",
                    (("Semicircular", "semicircular"), ("Rectangular", "rectangular")),
                    cuando=configurar,
                ),
                Campo("material", "Material", cuando=configurar),
                Campo(
                    "wall",
                    "Espesor de pared (m)",
                    "numero",
                    minimo=0.0001,
                    decimales=None,
                    cuando=configurar,
                ),
                Campo(
                    "table_include_bim",
                    "Cuadro con dimensionado y tributarias",
                    "logico",
                    cuando=lambda v: v["action"] == "cuadro",
                ),
            ]
        )
    lista.append(Campo(
        'accept_distribution', 'Aceptar el reparto de bajantes propuesto', 'logico',
        cuando=configurar))
    return lista, valores


def cambiar(clave, valor, valores):
    if clave == "preset" and valores.get(clave) != valor:
        valores["intensity"] = HS.PREAJUSTES[valor]
    if clave == 'slope_pct':
        try:
            HS.columna_pendiente(valor)
        except ValueError as error:
            # Es un dato corregible: no cancela el resto del cuestionario.
            raise ErrorValidacionCampo(str(error), clave=clave) from error


def configurar(modelo, valores):
    config = deepcopy(modelo.get("drainage") or P.configuracion())
    config["enabled"] = valores["action"] != "retirar"
    if valores["action"] in ("generar", "cuadro"):
        for clave in (
            "max_run",
            "ground_offset",
            "preset",
            "intensity",
            "slope_pct",
            "section",
            "material",
            "wall",
            "table_include_bim",
        ):
            config[clave] = valores[clave]
    P.validar(config)
    if valores.get('accept_distribution') and valores['action'] in ('generar', 'cuadro'):
        from . import cubiertas_reparto as R
        from .cubiertas import resolver

        propuesta = deepcopy(modelo)
        propuesta['drainage'] = config
        propuesta = resolver(propuesta)
        R.aceptar(propuesta)
        config = propuesta['drainage']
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
        "ARQBIM-CTEX — Pluviales de cubierta",
        "Tributarias por máxima pendiente. A–E son preajustes editables; la intensidad "
        "de proyecto debe contrastarse con el apéndice B del DB-HS 5. "
        "El resultado no sustituye el proyecto completo de evacuación.",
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

    def actualizar(*_):
        accion = controles["action"].currentData()
        try:
            valores = leer()
            if accion == "csv" and not valores["path"].strip():
                raise ValueError("Indique la ruta escrita del CSV")
            propuesta = deepcopy(modelo)
            propuesta["drainage"] = configurar(modelo, valores)
            from .cubiertas import resolver
            resuelta = resolver(propuesta)
            resumen = P.medir(resuelta)
            from . import cubiertas_reparto as R

            reparto = R.proponer(resuelta)
            controles['accept_distribution'].setToolTip(R.texto(reparto))
            aviso.setText("Pendiente de resolver: " + " | ".join(resumen["avisos"])
                          if resumen["estado"] == "pendiente" else R.texto(reparto))
            valido = True
        except (ValueError, TypeError, KeyError) as error:
            aviso.setText(str(error))
            valido = False
        for campo in lista:
            visible = campo.visible({**iniciales, "action": accion})
            controles[campo.clave].setVisible(visible)
            filas.labelForField(controles[campo.clave]).setVisible(visible)
        botones.button(QDialogButtonBox.Ok).setEnabled(valido)

    if "preset" in controles:

        def preajuste_cambiado():
            controles["intensity"].setText(
                str(HS.PREAJUSTES[controles["preset"].currentData()])
            )

        controles["preset"].currentIndexChanged.connect(preajuste_cambiado)
    for control in controles.values():
        if isinstance(control, QComboBox):
            control.currentIndexChanged.connect(actualizar)
        else:
            control.textChanged.connect(actualizar)
    actualizar()
    cuadro._arq = controles
    cuadro.resize(720, 700)
    return cuadro, leer


class PluvialCubiertaTool(Tool):
    name = "PLUVIALCUBIERTA"
    wants_selection = True
    sin_dialogos = False

    def start(self):
        self.name = type(self).name
        self.pendiente_cuadro = False

    def selection_prompt(self):
        return "Designe una cubierta resuelta o un elemento de su red de pluviales:"

    def on_selection(self, entidades):
        from .unidades_exportacion import exigir_metros

        dibujo = require_document(self.ctx).doc
        exigir_metros(dibujo, "Pluviales DB-HS 5")
        ids = {
            (metadata(e) or {}).get("id")
            if (metadata(e) or {}).get("kind") == "roof"
            else (metadata(e) or {}).get("roof_id")
            for e in entidades
        }
        fuentes = [
            e
            for e in dibujo.modelspace()
            if (metadata(e) or {}).get("kind") == "roof"
            and metadata(e).get("id") in ids
        ]
        if len(fuentes) != 1:
            self.ctx.echo("Designe una única cubierta resuelta.")
            self.ctx.finish()
            return
        self.entidad = fuentes[0]
        try:
            self._preparar_opciones()
        except ERRORES_DATOS as error:
            registrar(self.name, error, entidad=self.entidad)
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()

    def _preparar_opciones(self):
        self.modelo = CAD.leer(self.entidad)
        if self.sin_dialogos:
            from . import cubiertas_reparto as R

            propuesta = R.proponer(self.modelo)
            if propuesta['repartos']:
                self.ctx.echo('Propuesta de reparto: ' + R.texto(propuesta))
            lista, valores = campos(self.modelo)
            self.preguntar(lista, valores, self._aceptar, cambiar)
            return
        cuadro, leer = formulario(self.ctx, self.modelo)
        if cuadro.exec() == 1:
            self._aceptar(leer())
        else:
            self.ctx.finish()

    def _aceptar(self, valores):
        if valores["action"] == "csv":
            from .cubiertas_pluviales_cad import escribir_csv

            ruta = Path(valores["path"])
            if ruta.suffix.lower() != ".csv":
                raise ValueError("La ruta debe terminar en .csv")
            if not self.modelo.get("drainage"):
                raise ValueError("Genere la red antes de exportar")
            try:
                escribir_csv(self.modelo, ruta)
            except OSError as error:
                raise ValueError("No se pudo escribir el CSV: " + str(error)) from error
            self.ctx.echo("Medición de pluviales guardada en " + str(ruta))
            self.ctx.finish()
            return
        self.nuevo = deepcopy(self.modelo)
        self.nuevo["drainage"] = configurar(self.modelo, valores)
        if "representation" in self.nuevo:
            self.nuevo["representation"]["pluviales"] = self.nuevo["drainage"]["enabled"]
        if valores["action"] == "cuadro":
            self.pendiente_cuadro = True
            self.prompt("PLUVIALCUBIERTA: punto de inserción del cuadro:")
            return
        self._aplicar()

    def on_point(self, punto):
        if not self.pendiente_cuadro:
            return
        try:
            coordenadas = [float(punto[indice]) for indice in range(2)]
            if not all(math.isfinite(valor) for valor in coordenadas):
                raise ValueError("El punto debe tener dos coordenadas finitas")
        except ERRORES_DATOS as error:
            self._rechazar_cuadro(error, reintentar=True)
            return
        anterior = self.nuevo
        try:
            propuesta = deepcopy(anterior)
            posicion = [valor - self.modelo["origin_xy"][indice]
                        for indice, valor in enumerate(coordenadas)]
            if not all(math.isfinite(valor) for valor in posicion):
                raise ValueError("El punto relativo a la cubierta no es finito")
            propuesta["drainage"]["table_insert"] = posicion
            self.nuevo = propuesta
            self._aplicar()
        except ERRORES_DATOS as error:
            self.nuevo = anterior
            self._rechazar_cuadro(error, reintentar=isinstance(error, ValueError))
        except (OSError, RuntimeError) as error:
            self.nuevo = anterior
            # Un fallo de restauración no se arregla pidiendo otra coordenada.
            if isinstance(error, RuntimeError):
                self.ctx.echo("Operación interrumpida: revise el estado del dibujo con ARQDIAG.")
            self._rechazar_cuadro(error, reintentar=False)
        else:
            self.pendiente_cuadro = False

    def _rechazar_cuadro(self, error, *, reintentar):
        registrar(self.name, error, entidad=self.entidad)
        self.ctx.echo(f"{self.name}: {error}")
        if reintentar:
            self.prompt("PLUVIALCUBIERTA: punto de inserción del cuadro:")
        else:
            self.pendiente_cuadro = False
            self.ctx.finish()

    def _aplicar(self):
        from .transactions import apply_architectural_change

        cambio = CAD.editar(self.entidad, self.nuevo)
        resumen = P.medir(cambio.new_record)
        apply_architectural_change(self.ctx, cambio, kind="roof")
        if resumen["estado"] == "pendiente":
            self.ctx.echo("Pluviales pendientes de resolver: " + " | ".join(resumen["avisos"]))
        self.ctx.echo(
            f"Pluviales: {resumen['bajantes']} bajantes; {resumen['cazoletas']} cazoletas."
        )
        self.ctx.finish()


class PluvialCubiertaTexto(PreguntasTexto, PluvialCubiertaTool):
    name = "-PLUVIALCUBIERTA"
    sin_dialogos = True

    def _avanzar_texto(self):
        campos_pendientes = getattr(self, '_campos_texto', None)
        if (campos_pendientes is not None and self._indice_texto < len(campos_pendientes)
                and campos_pendientes[self._indice_texto].clave == 'accept_distribution'):
            from . import cubiertas_reparto as R
            from .cubiertas import resolver

            try:
                valores = {**self._valores_texto, 'accept_distribution': False}
                propuesta = deepcopy(self.modelo)
                propuesta['drainage'] = configurar(self.modelo, valores)
                reparto = R.proponer(resolver(propuesta))
                if reparto['repartos']:
                    self.ctx.echo('Propuesta de reparto: ' + R.texto(reparto))
            except ValueError as error:
                # El aceptador común volverá a pedir los campos sin tocar el
                # dibujo; una vista previa inválida no rompe el bucle de entrada.
                self.ctx.echo(str(error))
        super()._avanzar_texto()
