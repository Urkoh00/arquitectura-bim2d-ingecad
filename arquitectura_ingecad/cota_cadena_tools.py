# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: continuar una cota lineal o alineada con dimensiones nativas y confirmación atómica.
import math

from tools.base import Tool

from .compat import require_document
from .geom.soldadura import TOLERANCIA
from .incidencias_ejecucion import ERRORES_ORDEN


class CotaCadenaTool(Tool):
    name = 'COTACADENA'

    def start(self):
        self.name = type(self).name
        self.base = None
        self.puntos = []
        self.entity_picker = True
        self.prompt('Cadena: designe una cota lineal o alineada para continuarla:')

    def on_point(self, punto):
        try:
            if self.base is None:
                self._base(self.ctx.services.pick_entity(punto))
            else:
                largo = sum((punto[i] - self.origen[i]) * self.eje[i] for i in range(2))
                p = tuple(self.origen[i] + self.eje[i] * largo for i in range(2))
                if math.dist(p, self.puntos[-1]) <= TOLERANCIA:
                    raise ValueError('El punto repite el extremo anterior')
                self.puntos.append(p)
            self.prompt('Cadena: siguiente extremo [Deshacer] o Intro para dibujarla; Esc cancela:')
        except ERRORES_ORDEN as error:
            self.ctx.echo('COTACADENA: ' + str(error))

    def _base(self, entidad):
        if entidad is None or entidad.dxftype() != 'DIMENSION' or (entidad.dxf.dimtype & 15) not in (0, 1):
            raise ValueError('Designe una cota lineal o alineada')
        from .capas_dxf import bloqueada
        if bloqueada(require_document(self.ctx).doc, entidad.dxf.layer):
            raise ValueError('La capa de la cota de partida está bloqueada')
        self.origen = tuple(entidad.dxf.defpoint2)[:2]
        fin = tuple(entidad.dxf.defpoint3)[:2]
        largo = math.dist(self.origen, fin)
        if largo <= TOLERANCIA:
            raise ValueError('La cota de partida tiene longitud nula')
        if (entidad.dxf.dimtype & 15) == 0:
            angulo = math.radians(entidad.dxf.angle)
            self.eje = (math.cos(angulo), math.sin(angulo))
        else:
            self.eje = tuple((fin[i] - self.origen[i]) / largo for i in range(2))
        altura = entidad.dxf.defpoint
        self.separacion = ((altura.x - self.origen[0]) * -self.eje[1]
                           + (altura.y - self.origen[1]) * self.eje[0])
        proyectado = sum((fin[i] - self.origen[i]) * self.eje[i] for i in range(2))
        self.puntos = [tuple(self.origen[i] + self.eje[i] * proyectado for i in range(2))]
        self.base = entidad
        self.capa = entidad.dxf.layer
        self.entity_picker = False

    def on_option(self, texto):
        if str(texto).strip().casefold() not in ('deshacer', 'd'):
            return False
        if len(self.puntos) > 1:
            self.puntos.pop()
        return True

    def preview_segments(self, cursor):
        if self.base is None:
            return []
        return list(zip(self.puntos, self.puntos[1:] + [tuple(cursor[:2])]))

    def on_enter(self):
        from .cotas import EstablecerEstiloCotas as _StyleCommand, dimension_commands
        from .transactions import SafeArchitecturalCommand
        if self.base is not None and len(self.puntos) > 1:
            tramos = [(a, b, (a[0] - self.eje[1] * self.separacion,
                              a[1] + self.eje[0] * self.separacion))
                      for a, b in zip(self.puntos, self.puntos[1:])]
            try:
                comandos = dimension_commands(tramos, require_document(self.ctx), self.capa)
                self.ctx.execute(SafeArchitecturalCommand('ARQ continuar cadena de cotas',
                                                          [_StyleCommand(0.20, self.capa), *comandos]))
            except ERRORES_ORDEN as error:
                self.ctx.echo('COTACADENA: ' + str(error))
                return
        self.ctx.finish()


class CotaCadenaTexto(CotaCadenaTool):
    name = '-COTACADENA'
