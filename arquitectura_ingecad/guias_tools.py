# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: órdenes GUIA (dibujar guías de construcción) y GUIAS (ver, ocultar y borrar por grupos).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""GUIA y GUIAS.

GUIA dibuja guías una tras otra hasta Intro; cada clic que completa guías es un
Deshacer. Por defecto, dos puntos. Opciones: Horizontal, Vertical, Ángulo,
PEndiente (en %), PAralelas (serie de distancias acumuladas desde una recta),
Normal (perpendicular a una recta por un punto), Dividir (entre dos puntos, en N
partes), Elemento (sobre la cara de un muro o una línea), Simétricas (dos guías a
± un ángulo o una pendiente de una recta, por un punto), Círculo (centro y radio,
por un punto o escrito) y Grupo.

GUIAS es la orden de texto que muestra, oculta o borra un grupo o todos.
"""
from __future__ import annotations

import math

from tools.base import Tool

from . import guias as G
from .compat import require_document

MODOS = {
    "dos": "primer punto",
    "hor": "punto de paso de la guía horizontal",
    "ver": "punto de paso de la guía vertical",
    "ang": "punto de paso",
    "pen": "punto de paso",
    "par_recta": "designe la recta de partida (guía, línea, muro o tramo de polilínea)",
    "par_lado": "lado hacia el que se colocan las paralelas",
    "nor_recta": "designe la recta a la que será perpendicular",
    "nor_paso": "punto de paso de la perpendicular",
    "div_a": "primer extremo del tramo que dividir",
    "div_b": "segundo extremo",
    "ele": "designe un muro recto, una línea o un tramo de polilínea",
    "sim_recta": "designe la recta de referencia (guía, línea, muro o tramo de polilínea)",
    "sim_paso": "punto de paso de las dos guías",
    "cir_centro": "centro del círculo",
    "cir_radio": "radio (escrito o por un punto)",
}
ESPERAS = {"ang": "ángulo en grados", "pen": "pendiente en % (8 = 8 %)",
           "dist": "distancias, acumuladas y separadas por espacios (3 4 2,5)",
           "div": "número de partes",
           "sim": "ángulo a cada lado, en grados (30) o en pendiente (8%)", "gru": "grupo [General/Estructura/Distribución/Fachadas/Replanteo]"}


class GuiaTool(Tool):
    name = "GUIA"
    #: El grupo y los valores elegidos se recuerdan entre usos, como en IngeCAD.
    _grupo = "General"
    _angulo = 0.0
    _pendiente = 8.0
    _distancias = (1.0,)
    _partes = 2
    _simetrico = "8%"
    _radio = 1.0

    def start(self):
        self.name = type(self).name
        self.documento = require_document(self.ctx)
        self.modo, self.espera = "dos", None
        self.primero = None
        self.recta = None
        self._pedir()

    # --- indicaciones -------------------------------------------------------------------
    def _pedir(self):
        grupo = type(self)._grupo
        self.entity_picker = self.modo in ("par_recta", "nor_recta", "ele", "sim_recta")
        if self.espera is not None:
            self.prompt(f"GUIA ({grupo}): {ESPERAS[self.espera]} <{self._por_defecto()}>:")
            return
        texto = MODOS[self.modo] if not (self.modo == "dos" and self.primero) else "segundo punto"
        if self.modo == "dos" and self.primero is None:
            self.prompt(f"GUIA ({grupo}): {texto} o [Horizontal/Vertical/Ángulo/PEndiente/PAralelas/"
                        "Normal/Dividir/Elemento/Simétricas/Círculo/Grupo]:")
        elif self.modo == "cir_radio":
            self.prompt(f"GUIA ({grupo}): {texto} <{type(self)._radio:g}>:".replace(".", ","))
        else:
            self.prompt(f"GUIA ({grupo}): {texto}:")

    def _por_defecto(self):
        cls = type(self)
        valor = {"ang": f"{cls._angulo:g}", "pen": f"{cls._pendiente:g}",
                 "dist": " ".join(f"{d:g}" for d in cls._distancias),
                 "div": str(cls._partes), "sim": cls._simetrico, "gru": cls._grupo}[self.espera]
        return valor.replace(".", ",")

    def wants_raw_text(self):
        # El radio se escribe como un número: no es una coordenada.
        return self.espera is not None or self.modo == "cir_radio"

    # --- puntos -------------------------------------------------------------------------
    def on_point(self, punto):
        p = (float(punto[0]), float(punto[1]))
        cls = type(self)
        try:
            if self.modo == "dos":
                if self.primero is None:
                    self.primero = p
                else:
                    self._dibujar([G.por_dos_puntos(self.primero, p)])
                    self.primero = None
            elif self.modo == "hor":
                self._dibujar([(p, 0.0)])
            elif self.modo == "ver":
                self._dibujar([(p, 90.0)])
            elif self.modo == "ang":
                self._dibujar([(p, cls._angulo)])
            elif self.modo == "pen":
                self._dibujar([(p, G.de_pendiente(cls._pendiente))])
            elif self.modo in ("par_recta", "nor_recta", "sim_recta"):
                self._designar_recta(p)
            elif self.modo == "par_lado":
                base, grados = self.recta
                self._dibujar(G.paralelas(base, grados, cls._distancias, p))
            elif self.modo == "nor_paso":
                self._dibujar([G.normal(self.recta[1], p)])
            elif self.modo == "sim_paso":
                self._dibujar(G.simetricas(self.recta[1], G.abertura_de_texto(cls._simetrico), p))
                self.modo, self.recta = "sim_recta", None
            elif self.modo == "cir_centro":
                self.primero, self.modo = p, "cir_radio"
            elif self.modo == "cir_radio":
                self._circulo(math.dist(self.primero, p))
            elif self.modo == "div_a":
                self.primero, self.modo = p, "div_b"
            elif self.modo == "div_b":
                guias = G.dividir(self.primero, p, cls._partes)
                self.primero, self.modo = None, "div_a"
                self._dibujar(guias)
            elif self.modo == "ele":
                self._dibujar([G.de_entidad(self._entidad_en(p), p)])
        except ValueError as error:
            self.ctx.echo(f"GUIA: {error}.")
            if self.modo == "dos":
                self.primero = None
        self._pedir()

    def _entidad_en(self, p):
        from .arq_properties import resolve_arch_entity

        servicios = getattr(self.ctx, "services", None)
        elegida = servicios.pick_entity(p) if servicios is not None else None
        if elegida is None:
            return None
        fuente, _motivo = resolve_arch_entity(self.documento, elegida)
        return fuente if fuente is not None else elegida

    def _designar_recta(self, p):
        base, grados = G.de_entidad(self._entidad_en(p), p)
        self.recta = (base, grados)
        self.modo = {"par_recta": "par_lado", "nor_recta": "nor_paso", "sim_recta": "sim_paso"}[self.modo]

    def _circulo(self, radio):
        centro = self.primero
        circulo = G.circulo(centro, radio)
        self.ctx.execute(G.crear_circulos(self.documento, [circulo], type(self)._grupo))
        type(self)._radio = circulo[1]
        self.primero, self.modo = None, "cir_centro"

    def _dibujar(self, guias):
        self.ctx.execute(G.crear(self.documento, guias, type(self)._grupo))
        if len(guias) > 1:
            self.ctx.echo(f"GUIA: {len(guias)} guías en el grupo {type(self)._grupo}; un Deshacer las quita.")

    # --- opciones -----------------------------------------------------------------------
    def on_option(self, texto):
        clave = G.normalizar_texto(texto)
        if self.espera is not None:
            return self._valor(clave)
        if self.modo == "cir_radio":
            try:
                self._circulo(float(clave.replace(",", ".")) if clave else type(self)._radio)
            except ValueError as error:
                self.ctx.echo(f"GUIA: {error}.")
            self._pedir()
            return True
        if self.primero is not None and self.modo == "dos":
            return False
        cambios = {"h": "hor", "horizontal": "hor", "v": "ver", "vertical": "ver",
                   "n": "nor_recta", "normal": "nor_recta",
                   "e": "ele", "elemento": "ele"}
        if clave in cambios:
            self.modo, self.primero, self.recta = cambios[clave], None, None
        elif clave in ("a", "angulo"):
            self.espera = "ang"
        elif clave in ("pe", "pendiente"):
            self.espera = "pen"
        elif clave in ("pa", "paralelas"):
            self.espera = "dist"
        elif clave in ("d", "dividir"):
            self.espera = "div"
        elif clave in ("g", "grupo"):
            self.espera = "gru"
        elif clave in ("s", "simetricas"):
            self.espera = "sim"
        elif clave in ("c", "circulo"):
            self.modo, self.primero, self.recta = "cir_centro", None, None
        else:
            return False
        self._pedir()
        return True

    def _valor(self, clave):
        cls = type(self)
        espera = self.espera
        try:
            if clave:
                if espera == "gru":
                    grupo = G.grupo_de_texto(clave)
                    if grupo is None:
                        raise ValueError("grupo desconocido")
                    cls._grupo = grupo
                elif espera == "dist":
                    cls._distancias = tuple(G.distancias_de_texto(clave))
                elif espera == "sim":
                    G.abertura_de_texto(clave)
                    cls._simetrico = clave.strip().replace(" ", "")
                elif espera == "div":
                    partes = int(clave)
                    if partes < 2:
                        raise ValueError("divida en dos partes o más")
                    cls._partes = partes
                else:
                    valor = float(clave.replace(",", "."))
                    if espera == "pen" and abs(valor) >= 1000.0:
                        raise ValueError("pendiente fuera de rango")
                    setattr(cls, "_angulo" if espera == "ang" else "_pendiente", valor)
        except ValueError as error:
            self.ctx.echo(f"GUIA: {error}.")
            self._pedir()
            return True
        self.espera = None
        siguiente = {"ang": "ang", "pen": "pen", "dist": "par_recta", "div": "div_a",
                     "sim": "sim_recta"}.get(espera)
        if siguiente:
            self.modo, self.primero, self.recta = siguiente, None, None
        self._pedir()
        return True

    def on_enter(self):
        if self.espera is not None:
            self._valor("")
            return
        if self.modo == "cir_radio":
            self.on_option("")
            return
        if self.modo != "dos" or self.primero is not None:
            self.modo, self.primero, self.recta = "dos", None, None
            self._pedir()
            return
        self.ctx.finish()

    def preview_segments(self, cursor):
        if self.primero is None:
            return []
        return [(self.primero, (float(cursor[0]), float(cursor[1])))]


class GuiasTool(Tool):
    """GUIAS: Mostrar, Ocultar o Borrar las guías de un grupo o de todos."""

    name = "GUIAS"

    def start(self):
        self.name = type(self).name
        self.documento = require_document(self.ctx)
        self.accion = None
        filas = G.resumen(self.documento)
        if filas:
            self.ctx.echo("GUIAS: " + "; ".join(
                f"{g} {n} ({'visibles' if v else 'ocultas'})" for g, n, v in filas) + ".")
        self.prompt("GUIAS: [Mostrar/Ocultar/Borrar]:")

    def wants_raw_text(self):
        return True

    def on_option(self, texto):
        clave = G.normalizar_texto(texto)
        if self.accion is None:
            acciones = {"m": "mostrar", "mostrar": "mostrar", "o": "ocultar", "ocultar": "ocultar",
                        "b": "borrar", "borrar": "borrar"}
            if clave not in acciones:
                return False
            self.accion = acciones[clave]
            self.prompt(f"GUIAS ({self.accion}): grupo [Todas/General/Estructura/Distribución/"
                        "Fachadas/Replanteo] <Todas>:")
            return True
        if clave in ("", "t", "todas"):
            grupo = None
        else:
            grupo = G.grupo_de_texto(clave)
            if grupo is None:
                self.ctx.echo("GUIAS: grupo desconocido.")
                return True
        self._aplicar(grupo)
        self.ctx.finish()
        return True

    def _aplicar(self, grupo):
        nombre = grupo or "todas"
        if self.accion == "borrar":
            orden = G.borrar(self.documento, grupo)
            cuantas = len(G.del_grupo(self.documento, grupo))
        else:
            orden = G.visibles(self.documento, self.accion == "mostrar", grupo)
            cuantas = None
        if orden is None:
            self.ctx.echo(f"GUIAS: nada que {self.accion} en {nombre}.")
            return
        self.ctx.execute(orden)
        if cuantas is not None:
            self.ctx.echo(f"GUIAS: {cuantas} guías borradas ({nombre}); un Deshacer las recupera.")
        else:
            self.ctx.echo(f"GUIAS: {nombre} {'visibles' if self.accion == 'mostrar' else 'ocultas'}.")

    def on_enter(self):
        if self.accion is not None:
            self.on_option("")
            return
        self.ctx.finish()
