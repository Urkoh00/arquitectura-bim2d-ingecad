# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: órdenes OBSTACULOARQ y -OBSTACULOARQ: convierten polilíneas cerradas en obstáculos de sombra.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
from __future__ import annotations

from tools.base import Tool

from . import obstaculos as O
from .compat import require_document
from .incidencias_ejecucion import ERRORES_ORDEN
from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto


def campos():
    return [Campo("height", "Altura del obstáculo (m)", "numero", minimo=0.1, maximo=500.0),
            Campo("base", "Cota de su arranque (m)", "numero", minimo=-50.0, maximo=500.0),
            Campo("name", "Nombre")]


def resumen(datos):
    return f"{datos['name']}: de {datos['base']:.2f} a {datos['base'] + datos['height']:.2f} m".replace(".", ",")


class ObstaculoTool(Tool):
    """OBSTACULOARQ: ficha y polilíneas cerradas; cada una pasa a ser un obstáculo de sombra."""
    name = "OBSTACULOARQ"
    wants_selection = True
    sin_dialogos = False

    def start(self):
        from .bim_dialogs import available

        self.name = type(self).name
        self.documento = require_document(self.ctx)
        self.valores = {**O.POR_DEFECTO, **getattr(self.documento, "_arq_obstaculo", {})}
        if self.sin_dialogos:
            self.preguntar(campos(), self.valores, self._aceptar)
            return
        if available(self.ctx):
            from .balcon_tools import ficha_campos

            ficha, leer = ficha_campos(self.ctx, "Obstáculo de sombra", campos(), self.valores, O.normalizar,
                                       "Designe después las polilíneas cerradas de su contorno en planta.", resumen)
            if ficha.exec() != 1:
                self.ctx.finish()
                return
            self.valores = leer()
        self.prompt(f"{self.name}: designe polilíneas cerradas:")

    def _aceptar(self, valores):
        try:
            self.valores = O.normalizar({**self.valores, **valores})
        except ValueError as error:
            raise ErrorValidacionCampo(str(error)) from error
        self.prompt(f"{self.name}: designe polilíneas cerradas:")

    def on_selection(self, entidades):
        from core.layers import NewLayerCommand

        from .transactions import SafeArchitecturalCommand, apply_architectural_change

        from core.actions import EraseCommand

        pasos, malas, origen = [], 0, []
        for entidad in entidades:
            try:
                pasos.append(O.crear(O.contorno(entidad), self.valores))
                origen.append(entidad)
            except ValueError:
                malas += 1
        if not pasos:
            self.ctx.echo(f"{self.name}: designe polilíneas cerradas, sin arcos")
            self.ctx.finish()
            return
        try:
            apply_architectural_change(self.ctx, SafeArchitecturalCommand(
                "ARQ obstáculos", [NewLayerCommand(O.LAYER, color=8), *pasos, EraseCommand(origen)]))
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return
        self.documento._arq_obstaculo = {k: v for k, v in self.valores.items() if k != "name"}
        self.ctx.echo(f"{self.name}: {len(pasos)} obstáculo(s): " + resumen(O.normalizar(self.valores))
                      + (f"; {malas} designado(s) no son polilíneas cerradas" if malas else ""))
        self.ctx.finish()

    def on_enter(self):
        self.ctx.finish()


class ObstaculoTexto(PreguntasTexto, ObstaculoTool):
    name = "-OBSTACULOARQ"
    sin_dialogos = True
