# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ETIQUETAARQ: designar un elemento y colocar su etiqueta, o rotular toda la planta.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""ETIQUETAARQ no abre ficha: dos clics por etiqueta, y las opciones por texto."""
from tools.base import Tool

from . import etiquetas as ET
from .architectural import metadata
from .compat import require_document

DETALLE = {False: "breve", True: "completa"}


class EtiquetaTool(Tool):
    name = "ETIQUETAARQ"

    def start(self):
        self.name = type(self).name
        self.documento = require_document(self.ctx)
        self.elegido = None
        self.detalle = True
        self.altura = ET.altura_texto(self.documento)
        self.pide_altura = False
        self.entity_picker = True
        self._pedir()

    def _pedir(self):
        if self.elegido is None:
            self.entity_picker = True
            self.prompt(f"ETIQUETAARQ ({DETALLE[self.detalle]}): designe una carpintería, un muro o un pilar, "
                        "o [Todas las carpinterías/Breve/Completa/Altura del texto/Fin]:")
        else:
            self.entity_picker = False
            self.prompt("ETIQUETAARQ: sitio del texto:")

    def on_point(self, punto):
        punto = (float(punto[0]), float(punto[1]))
        if self.elegido is None:
            self._designar(punto)
        else:
            entidad, fraccion = self.elegido
            self._etiquetar([(metadata(entidad)["id"], punto, 0.0, fraccion, self.detalle)])
            self.elegido = None
        self._pedir()

    def _designar(self, punto):
        from .arq_properties import resolve_arch_entity
        entidad, motivo = resolve_arch_entity(self.documento, self.ctx.services.pick_entity(punto))
        datos = metadata(entidad) if entidad is not None else None
        if not datos or datos.get("kind") not in ET.CLASES:
            self.ctx.echo("ETIQUETAARQ: " + (motivo or "se etiquetan carpinterías, muros y pilares."))
            return
        self.elegido = (entidad, ET.fraccion_en(datos, punto))

    def _etiquetar(self, filas):
        try:
            ET.etiquetar(self.ctx, filas, self.altura)
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f"ETIQUETAARQ: {error}.")
            return False
        return True

    def preview_segments(self, cursor):
        if self.elegido is None:
            return []
        entidad, fraccion = self.elegido
        return [(ET.ancla(entidad, metadata(entidad), fraccion), (float(cursor[0]), float(cursor[1])))]

    def on_option(self, texto):
        clave = str(texto).strip().casefold()
        if self.pide_altura:
            self.pide_altura = False
            try:
                valor = float(clave.replace(",", "."))
                if not 0.0 < valor < 100.0:
                    raise ValueError
                self.altura = valor
            except ValueError:
                self.ctx.echo("ETIQUETAARQ: escriba una altura positiva, en metros.")
            self._pedir()
            return True
        if clave in ("a", "altura"):
            self.pide_altura = True
            self.prompt(f"ETIQUETAARQ: altura del texto <{self.altura:g}> m (0,125 es 2,5 mm a 1:50):".replace(".", ","))
            return True
        if clave in ("b", "breve", "c", "completa"):
            self.detalle = clave[0] == "c"
            self._pedir()
            return True
        if clave in ("t", "todas", "todo"):
            self._todas()
            return True
        if clave in ("f", "fin"):
            self.ctx.finish()
            return True
        return False

    def _todas(self):
        from .cotas import nivel_de_trabajo
        filas = [(*fila, self.detalle) for fila in ET.pendientes(
            self.documento, nivel_de_trabajo(self.documento), self.altura, self.detalle)]
        if not filas:
            self.ctx.echo("ETIQUETAARQ: todas las carpinterías de la planta activa tienen ya su etiqueta.")
        elif self._etiquetar(filas):
            self.ctx.echo(f"ETIQUETAARQ: {len(filas)} etiquetas. Siguen a su carpintería; un solo Deshacer las retira.")
        self._pedir()

    def wants_raw_text(self):
        return self.pide_altura

    def on_enter(self):
        if self.pide_altura:
            self.pide_altura = False
            self._pedir()
            return
        if self.elegido is not None:
            self.elegido = None
            self._pedir()
            return
        self.ctx.finish()
