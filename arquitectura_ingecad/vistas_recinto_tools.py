# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: creación guiada y textual de alzados interiores, con la misma preparación y validación.
from tools.base import Tool

from .architectural import metadata
from .arq_properties import resolve_arch_entity
from .compat import require_document
from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto


def indices(texto, cantidad):
    entrada = str(texto).strip().casefold()
    if entrada == 'todos':
        return list(range(cantidad))
    try:
        elegidos = [int(x.strip()) - 1 for x in entrada.replace(',', ';').split(';')]
    except ValueError as error:
        raise ErrorValidacionCampo('Indique números separados por ; o Todos', 'tramos') from error
    if (not elegidos or len(set(elegidos)) != len(elegidos)
            or any(i < 0 or i >= cantidad for i in elegidos)):
        raise ErrorValidacionCampo('Los tramos deben existir y no repetirse', 'tramos')
    return elegidos


class AlzadosRecintoTool(Tool):
    name = 'ALZADOSRECINTO'

    def start(self):
        self.name = type(self).name
        self.entidad = None
        self.opciones = None
        self.proyeccion = []
        self.entity_picker = True
        self.prompt('Alzados interiores: designe el contorno o rótulo de un recinto:')

    def on_point(self, punto):
        from .vistas_recinto import generar
        try:
            if self.entidad is None:
                elegida = self.ctx.services.pick_entity(punto)
                entidad, motivo = resolve_arch_entity(require_document(self.ctx), elegida)
                if entidad is None or metadata(entidad).get('kind') != 'space':
                    raise ValueError(motivo or 'Designe el contorno o rótulo de un recinto')
                self.entidad = entidad
                self.configurar()
                return
            if self.opciones is None:
                self.ctx.echo('Responda antes a las opciones de la serie')
                return
            cambios = generar(self.ctx, self.entidad, punto, **self.opciones)
            self.ctx.echo(f'{len(cambios)} alzados interiores creados en un único Deshacer')
            self.ctx.finish()
        except (ValueError, RuntimeError) as error:
            self.ctx.echo('Alzados interiores sin cambios: ' + str(error))
            if self.opciones is None:
                self.entidad = None

    def configurar(self):
        from .vistas_recinto_ficha import formulario
        cuadro, leer = formulario(self.ctx, self.entidad)
        if cuadro.exec() != 1:
            self.ctx.finish()
            return
        self.confirmar(leer())

    def confirmar(self, valores):
        from .vistas_arq import calcular
        from .vistas_recinto import preparar

        cambios = preparar(self.ctx, self.entidad, (0, 0), **valores)
        self.proyeccion = []
        for cambio in cambios:
            datos, _camara, resultado, _huella = calcular(require_document(self.ctx).doc, cambio.datos)
            x, y = datos['insert']
            self.proyeccion.extend(([(a[0] + x, a[1] + y), (b[0] + x, b[1] + y)])
                                   for a, b, _origen in resultado['vistos'])
        self.opciones = valores
        self.entity_picker = False
        self.prompt('Alzados interiores: punto de inserción de la serie:')

    def preview_segments(self, cursor):
        return [((a[0] + cursor[0], a[1] + cursor[1]),
                 (b[0] + cursor[0], b[1] + cursor[1])) for a, b in self.proyeccion]


class AlzadosRecintoTexto(PreguntasTexto, AlzadosRecintoTool):
    name = '-ALZADOSRECINTO'

    def configurar(self):
        from .vistas_estado import contexto
        from .vistas_recinto import tramos

        lista = tramos(contexto(require_document(self.ctx).doc), metadata(self.entidad)['id'])
        for i, tramo in enumerate(lista):
            self.ctx.echo(f"{i + 1}: {tramo['longitud']:.3f} m · {tramo['motivo'] or 'Disponible'}")
        disponibles = ';'.join(str(i + 1) for i, tramo in enumerate(lista) if tramo['disponible'])

        def aceptar(valores):
            elegidos = indices(valores['tramos'], len(lista))
            self.confirmar({'indices': elegidos, 'distancia': valores['distancia'],
                            'separacion': valores['separacion']})

        self.preguntar([Campo('tramos', 'Tramos separados por ; o Todos'),
                        Campo('distancia', 'Distancia del observador (m)', 'numero', decimales=None),
                        Campo('separacion', 'Separación entre dibujos (m)', 'numero', decimales=None)],
                       {'tramos': disponibles, 'distancia': 1.5, 'separacion': 2.0}, aceptar)


class VistasTexto(Tool):
    name = '-VISTASARQ'

    def start(self):
        from .vistas_gestor import inventario
        self.name = type(self).name
        self.filas = inventario(self.ctx)
        self.elegida = None
        for i, fila in enumerate(self.filas):
            self.ctx.echo(f"{i + 1}: {fila['nombre']} · {fila['tipo']} · {fila['modo']} · {fila['estado']} · {fila['id']}")
        if not self.filas:
            self.ctx.echo('El dibujo aún no tiene vistas')
            self.ctx.finish()
            return
        self.prompt('Gestor de vistas: número de la vista <Cancelar>:')

    def wants_raw_text(self):
        return True

    def on_option(self, texto):
        from .vistas_gestor import actuar
        try:
            if self.elegida is None:
                elegidos = indices(texto, len(self.filas))
                if len(elegidos) != 1:
                    raise ValueError('Elija una sola vista')
                self.elegida = self.filas[elegidos[0]]['id']
                self.prompt('Gestor de vistas [Actualizar/Eliminar/Dibujo/Guia] <Cancelar>:')
                return True
            acciones = {'actualizar': 'actualizar', 'eliminar': 'eliminar',
                        'dibujo': 'dibujo', 'guia': 'guia', 'guía': 'guia'}
            accion = acciones.get(str(texto).casefold().strip())
            if accion is None:
                raise ValueError('Elija Actualizar, Eliminar, Dibujo o Guia')
            if accion in ('dibujo', 'guia'):
                from core.plugins import PluginContext
                contexto = PluginContext(self.ctx.services.window, self.ctx.echo)
            else:
                contexto = self.ctx
            actuar(contexto, self.elegida, accion)
            self.ctx.finish()
        except (ValueError, RuntimeError) as error:
            self.ctx.echo('Gestor de vistas: ' + str(error))
        return True

    def on_enter(self):
        self.ctx.finish()
