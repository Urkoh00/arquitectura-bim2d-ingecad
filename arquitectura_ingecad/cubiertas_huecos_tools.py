# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: VENTANATEJADO y BUHARDILLA: ficha con vista previa, colocación sobre el faldón y edición.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Órdenes VENTANATEJADO y BUHARDILLA, y sus variantes por texto.

Se eligen las medidas en la ficha y se señala el sitio: el centro de la ventana
o el centro del frente de la buhardilla. Mientras se mueve el cursor se dibuja
la pieza ya girada con su faldón, o nada si ahí no cabe. Se pueden colocar
varias seguidas; cada una es un Deshacer.
"""
from __future__ import annotations

import uuid

from core.commands import Command
from tools.base import Tool

from . import cubiertas_cad as CAD
from . import cubiertas_huecos as H
from . import cubiertas_huecos_cad as HC
from .architectural import metadata
from .compat import require_document
from .incidencias_ejecucion import ERRORES_ORDEN, registrar
from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto
from .incidencias_ejecucion import primero


def _opciones(tabla):
    return tuple((texto, valor) for valor, texto in tabla.items())


AIRE = (("Sin declarar", 0), ("Clase 1", 1), ("Clase 2", 2), ("Clase 3", 3), ("Clase 4", 4))


def campos(tipo):
    """Los mismos campos para la ficha y para la línea de órdenes."""
    if tipo == "ventana":
        return [Campo("width", "Ancho (m)", "numero"), Campo("length", "Largo, medido por el faldón (m)", "numero"),
                Campo("operation", "Apertura", "opcion", _opciones(H.APERTURAS)),
                Campo("frame_width", "Ancho visto del marco (m)", "numero"), Campo("material", "Material del marco"),
                Campo("u_value", "U de la ventana (W/m²K)", "opcional"), Campo("air_class", "Permeabilidad al aire", "opcion", AIRE),
                Campo("name", "Nombre (vacío: tipo y medidas)")]
    inclinada = lambda v: v["roof_shape"] != "plana"
    return [Campo("width", "Ancho exterior (m)", "numero"),
            Campo("front_height", "Altura del frente, del faldón al alero (m)", "numero"),
            Campo("roof_shape", "Cubierta", "opcion", _opciones(H.REMATES)),
            Campo("pitch", "Pendiente de su cubierta", "pendiente", cuando=inclinada),
            Campo("overhang", "Vuelo (m)", "numero"), Campo("roof_thickness", "Espesor de su cubierta (m)", "numero"),
            Campo("wall_thickness", "Espesor de las paredes (m)", "numero"),
            Campo("win_width", "Ancho de la ventana (m)", "numero"), Campo("win_height", "Alto de la ventana (m)", "numero"),
            Campo("win_sill", "Antepecho, desde el faldón en el frente (m)", "numero"),
            Campo("win_leaves", "Hojas de la ventana", "opcion", (("Una", 1), ("Dos", 2))),
            Campo("material", "Material de las paredes"), Campo("u_value", "U de su ventana (W/m²K)", "opcional"),
            Campo("air_class", "Permeabilidad al aire de su ventana", "opcion", AIRE),
            Campo("u_opaque", "U de sus paredes y su cubierta (W/m²K)", "opcional"), Campo("name", "Nombre (vacío: tipo y medidas)")]


def cubiertas(documento):
    """[(entidad, modelo, cota)] de las cubiertas que se pueden editar."""
    from .level_layers import require_unlocked
    from .levels import load

    catalogo = load(documento)
    salida = []
    for entidad in documento.doc.modelspace():
        if (metadata(entidad) or {}).get("kind") == "roof":
            require_unlocked(documento, entidad)
            modelo = CAD.leer(entidad, catalogo)
            salida.append((entidad, modelo, CAD.nivel(modelo, catalogo)["elevation"] + modelo["base_offset"]))
    return salida


def _local(modelo, punto):
    return [float(punto[i]) - modelo["origin_xy"][i] for i in (0, 1)]


def debajo(lista, punto):
    """La cubierta que está en ese punto; si hay varias, la más alta."""
    halladas = []
    for entidad, modelo, cota in lista:
        try:
            halladas.append((cota + H.situar(modelo, _local(modelo, punto)).z, entidad, modelo))
        except ValueError:
            continue
    if not halladas:
        raise ValueError("señale un punto dentro de una cubierta de CUBIERTAARQ")
    _z, entidad, modelo = max(halladas, key=lambda h: h[0])
    return entidad, modelo


def muestra(pieza, modelo=None, punto=None):
    """Segmentos de la planta de una pieza: en su sitio o, para la ficha, sobre un faldón supuesto."""
    if modelo is None:
        faceta = {"id": "muestra", "outer": [(-50.0, -50.0), (50.0, -50.0), (50.0, 50.0), (-50.0, 50.0)], "holes": [],
                  "plane": {"point": [0.0, 0.0, 0.0], "gradient": [0.0, 0.7]}}
        modelo, punto = {"origin_xy": [0.0, 0.0], "solution": {"facets": [faceta]}}, (0.0, 0.0)
    _sitio, trazado = H.trazar(modelo, {**pieza, "xy": _local(modelo, punto)})
    ox, oy = modelo["origin_xy"]
    segmentos = []
    for anillo, cerrado in trazado["planta"]:
        puntos = [(x + ox, y + oy) for x, y in anillo]
        segmentos += list(zip(puntos, puntos[1:] + (puntos[:1] if cerrado else [])))
    return segmentos


def formulario(ctx, valores):
    """Ficha de una ventana de tejado o de una buhardilla. Devuelve (diálogo, leer)."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QMessageBox,
                                   QVBoxLayout, QWidget)

    from .bim_dialogs import selector as _choice, padre_dialogo as _parent, campo_longitud as _spin

    inicial = H.normalizar(valores)
    tipo = inicial["tipo"]
    ficha = QDialog(_parent(ctx))
    ficha.setWindowTitle(H.TIPOS[tipo])
    ficha.resize(470, 560 if tipo == "ventana" else 800)
    principal = QVBoxLayout(ficha)
    filas = QFormLayout()
    lista, controles = campos(tipo), {}
    for campo in lista:
        actual = inicial[campo.clave]
        if campo.tipo == "opcion":
            control = _choice(campo.opciones, actual)
        elif campo.tipo == "numero":
            control = _spin(actual)
            control.setRange(0.0, 100.0)
        else:
            control = QLineEdit(campo.mostrar(actual))
            if campo.tipo == "opcional":
                control.setPlaceholderText("Sin declarar")
        controles[campo.clave] = control
        filas.addRow(campo.titulo, control)
    principal.addLayout(filas)

    def leer():
        datos = dict(inicial)
        for campo in lista:
            control = controles[campo.clave]
            if campo.tipo == "opcion":
                datos[campo.clave] = control.currentData()
            elif campo.tipo == "numero":
                datos[campo.clave] = control.value()
            elif campo.tipo == "opcional" and not control.text().strip():
                datos[campo.clave] = None
            else:
                datos[campo.clave] = campo.leer(control.text())
        return H.normalizar(datos)

    class Vista(QWidget):
        """El frente de la buhardilla, o la ventana vista de cara al faldón."""

        def paintEvent(self, _evento):
            pintor = QPainter(self)
            pintor.fillRect(self.rect(), QColor("white"))
            try:
                trazos = _frente(leer())
            except ValueError:
                return
            puntos = [p for trazo in trazos for p in trazo]
            x0, x1 = min(p[0] for p in puntos), max(p[0] for p in puntos)
            y0, y1 = min(p[1] for p in puntos), max(p[1] for p in puntos)
            from .escala_dibujo import escala as _escala
            escala = _escala(self.width() - 24, self.height() - 24, x1 - x0, y1 - y0)
            if escala is None:
                return
            pintor.setRenderHint(QPainter.Antialiasing)
            pintor.translate(self.width() / 2 - (x0 + x1) / 2 * escala, self.height() / 2 + (y0 + y1) / 2 * escala)
            pintor.scale(escala, -escala)
            pintor.setPen(QPen(QColor("#34495e"), 1.4 / escala))
            for trazo in trazos:
                for a, b in zip(trazo, trazo[1:]):
                    pintor.drawLine(QPointF(*a), QPointF(*b))

    vista = Vista()
    vista.setMinimumHeight(190)
    principal.addWidget(vista, 1)
    aviso = QLabel()
    aviso.setWordWrap(True)
    principal.addWidget(aviso)

    def actualizar(*_):
        if tipo == "buhardilla":
            visible = controles["roof_shape"].currentData() != "plana"
            controles["pitch"].setVisible(visible)
            filas.labelForField(controles["pitch"]).setVisible(visible)
        try:
            datos = leer()
            aviso.setText("" if tipo == "ventana" else
                          "Altura interior máxima: " + H._cm(datos["front_height"] + (
                              datos["pitch"] * datos["width"] / 2 if datos["roof_shape"] == "dos_aguas" else 0.0))
                          + " m sobre el faldón, en el frente.")
        except ValueError as error:
            aviso.setText(str(error))
        vista.update()

    for control in controles.values():
        senal = primero((getattr(control, n) for n in ("valueChanged", "currentIndexChanged", "textChanged") if hasattr(control, n)), "no se encuentra el dato buscado")
        senal.connect(actualizar)
    botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)

    def aceptar():
        try:
            leer()
        except ValueError as error:
            QMessageBox.warning(ficha, H.TIPOS[tipo], str(error))
            return
        ficha.accept()

    botones.accepted.connect(aceptar)
    botones.rejected.connect(ficha.reject)
    principal.addWidget(botones)
    ficha._arq = controles
    ficha.setAttribute(Qt.WA_DeleteOnClose, False)
    actualizar()
    return ficha, leer


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def _frente(p):
    """Trazos de la vista previa de la ficha, en metros."""
    if p["tipo"] == "ventana":
        a, b, m = p["width"] / 2, p["length"] / 2, p["frame_width"]
        trazos = [_rect(-a, -b, a, b), _rect(-a + m, -b + m, a - m, b - m)]
        if p["operation"] == "fija":
            return trazos
        m += H.HOJA
        trazos.append(_rect(-a + m, -b + m, a - m, b - m))
        trazos.append([(-a + m, -b + m), (0, b - m), (a - m, -b + m)] if p["operation"] == "proyectante"
                      else [(-a + m, 0), (a - m, 0)])
        return trazos
    a, h, v, e = p["width"] / 2, p["front_height"], p["overhang"], p["roof_thickness"]
    k = p["pitch"] if p["roof_shape"] == "dos_aguas" else 0.0
    alero = lambda x: h + k * (a - abs(x))
    trazos = [[(-a - .4, 0), (a + .4, 0)], [(-a, 0), (-a, h)], [(a, 0), (a, h)],
              [(-a - v, alero(a + v)), (0, alero(0)), (a + v, alero(a + v)), (a + v, alero(a + v) + e), (0, alero(0) + e),
               (-a - v, alero(a + v) + e), (-a - v, alero(a + v))]]
    b, z0, z1 = p["win_width"] / 2, p["win_sill"], p["win_sill"] + p["win_height"]
    trazos += [_rect(-b, z0, b, z1), _rect(-b + .05, z0 + .05, b - .05, z1 - .05)]
    if p["win_leaves"] == 2:
        trazos.append([(0, z0), (0, z1)])
    return trazos


def aplicar(ctx, entidad, modelo, pieza):
    """Añade o cambia una pieza; si no cabe, no hace nada y dice por qué."""
    from .transactions import apply_architectural_change

    nuevo = H.poner(modelo, pieza)
    motivo = H.comprobar(nuevo, pieza["id"])
    if motivo:
        raise ValueError(f"{H.nombre(H.normalizar(pieza))}: {motivo}")
    apply_architectural_change(ctx, CAD.editar(entidad, nuevo), kind="roof")


class PiezaTejadoTool(Tool):
    name = "VENTANATEJADO"
    tipo = "ventana"
    sin_dialogos = False

    def start(self):
        from .bim_dialogs import available
        from .unidades_exportacion import exigir_metros

        self.name = type(self).name
        self.documento = require_document(self.ctx)
        recordados = getattr(self.documento, "_arq_piezas_tejado", {}).get(self.tipo, {})
        self.valores = {**H.INICIALES[self.tipo], **recordados}
        self.puestas = 0
        self.lista = []
        try:
            exigir_metros(self.documento.doc, self.name)
            self.lista = cubiertas(self.documento)
            if not self.lista:
                raise ValueError("dibuje antes la cubierta con CUBIERTAARQ")
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return
        if self.sin_dialogos:
            self.preguntar(campos(self.tipo), self.valores, self._aceptar)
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
            self.valores = H.normalizar(valores)
        except ValueError as error:
            raise ErrorValidacionCampo(str(error)) from error
        self._pedir()

    def _pedir(self):
        que = "centro de la ventana" if self.tipo == "ventana" else "centro del frente"
        self.prompt(f"{self.name}: {que}, sobre el faldón [Ficha/Fin]:")

    def on_option(self, texto):
        opcion = str(texto).strip().casefold()
        if opcion in ("fin", "f"):
            self.ctx.finish()
            return True
        if opcion in ("ficha", "i"):
            if self.sin_dialogos:
                self.preguntar(campos(self.tipo), self.valores, self._aceptar)
            else:
                self._ficha()
                self._pedir()
            return True
        return False

    def on_point(self, punto):
        try:
            entidad, modelo = debajo(self.lista, punto)
            pieza = {**self.valores, "id": uuid.uuid4().hex, "xy": _local(modelo, punto)}
            aplicar(self.ctx, entidad, modelo, pieza)
        except ERRORES_ORDEN as error:
            registrar(self.name, error)
            self.ctx.echo(f"{self.name}: {error}")
            self._pedir()
            return
        self.puestas += 1
        recordados = dict(getattr(self.documento, "_arq_piezas_tejado", {}))
        recordados[self.tipo] = {k: v for k, v in self.valores.items() if k != "name"}
        self.documento._arq_piezas_tejado = recordados
        self.lista = cubiertas(self.documento)
        self.ctx.echo(f"{self.name}: {H.nombre(H.normalizar(pieza))} en «{modelo['name']}». "
                      "Para moverla, copiarla o borrarla use las órdenes del dibujo.")
        self._pedir()

    def preview_segments(self, cursor):
        if not self.lista or getattr(self, "_campos_texto", None) is not None:
            return []
        try:
            _entidad, modelo = debajo(self.lista, cursor)
        except ValueError:
            return []
        try:
            return muestra(self.valores, modelo, cursor)
        except ValueError:
            # Hay cubierta, pero la pieza no cabe: un aspa. Al pulsar se dice el motivo.
            (x, y), k = cursor[:2], self.valores["width"] / 4
            return [((x - k, y - k), (x + k, y + k)), ((x - k, y + k), (x + k, y - k))]

    def on_enter(self):
        self.ctx.finish()


class VentanaTejadoTool(PiezaTejadoTool):
    name = "VENTANATEJADO"
    tipo = "ventana"


class BuhardillaTool(PiezaTejadoTool):
    name = "BUHARDILLA"
    tipo = "buhardilla"


class VentanaTejadoTexto(PreguntasTexto, VentanaTejadoTool):
    name = "-VENTANATEJADO"
    sin_dialogos = True


class BuhardillaTexto(PreguntasTexto, BuhardillaTool):
    name = "-BUHARDILLA"
    sin_dialogos = True


def editar_pieza(ctx, dibujo):
    """Ficha de la pieza designada. Devuelve False si lo designado no es una ventana ni una buhardilla."""
    from .bim_dialogs import available

    documento = require_document(ctx)
    entidad, identificador = HC.pieza_de(documento, dibujo)
    if entidad is None:
        return False
    if not available(ctx):
        ctx.echo("Edite la ventana o la buhardilla con -PROPIEDADESARQ.")
        return True
    modelo = CAD.leer(entidad)
    actual = next((p for p in H.lista(modelo) if p["id"] == identificador), None)
    if actual is None:
        return False
    ficha, leer = formulario(ctx, actual)
    if ficha.exec() == 1:
        try:
            aplicar(ctx, entidad, modelo, leer())
        except ERRORES_ORDEN as error:
            ctx.echo(f"Pieza sin cambiar: {error}")
    return True


def editar_por_texto(herramienta, dibujo):
    """-PROPIEDADESARQ sobre una pieza: las mismas preguntas que al crearla."""
    entidad, identificador = HC.pieza_de(require_document(herramienta.ctx), dibujo)
    if entidad is None:
        return False
    modelo = CAD.leer(entidad)
    actual = next((p for p in H.lista(modelo) if p["id"] == identificador), None)
    if actual is None:
        return False

    def aceptar(valores):
        try:
            aplicar(herramienta.ctx, entidad, modelo, valores)
        except ValueError as error:
            raise ErrorValidacionCampo(str(error)) from error
        herramienta.ctx.finish()

    herramienta.preguntar(campos(actual["tipo"]), actual, aceptar)
    return True


class AgarrePieza:
    """Un solo agarre, en el punto de la pieza, para llevarla a otro sitio de la cubierta."""

    PAPEL = "arq_pieza_tejado"

    def grips(self, entidad):
        datos = metadata(entidad) or {}
        if datos.get("kind") == HC.DETALLE:
            return []
        return [(*datos["anchor"], self.PAPEL)] if datos.get("kind") == HC.PIEZA else None

    def move(self, entidad, destino):
        x, y = metadata(entidad)["anchor"]
        puntos = [(p[0], p[1]) for p in entidad.get_points("xy")]
        # ``entidad`` es la que el anfitrión restaura al soltar: cada gesto parte del original.
        centro = self._centro(entidad, puntos)
        dx, dy = destino[0] - x - centro[0], destino[1] - y - centro[1]
        entidad.set_points([(p[0] + dx, p[1] + dy) for p in puntos], format="xy")
        return True

    @staticmethod
    def _centro(entidad, puntos):
        """Lo que ya se ha desplazado el contorno en este gesto, según el testigo de su marco."""
        from .frame import FRAME_APPID

        testigo = [float(t.value) for t in entidad.get_xdata(FRAME_APPID) if t.code == 1040]
        return (puntos[0][0] - testigo[0], puntos[0][1] - testigo[1]) if testigo else (0.0, 0.0)

    def drop(self, contexto, entidad, destino):
        return MoverPieza(contexto, entidad, destino)


class MoverPieza(Command):
    """Orden de IngeCAD que lleva una pieza a otro punto; no hace nada si ahí no cabe."""

    name = "ARQ mover ventana de tejado"
    needs_regen = True

    def __init__(self, contexto, portador, destino):
        self.contexto, self.portador, self.destino = contexto, portador, tuple(map(float, destino[:2]))
        self.cambio = None

    def do(self, documento):
        from .transactions import ArchitecturalRegeneration, SafeArchitecturalCommand

        if self.cambio is None:
            try:
                entidad, identificador = HC.pieza_de(documento, self.portador)
                if entidad is None:
                    raise ValueError("no se encuentra su cubierta")
                modelo = CAD.leer(entidad)
                pieza = primero((p for p in H.lista(modelo) if p["id"] == identificador), "no se encuentra el dato buscado")
                nuevo = H.poner(modelo, {**pieza, "xy": _local(modelo, self.destino)})
                motivo = H.comprobar(nuevo, identificador)
                if motivo:
                    raise ValueError(motivo)
                self.cambio = SafeArchitecturalCommand(self.name, [CAD.editar(entidad, nuevo), ArchitecturalRegeneration()])
            except ValueError as error:
                self.contexto.echo(f"Pieza sin mover: {error}")
                return
        self.cambio.do(documento)

    def undo(self, documento):
        if self.cambio is not None:
            self.cambio.undo(documento)
