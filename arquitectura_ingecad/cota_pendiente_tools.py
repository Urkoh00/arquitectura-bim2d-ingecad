# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: designación de fuente, superficie y colocación de la cota porcentual, sin ventanas.
from tools.base import Tool

from .architectural import metadata
from .compat import require_document
from .incidencias_ejecucion import ERRORES_ORDEN


class CotaPendienteTool(Tool):
    name = 'COTAPENDIENTE'

    def start(self):
        self.name = type(self).name
        self.fuente = None
        self.punto_modelo = None
        self.entity_picker = True
        self.prompt('Cota de pendiente: designe una cubierta o rampa [Actualizar/Estado]:')

    def on_point(self, punto):
        from . import cotas_pendiente as C
        from .arq_properties import resolve_arch_entity
        try:
            if self.fuente is None:
                entidad, motivo = resolve_arch_entity(require_document(self.ctx), self.ctx.services.pick_entity(punto))
                registro = metadata(entidad) or {} if entidad is not None else {}
                if registro.get('kind') not in ('roof', 'ramp'):
                    raise ValueError(motivo or 'Designe una cubierta o una rampa')
                self.fuente = registro['id']
                self.entity_picker = False
                self.prompt('Punto interior del faldón o tramo cuya pendiente se acota:')
            elif self.punto_modelo is None:
                info = C.medir(require_document(self.ctx).doc, self.fuente, punto)
                self.punto_modelo = tuple(punto[:2])
                self.ctx.echo(f"Pendiente de la superficie: {info['porcentaje']:.2f} %")
                self.prompt('Situación de la cota de pendiente:')
            else:
                C.crear(self.ctx, self.fuente, self.punto_modelo, tuple(punto[:2]))
                self.ctx.finish()
        except ERRORES_ORDEN as error:
            self.ctx.echo('COTAPENDIENTE: ' + str(error))

    def on_option(self, texto):
        from . import cotas_pendiente as C
        opcion = str(texto).strip().casefold()
        if opcion not in ('actualizar', 'estado'):
            return False
        try:
            if opcion == 'actualizar':
                self.ctx.echo(f'{C.actualizar(self.ctx)} cotas de pendiente actualizadas')
            else:
                dibujo = require_document(self.ctx).doc
                for entidad in dibujo.modelspace().query('DIMENSION'):
                    if (metadata(entidad) or {}).get('kind') == C.KIND:
                        self.ctx.echo(f"Pendiente {metadata(entidad)['id']}: {C.estado(dibujo, entidad)}")
            self.ctx.finish()
        except ERRORES_ORDEN as error:
            self.ctx.echo('COTAPENDIENTE: ' + str(error))
        return True

    def on_enter(self):
        self.ctx.finish()


class CotaPendienteTexto(CotaPendienteTool):
    name = '-COTAPENDIENTE'
