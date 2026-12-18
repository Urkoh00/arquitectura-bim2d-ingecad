# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: órdenes FICHAARQ y -FICHAARQ: la ficha única de la selección.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
from __future__ import annotations

from tools.base import Tool

from . import ficha_unica as FU
from .architectural import metadata
from .linea_edicion import PropiedadesTexto


class FichaTool(Tool):
    """FICHAARQ: ficha del elemento, de varios iguales o de cada grupo de una mezcla."""
    name = "FICHAARQ"
    wants_selection = True

    def start(self):
        self.name = type(self).name

    def on_selection(self, entidades):
        if not FU.ficha(self.ctx, list(entidades)):
            self.ctx.echo(f"{self.name}: la selección no tiene elementos del plugin Arquitectura")
        self.ctx.finish()

    def on_enter(self):
        self.ctx.finish()


class FichaTexto(PropiedadesTexto):
    """-FICHAARQ: elige el grupo por su número y pregunta como -PROPIEDADESARQ; lo cambiado va a todo el grupo."""
    name = "-FICHAARQ"
    orden_original = "FICHAARQ"
    entity_picker = False
    wants_selection = True

    def start(self):
        super().start()
        self._grupo = []
        self._antes = None
        self.prompt(self.name + ": designe los elementos BIM:")

    def on_selection(self, entidades):
        from .linea_campos import Campo

        lista = FU.grupos(self.ctx, list(entidades))
        if not lista:
            self.ctx.echo(self.name + ": la selección no tiene elementos del plugin Arquitectura")
            self.ctx.finish()
            return
        if len(lista) == 1:
            self._elegir(lista[0][1])
            return
        for numero, (grupo, miembros) in enumerate(lista, 1):
            self.ctx.echo(f"{numero}: {FU.etiqueta(grupo, len(miembros))}")
        opciones = (("Cancelar", ""), *((str(n), str(n)) for n in range(1, len(lista) + 1)))

        def aceptar(respuestas):
            if not respuestas["grupo"]:
                self.ctx.finish()
                return
            self._elegir(lista[int(respuestas["grupo"]) - 1][1])

        self.preguntar([Campo("grupo", "Grupo que editar", "opcion", opciones)], {"grupo": ""}, aceptar)

    def _elegir(self, miembros):
        primera = miembros[0]
        if len(miembros) > 1 and metadata(primera)["kind"] not in FU.VARIOS:
            self.ctx.echo(self.name + ": esos elementos se editan de uno en uno")
            self.ctx.finish()
            return
        self._grupo = list(miembros)
        self._antes = dict(metadata(primera))
        self._editar_entidad(primera)

    def _aplicar_a_varios(self, valores):
        if len(self._grupo) < 2:
            return False
        try:
            hechos = FU.aplicar_grupo(self.ctx, self._grupo, self._antes, valores)
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return True
        self.ctx.echo(f"{self.name}: {hechos} de {len(self._grupo)} elementos cambiados" if hechos
                      else f"{self.name}: sin cambios")
        self.ctx.finish()
        return True
