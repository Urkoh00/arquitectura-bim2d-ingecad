# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: utilidades de dibujo: FORMATO (hoja DIN a escala en el espacio modelo)
#   y SOLAR (levantamiento por triangulación con cinta métrica).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Órdenes del submenú «Utilidades» que traducen y mejoran rutinas LISP del usuario.

* ``FORMATO`` (alias ``FP``): dibuja el contorno de una hoja DIN (o de medidas
  libres) a la escala pedida, con el recuadro de márgenes de la UNE-EN ISO 5457
  y un rótulo «A3 · E 1:500». Se sitúa por la esquina o por el centro y se
  gira con el ratón (vista previa); se pueden colocar varias hojas seguidas.
* ``SOLAR`` (alias ``SL``): triangulación con cinta. Sobre un lado conocido se
  miden las distancias del nuevo vértice a sus extremos; la orden dibuja el
  triángulo, rotula las medidas y su superficie, avisa de los triángulos mal
  condicionados, encadena el siguiente triángulo sobre un lado nuevo (1 / 2),
  admite medidas de control entre vértices y da la superficie total.

Cada hoja y cada triángulo es un paso de Deshacer; las capas se crean al usarlas.
"""
import math

from tools.base import Tool

from . import hojas as H
from . import triangulacion as TR
from .incidencias_ejecucion import ERRORES_ORDEN, registrar
from .parcelario_tools import AsegurarCapa, Entidades
from .transactions import SafeArchitecturalCommand
from .incidencias_ejecucion import primero

CAPA_FORMATO = "ARQ-FORMATO"
CAPA_SOLAR = "ARQ-SOLAR"
COLOR_FORMATO = 22  # el de la capa «Gmargen» de la rutina original
COLOR_SOLAR = 1     # el de la capa «Fsolar»


def _numero(texto):
    return float(str(texto).strip().replace(" ", "").replace(",", "."))


def _texto(espacio, texto, posicion, altura, giro, capa, alineacion):
    from ezdxf.enums import TextEntityAlignment

    entidad = espacio.add_text(texto, dxfattribs={"layer": capa, "height": altura, "rotation": giro})
    entidad.set_placement(posicion, align=getattr(TextEntityAlignment, alineacion))
    return entidad


def _opcion(texto, opciones):
    """Clave de ``opciones`` ({clave: (palabras)}) que corresponde a ``texto``."""
    elegido = str(texto).strip().casefold()
    return next((clave for clave, palabras in opciones.items() if elegido in palabras), None)


# --- FORMATO --------------------------------------------------------------------------------

def orden_hoja(datos, punto, giro=0.0):
    """Un paso de Deshacer: contorno, recuadro y rótulo de la hoja."""
    hoja = H.hoja(datos, punto, giro)
    fabricas = [lambda e: e.add_lwpolyline(hoja["contorno"], close=True,
                                           dxfattribs={"layer": CAPA_FORMATO})]
    if hoja["recuadro"]:
        fabricas.append(lambda e: e.add_lwpolyline(hoja["recuadro"], close=True,
                                                   dxfattribs={"layer": CAPA_FORMATO}))
    if hoja["rotulo"]:
        texto, posicion, altura, angulo = hoja["rotulo"]
        fabricas.append(lambda e: _texto(e, texto, posicion, altura, angulo, CAPA_FORMATO, "BOTTOM_RIGHT"))
    return SafeArchitecturalCommand("ARQ hoja a escala", [
        AsegurarCapa(CAPA_FORMATO, COLOR_FORMATO), Entidades(fabricas)])


def formulario_hoja(ctx, datos):
    """Ficha de FORMATO; devuelve (diálogo, leer) para las pruebas."""
    from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QLabel,
                                   QRadioButton, QHBoxLayout, QButtonGroup)

    from .bim_dialogs import crear_dialogo as _dialog

    dlg, layout, botones = _dialog(
        ctx, "ARQBIM-CTEX — Hoja a escala (formato DIN)",
        "Dibuja en el plano el contorno de una hoja de papel a la escala de impresión, para "
        "encuadrar o recortar planos topográficos, catastrales o urbanísticos. Después se indica "
        "el punto de inserción y el giro con el ratón; Intro termina.")
    datos = H.normalizar(datos)
    formulario = QFormLayout()
    escala = QComboBox()
    escala.setEditable(True)
    for valor in H.ESCALAS:
        escala.addItem(f"{valor:g}")
    escala.setCurrentText(f"{datos['escala']:g}")
    formato = QComboBox()
    for nombre, (ancho, alto) in H.FORMATOS.items():
        formato.addItem(f"{nombre}   ({ancho:g} × {alto:g} mm)", nombre)
    formato.addItem("Personalizado", H.PERSONALIZADO)
    formato.setCurrentIndex(max(0, formato.findData(datos["formato"])))
    orientacion = QHBoxLayout()
    grupo = QButtonGroup(dlg)
    radios = {}
    for nombre in H.ORIENTACIONES:
        radios[nombre] = QRadioButton(nombre)
        grupo.addButton(radios[nombre])
        orientacion.addWidget(radios[nombre])
    radios[datos["orientacion"]].setChecked(True)
    medidas = []
    for clave in ("ancho", "alto"):
        campo = QDoubleSpinBox()
        campo.setRange(1.0, 100000.0)
        campo.setDecimals(1)
        campo.setSuffix(" mm")
        campo.setValue(datos[clave])
        medidas.append(campo)
    referencia = QComboBox()
    referencia.addItems(["Esquina inferior izquierda", "Centro de la hoja"])
    referencia.setCurrentIndex(H.REFERENCIAS.index(datos["referencia"]))
    recuadro = QCheckBox("Recuadro de márgenes (20 mm a la izquierda, 10 mm el resto)")
    recuadro.setChecked(datos["recuadro"])
    rotulo = QCheckBox("Rótulo con el formato y la escala")
    rotulo.setChecked(datos["rotulo"])
    medida = QLabel()
    formulario.addRow("Escala 1:", escala)
    formulario.addRow("Formato", formato)
    formulario.addRow("Orientación", orientacion)
    formulario.addRow("Ancho (personalizado)", medidas[0])
    formulario.addRow("Alto (personalizado)", medidas[1])
    formulario.addRow("Punto de inserción", referencia)
    formulario.addRow(recuadro)
    formulario.addRow(rotulo)
    formulario.addRow("En el dibujo", medida)
    layout.addLayout(formulario)
    layout.addWidget(botones)

    def leer():
        try:
            valor = _numero(escala.currentText())
        except ValueError:
            valor = escala.currentText()   # normalizar() pide un número
        return {"escala": valor, "formato": formato.currentData(),
                "orientacion": primero((n for n, r in radios.items() if r.isChecked()), "el valor queda fuera de la tabla"),
                "ancho": medidas[0].value(), "alto": medidas[1].value(),
                "referencia": H.REFERENCIAS[referencia.currentIndex()],
                "recuadro": recuadro.isChecked(), "rotulo": rotulo.isChecked()}

    def actualizar(*_):
        libre = formato.currentData() == H.PERSONALIZADO
        for campo in medidas:
            campo.setEnabled(libre)
        try:
            medida.setText(H.resumen(leer()))
            botones.button(botones.StandardButton.Ok).setEnabled(True)
        except ValueError as error:
            medida.setText(str(error))
            botones.button(botones.StandardButton.Ok).setEnabled(False)

    def cambiar_formato(*_):
        if formato.currentData() in H.FORMATOS:
            radios[H.orientacion_habitual(formato.currentData())].setChecked(True)
        actualizar()

    escala.currentTextChanged.connect(actualizar)
    formato.currentIndexChanged.connect(cambiar_formato)
    grupo.buttonClicked.connect(actualizar)
    for campo in medidas:
        campo.valueChanged.connect(actualizar)
    referencia.currentIndexChanged.connect(actualizar)
    recuadro.toggled.connect(actualizar)
    rotulo.toggled.connect(actualizar)
    actualizar()
    dlg._arq = {"escala": escala, "formato": formato, "orientacion": radios, "ancho": medidas[0],
                "alto": medidas[1], "referencia": referencia, "recuadro": recuadro,
                "rotulo": rotulo, "medida": medida}
    return dlg, leer


OPCIONES_HOJA = {
    "escala": ("e", "escala"),
    "formato": ("f", "formato"),
    "orientacion": ("o", "orientación", "orientacion"),
    "referencia": ("r", "referencia"),
    "recuadro": ("m", "márgenes", "margenes"),
    "rotulo": ("t", "texto", "rótulo", "rotulo"),
    "ficha": ("d", "diálogo", "dialogo", "ficha"),
}


class FormatoTool(Tool):
    """FORMATO: hoja DIN a escala. Punto de inserción, giro y otra hoja."""

    name = "FORMATO"

    def start(self):
        from .compat import require_document

        self.name = type(self).name
        self.documento = require_document(self.ctx)
        from .impresion_arq import avisar
        avisar(self.ctx)
        self.datos = H.normalizar(getattr(self.documento, "_arq_opciones_hoja", {}))
        self.punto = None
        self.hojas = 0
        if not self._ficha():
            self.ctx.finish()
            return
        self._prompt()

    def _ficha(self):
        """Muestra la ficha si hay ventana. False si el usuario la cancela."""
        from .bim_dialogs import available

        if not available(self.ctx):
            return True
        from PySide6.QtWidgets import QDialog

        dlg, leer = formulario_hoja(self.ctx, self.datos)
        if dlg.exec() != QDialog.Accepted:
            return False
        self._guardar(leer())
        return True

    def _guardar(self, datos):
        self.datos = H.normalizar(datos)
        self.documento._arq_opciones_hoja = dict(self.datos)

    def _prompt(self):
        self.ctx.echo(f"{self.name}: {H.resumen(self.datos)}")
        if self.punto is None:
            donde = "centro" if self.datos["referencia"] == "Centro" else "esquina inferior izquierda"
            otra = "otra hoja: " if self.hojas else ""
            self.prompt(f"{self.name}: {otra}{donde} de la hoja o "
                        "[Escala/Formato/Orientación/Referencia/Márgenes/Texto/Diálogo]:")
        else:
            self.prompt(f"{self.name}: giro de la hoja (punto o ángulo en grados) <0>:")

    def _colocar(self, giro):
        try:
            self.ctx.execute(orden_hoja(self.datos, self.punto, giro))
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: no se dibuja ({error})")
        else:
            self.hojas += 1
        self.punto = None
        self._prompt()

    def on_point(self, p):
        if self.punto is None:
            self.punto = (float(p[0]), float(p[1]))
            self._prompt()
        else:
            self._colocar(H.giro_hacia(self.punto, p))

    def on_option(self, text):
        if self.punto is not None:
            try:
                giro = _numero(text)
            except ValueError:
                return False
            if not math.isfinite(giro):
                return False
            self._colocar(giro)
            return True
        clave = _opcion(text, OPCIONES_HOJA)
        if clave is None:
            return False
        datos = dict(self.datos)
        if clave == "ficha":
            if not self._ficha():
                self.ctx.echo(f"{self.name}: ficha cancelada; se conservan las opciones.")
            self._prompt()
            return True
        if clave == "escala":
            texto = self.ctx.ask_text("Escala 1:", f"{datos['escala']:g}")
            if texto is None:
                self._prompt()
                return True
            try:
                datos["escala"] = _numero(texto)
            except ValueError:
                datos["escala"] = texto
        elif clave == "formato":
            elegido = self.ctx.ask_choice("Formato", [*H.FORMATOS, H.PERSONALIZADO], datos["formato"])
            if elegido is None:
                self._prompt()
                return True
            datos["formato"] = elegido
            if elegido in H.FORMATOS:
                datos["orientacion"] = H.orientacion_habitual(elegido)
            else:
                for medida in ("ancho", "alto"):
                    texto = self.ctx.ask_text(f"{medida.capitalize()} de la hoja (mm)", f"{datos[medida]:g}")
                    if texto is None:
                        self._prompt()
                        return True
                    try:
                        datos[medida] = _numero(texto)
                    except ValueError:
                        datos[medida] = texto
        elif clave == "orientacion":
            datos["orientacion"] = "Horizontal" if datos["orientacion"] == "Vertical" else "Vertical"
        elif clave == "referencia":
            datos["referencia"] = "Centro" if datos["referencia"] == "Esquina" else "Esquina"
        else:
            datos[clave] = not datos[clave]
        try:
            self._guardar(datos)
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
        self._prompt()
        return True

    def preview_segments(self, cursor):
        try:
            if self.punto is None:
                hoja = H.hoja(self.datos, cursor)
            else:
                hoja = H.hoja(self.datos, self.punto, H.giro_hacia(self.punto, cursor))
        except ValueError:
            return []
        segmentos = []
        for anillo in (hoja["contorno"], hoja["recuadro"]):
            if anillo:
                segmentos.extend(zip(anillo, anillo[1:] + anillo[:1]))
        return segmentos

    def on_enter(self):
        if self.punto is not None:
            self._colocar(0.0)
            return
        self.ctx.finish()

    def on_cancel(self):
        self.ctx.finish()


# --- SOLAR ----------------------------------------------------------------------------------

def orden_triangulo(datos, altura, rotular_superficie=True, base_nueva=False):
    """Un paso de Deshacer: lados nuevos del triángulo y sus rótulos."""
    a, b, c = datos["a"], datos["b"], datos["c"]
    lados = [(a, c, datos["l1"]), (c, b, datos["l2"])]
    if base_nueva:
        lados.insert(0, (a, b, datos["base"]))
    fabricas = []
    for p, q, medida in lados:
        fabricas.append(lambda e, p=p, q=q: e.add_line(p, q, dxfattribs={"layer": CAPA_SOLAR}))
        posicion, giro = TR.rotulo_lado(p, q, TR.baricentro(a, b, c), altura)
        fabricas.append(lambda e, t=f"{medida:.2f}", s=posicion, g=giro: _texto(
            e, t, s, altura, g, CAPA_SOLAR, "BOTTOM_CENTER"))
    if rotular_superficie:
        texto = f"{datos['superficie']:.2f} m²"
        centro = TR.baricentro(a, b, c)
        fabricas.append(lambda e: _texto(e, texto, centro, altura, 0.0, CAPA_SOLAR, "MIDDLE_CENTER"))
    return SafeArchitecturalCommand("ARQ triángulo del solar", [
        AsegurarCapa(CAPA_SOLAR, COLOR_SOLAR), Entidades(fabricas)])


def orden_total(texto, punto, altura):
    return SafeArchitecturalCommand("ARQ superficie del solar", [
        AsegurarCapa(CAPA_SOLAR, COLOR_SOLAR),
        Entidades([lambda e: _texto(e, texto, punto, altura, 0.0, CAPA_SOLAR, "MIDDLE_CENTER")])])


OPCIONES_SOLAR = {
    "nueva": ("n", "nueva"),
    "control": ("c", "control", "comprobar"),
    "deshacer": ("h", "deshacer"),
    "altura": ("a", "altura"),
    "superficie": ("s", "superficie"),
    "izquierda": ("i", "izquierda"),
    "derecha": ("d", "derecha"),
    "lado1": ("1",),
    "lado2": ("2",),
}


def _numero_solar(texto):
    """La coma pertenece a la medida; las operaciones las evalúa la API de IngeCAD."""
    from core.calc import evaluate

    expresion = str(texto).strip().replace(',', '.').replace('^', '**')
    try:
        return evaluate(expresion)
    except ZeroDivisionError as error:
        # core.calc lanza CalcError (un ValueError) para 1/0; esto cubre a otro evaluador.
        raise ValueError('División por cero') from error
    except (OverflowError, RecursionError) as error:
        raise ValueError('La operación excede el rango de una medida') from error
    except (ValueError, TypeError) as error:
        raise ValueError('Escriba una medida o una operación aritmética válida') from error


class SolarTool(Tool):
    """SOLAR: triangulación con cinta métrica sobre una línea base."""

    name = "SOLAR"

    @property
    def entity_picker(self):
        # Solo al designar la línea base: el clic elige un objeto, sin referencias.
        return getattr(self, "fase", None) == "base"

    def start(self):
        self.name = type(self).name
        self.fase = "base"
        self.a = self.b = None
        self.base_nueva = False
        self.l1 = self.l2 = self.largo = None
        self.triangulos = []
        self.altura = None
        self.rotular_superficie = True
        self.control = []
        self._prompt()

    # --- mensajes ---
    def _prompt(self):
        f = self.fase
        n = self.name
        if f == "base":
            cadena = "1 (A–C)/2 (C–B)/" if self.triangulos else ""
            self.prompt(f"{n}: designe la línea base (A = extremo más próximo) o "
                        f"[{cadena}Nueva/Control/Deshacer/Altura/Superficie]:")
        elif f == "origen":
            self.prompt(f"{n}: punto A de la nueva línea base:")
        elif f == "largo":
            self.prompt(f"{n}: longitud A–B de la línea base (m):")
        elif f == "direccion":
            self.prompt(f"{n}: dirección de A–B (punto o ángulo en grados) <0>:")
        elif f == "l1":
            self.prompt(f"{n}: distancia medida de A al nuevo vértice (m):")
        elif f == "l2":
            self.prompt(f"{n}: distancia medida de B al nuevo vértice (m):")
        elif f == "lado":
            self.prompt(f"{n}: lado del triángulo (punto o [Izquierda/Derecha]):")
        elif f == "total":
            self.prompt(f"{n}: punto para rotular la superficie total (Intro: no rotular):")
        elif f == "control":
            orden = "primer" if not self.control else "segundo"
            self.prompt(f"{n}: control: {orden} vértice:")
        elif f == "medida":
            self.prompt(f"{n}: control: distancia medida entre los dos vértices (m):")

    def _altura(self):
        # Sin altura pedida, la deduce la primera base y se mantiene en toda la
        # orden, para que todas las medidas se rotulen igual.
        if self.altura is None:
            self.altura = max(0.05, min(0.5, math.dist(self.a, self.b) / 25.0))
        return self.altura

    def _total(self):
        return sum(t["superficie"] for t in self.triangulos)

    def _empezar(self, a, b, nueva=False):
        if math.dist(a, b) <= TR.TOLERANCIA:
            self.ctx.echo(f"{self.name}: la línea base no tiene longitud.")
            return
        self.a, self.b, self.base_nueva = tuple(a), tuple(b), nueva
        self._altura()
        self.ctx.echo(f"{self.name}: base A–B = {math.dist(a, b):.3f} m.")
        self.fase = "l1"

    # --- eventos ---
    def on_point(self, p):
        try:
            self._punto(p)
        except ERRORES_ORDEN as error:
            registrar(self.name, error)
            self.ctx.echo(f'{self.name}: {error}')
            self._prompt()

    def _punto(self, p):
        p = (float(p[0]), float(p[1]))
        f = self.fase
        if f == "base":
            from .wall_operaciones import line_of

            servicios = getattr(self.ctx, "services", None)
            linea = line_of(servicios.pick_entity(p) if servicios else None, p)
            if linea is None:
                self.ctx.echo(f"{self.name}: designe una línea (o use Nueva).")
            else:
                a, b = linea
                if math.dist(p, b) < math.dist(p, a):
                    a, b = b, a
                self._empezar(a, b)
        elif f == "origen":
            self.a = p
            self.fase = "largo"
        elif f == "direccion":
            self._direccion(H.giro_hacia(self.a, p))
        elif f == "lado":
            self._triangulo(TR.a_la_izquierda(self.a, self.b, p))
        elif f == "total":
            self.ctx.execute(orden_total(f"Superficie {self._total():.2f} m²", p, self._altura() * 1.5))
            self.ctx.finish()
            return
        elif f == "control":
            self.control.append(p)
            if len(self.control) == 2:
                self.fase = "medida"
        self._prompt()

    def _direccion(self, giro):
        largo = self.largo
        b = (self.a[0] + largo * math.cos(math.radians(giro)),
             self.a[1] + largo * math.sin(math.radians(giro)))
        self._empezar(self.a, b, nueva=True)

    def _triangulo(self, izquierda):
        try:
            datos = TR.triangulo(self.a, self.b, self.l1, self.l2, izquierda)
            self.ctx.execute(orden_triangulo(datos, self._altura(), self.rotular_superficie,
                                             self.base_nueva))
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.fase = "l1"
            return
        self.triangulos.append(datos)
        en_a, en_b, en_c = datos["angulos"]
        self.ctx.echo(f"{self.name}: triángulo {len(self.triangulos)}: {datos['superficie']:.2f} m² "
                      f"(ángulos {en_a:.1f}°, {en_b:.1f}°, {en_c:.1f}°). "
                      f"Total {self._total():.2f} m².")
        for aviso in datos["avisos"]:
            self.ctx.echo(f"{self.name}: aviso: {aviso}.")
        self.fase = "base"

    def _cadena(self, lado):
        if not self.triangulos:
            return False
        ultimo = self.triangulos[-1]
        a, b, c = ultimo["a"], ultimo["b"], ultimo["c"]
        # El nuevo triángulo se mide sobre el lado elegido: lado 1 = A–C (A sigue
        # siendo A y el vértice nuevo pasa a ser B); lado 2 = C–B (el vértice nuevo
        # pasa a ser A). La vista previa marca A con una cruz.
        if lado == 1:
            self.ctx.echo(f"{self.name}: nueva base A–C: A es el mismo, B es el último vértice.")
            self._empezar(a, c)
        else:
            self.ctx.echo(f"{self.name}: nueva base C–B: A es el último vértice, B es el mismo.")
            self._empezar(c, b)
        return True

    def on_option(self, text):
        f = self.fase
        if f in ("largo", "l1", "l2", "medida", "direccion"):
            try:
                valor = _numero_solar(text)
            except ValueError:
                return False
            if not math.isfinite(valor):
                return False
            if f == "direccion":
                self._direccion(valor)
            elif f == "largo":
                if valor <= TR.TOLERANCIA:
                    self.ctx.echo(f"{self.name}: la longitud debe ser mayor que cero.")
                else:
                    self.largo = valor
                    self.fase = "direccion"
            elif f == "l1":
                self.l1 = valor
                self.fase = "l2"
            elif f == "l2":
                self.l2 = valor
                try:
                    TR.validar(math.dist(self.a, self.b), self.l1, self.l2)
                except ValueError as error:
                    self.ctx.echo(f"{self.name}: {error}")
                    self.fase = "l1"
                else:
                    self.fase = "lado"
            else:
                try:
                    resultado = TR.control(*self.control, valor)
                except ValueError as error:
                    self.ctx.echo(f"{self.name}: {error}")
                else:
                    estado = "correcta" if resultado["correcta"] else "FUERA DE TOLERANCIA"
                    self.ctx.echo(
                        f"{self.name}: control {estado}: calculada {resultado['calculada']:.3f} m, "
                        f"medida {resultado['medida']:.3f} m, diferencia "
                        f"{resultado['diferencia'] * 100:+.1f} cm ({resultado['relativa'] * 100:+.2f} %; "
                        f"admisible ±{resultado['admisible'] * 100:.1f} cm).")
                self.control = []
                self.fase = "base"
            self._prompt()
            return True
        clave = _opcion(text, OPCIONES_SOLAR)
        if clave is None:
            return False
        if f == "lado" and clave in ("izquierda", "derecha"):
            self._triangulo(clave == "izquierda")
        elif f != "base":
            return False
        elif clave in ("lado1", "lado2"):
            if not self._cadena(1 if clave == "lado1" else 2):
                return False
        elif clave == "nueva":
            self.fase = "origen"
        elif clave == "control":
            self.control = []
            self.fase = "control"
        elif clave == "deshacer":
            if self.triangulos:
                self.ctx.undo_last()
                self.triangulos.pop()
                self.ctx.echo(f"{self.name}: triángulo deshecho. Total {self._total():.2f} m².")
            else:
                self.ctx.echo(f"{self.name}: no hay triángulos que deshacer.")
        elif clave == "altura":
            texto = self.ctx.ask_text("Altura de los textos (m)", f"{self.altura or 0.2:g}")
            try:
                valor = _numero(texto) if texto is not None else None
            except ValueError:
                valor = None
            if valor is not None and math.isfinite(valor) and valor > TR.TOLERANCIA:
                self.altura = valor
            elif texto is not None:
                self.ctx.echo(f"{self.name}: altura no válida.")
        elif clave == "superficie":
            self.rotular_superficie = not self.rotular_superficie
            estado = "se rotula" if self.rotular_superficie else "no se rotula"
            self.ctx.echo(f"{self.name}: la superficie de cada triángulo {estado}.")
        else:
            return False
        self._prompt()
        return True

    def _cruz_en_a(self):
        r = self._altura() / 2.0
        x, y = self.a
        return [((x - r, y - r), (x + r, y + r)), ((x - r, y + r), (x + r, y - r))]

    def preview_segments(self, cursor):
        if self.fase == "lado":
            try:
                c = TR.tercer_vertice(self.a, self.b, self.l1, self.l2,
                                      TR.a_la_izquierda(self.a, self.b, cursor))
            except ValueError:
                return []
            return [(self.a, c), (c, self.b), (self.a, self.b)] + self._cruz_en_a()
        if self.fase in ("l1", "l2") and self.a is not None:
            return [(self.a, self.b)] + self._cruz_en_a()
        if self.fase == "direccion":
            return [(self.a, cursor)]
        if self.fase == "control" and self.control:
            return [(self.control[0], cursor)]
        return []

    def on_enter(self):
        if self.fase == "direccion":
            self._direccion(0.0)
            self._prompt()
            return
        if self.fase == "base" and self.triangulos:
            self.ctx.echo(f"{self.name}: {len(self.triangulos)} triángulos, superficie total "
                          f"{self._total():.2f} m².")
            self.fase = "total"
            self._prompt()
            return
        if self.fase not in ("base", "total"):
            self.fase = "base"
            self.control = []
            self._prompt()
            return
        self.ctx.finish()

    def on_cancel(self):
        self.ctx.finish()


def entrada_solar(contexto, texto, estado):
    """Resuelve la medida antes de que IngeCAD separe las comas de coordenadas."""
    from core.plugins import CONSUMED, ESCAPE

    if estado.tool != 'SOLAR' or estado.selecting or estado.grip_hot:
        return None
    if not texto.strip() or texto == ESCAPE or texto.lstrip().startswith("'"):
        return None
    herramienta = getattr(getattr(contexto.host, 'tools', None), 'tool', None)
    if not isinstance(herramienta, SolarTool) or herramienta.fase not in ('largo', 'l1', 'l2', 'medida'):
        return None
    try:
        valor = _numero_solar(texto)
        if not math.isfinite(valor):
            raise ValueError('la medida debe ser finita')
    except ValueError as error:
        contexto.echo('SOLAR: medida no válida: ' + str(error))
        herramienta._prompt()
        return CONSUMED
    # Solo se formatea entrada de usuario; esta precisión no define identidad geométrica.
    return format(valor, '.17g')
