# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: PUNTOESCALERA añade o quita puntos del recorrido de una escalera ya dibujada.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Orden PUNTOESCALERA.

Designe una escalera por su recorrido y señale sitios: cada punto se añade al lado
más cercano del recorrido (antes del arranque o más allá de la llegada, la
prolonga). Con ``Quitar``, cada punto señalado quita el vértice más próximo. Cada
cambio es un Deshacer; Intro termina. Lo mismo se hace con los agarres de punto
nuevo de la escalera.
"""
from __future__ import annotations

from tools.base import Tool

from . import escaleras
from . import escaleras_agarres as A
from .architectural import metadata
from .compat import require_document


class PuntoEscaleraTool(Tool):
    name = "PUNTOESCALERA"
    wants_selection = True

    def start(self):
        self.name = type(self).name
        self.entidad, self.quitando = None, False

    def on_selection(self, entidades):
        from .arq_properties import resolve_arch_entity

        documento = require_document(self.ctx)
        for entidad in entidades:
            fuente = entidad if (metadata(entidad) or {}).get("kind") == escaleras.KIND \
                else resolve_arch_entity(documento, entidad)[0]
            if fuente is not None and A.AgarresRecorrido().datos(fuente) is not None:
                self.entidad = fuente
                break
        if self.entidad is None:
            self.ctx.echo(f"{self.name}: designe una escalera «por su recorrido» que se pueda editar")
            self.ctx.finish()
            return
        self._pide()

    def _pide(self):
        if self.quitando:
            self.prompt(f"{self.name}: punto del recorrido que quitar o [Añadir]:")
        else:
            self.prompt(f"{self.name}: sitio del punto nuevo o [Quitar]:")

    def on_option(self, texto):
        if self.entidad is None:
            return False
        clave = texto.strip().lower()
        if clave in ("quitar", "q", "añadir", "anadir", "a"):
            self.quitando = clave in ("quitar", "q")
            self._pide()
            return True
        return False

    def on_point(self, punto):
        if self.entidad is None:
            return
        try:
            datos = escaleras.leer(self.entidad)
            puntos = (A.quitar if self.quitando else A.insertar)(datos, punto[:2])
            orden, nuevos = A.cambio(self.entidad, datos, puntos)
            self.ctx.execute(orden)
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            self._pide()
            return
        from .escalera_tools import resumen

        self.ctx.echo(f"{self.name}: {len(nuevos['path'])} puntos; " + resumen(nuevos))
        self._pide()

    def on_enter(self):
        self.ctx.finish()
