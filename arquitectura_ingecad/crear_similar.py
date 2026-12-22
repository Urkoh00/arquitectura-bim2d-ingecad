# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: acción de creación explícita desde una fuente designada, usando el contexto público.
from core.plugins import PluginContext
from tools.base import Tool

from .arq_properties import resolve_arch_entity
from .architectural import metadata
from .compat import require_document
from .double_click import crear_similar
from .incidencias_ejecucion import primero


class CrearSimilarTool(Tool):
    name = 'CREARSIMILARARQ'
    wants_selection = True

    def start(self):
        self.name = type(self).name
        self.prompt('Crear similar: seleccione un solo elemento de Arquitectura:')

    def on_selection(self, entidades):
        documento = require_document(self.ctx)
        from .paleta_arq import fuentes as fuentes_de_paleta
        resueltas = fuentes_de_paleta(self.ctx, entidades)
        if resueltas:
            if len(resueltas) != 1:
                self.ctx.echo('Crear similar: seleccione un solo elemento')
                return
            contexto = PluginContext(host=self.ctx.services.window, echo=self.ctx.echo)
            try:
                crear_similar(contexto, resueltas[0])
            except ValueError as error:
                self.ctx.echo('Crear similar: ' + str(error))
            return
        fuentes = {}
        for entidad in entidades:
            fuente, motivo = resolve_arch_entity(documento, entidad)
            if fuente is None:
                self.ctx.echo('Crear similar: ' + motivo)
                return
            fuentes[metadata(fuente)['id']] = fuente
        if len(fuentes) != 1:
            self.ctx.echo('Crear similar: designe un solo propietario BIM, sin contornos ambiguos')
            return
        contexto = PluginContext(host=self.ctx.services.window, echo=self.ctx.echo)
        try:
            crear_similar(contexto, primero((iter(fuentes.values())), "no se encuentra el dato buscado"))
        except ValueError as error:
            self.ctx.echo('Crear similar: ' + str(error))

    def on_enter(self):
        self.ctx.finish()
