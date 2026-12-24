# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cámara en planta, vista previa reutilizada e inserción de perspectiva sin ventanas.
from copy import deepcopy
import math

from tools.base import Tool

from .compat import require_document
from .levels import load
from .perspectiva_modelo import PREDETERMINADOS, definir
from .vistas_arq import actualizar, calcular, generar, nombre_libre, texto_numero as _texto_numero

CAMPOS = {'Ojo': 'altura_ojo', 'Objetivo': 'altura_objetivo', 'Angulo': 'angulo',
          'Alcance': 'alcance', 'Marco': 'ancho_marco'}


class PerspectivaTool(Tool):
    name = 'PERSPECTIVAARQ'

    def start(self):
        self.name = type(self).name
        self.dibujo = require_document(self.ctx).doc
        self.opciones = dict(PREDETERMINADOS, level_id=load(self.dibujo)['active'])
        self.puntos = []
        self.esperando = None
        self.nombre = nombre_libre(self.dibujo, 'perspectiva')
        self.datos = None
        self.segmentos = []
        self._pedir()

    def _pedir(self):
        pasos = ('posición del observador en planta', 'punto hacia el que mira en planta',
                 'inserción de la perspectiva (sin escala)')
        self.prompt(f'{self.name}: {pasos[len(self.puntos)]} '
                    '[Ojo/Objetivo/Angulo/Alcance/Marco/Planta/Nombre/Actualizar/Obsoletas]:')

    def _preparar(self):
        self.datos = None
        self.segmentos = []
        if len(self.puntos) < 2:
            return
        datos = definir(self.dibujo, *self.puntos, **self.opciones)
        datos['nombre'] = self.nombre
        self.datos, _cam, resultado, _huella = calcular(self.dibujo, datos)
        self.segmentos = [(a, b) for a, b, _ident in resultado['vistos']]
        ancho = self.opciones['ancho_marco']
        alto = self.opciones['alto_marco']
        marco = [(0, 0), (ancho, 0), (ancho, alto), (0, alto)]
        self.segmentos.extend(zip(marco, marco[1:] + marco[:1]))
        if not resultado['vistos']:
            self.ctx.echo('El encuadre no contiene líneas visibles; revise posición y ajustes')

    def on_option(self, texto):
        texto = str(texto).strip()
        if self.esperando is not None:
            campo = self.esperando
            try:
                if campo == 'Nombre':
                    if not texto:
                        raise ValueError('El nombre no puede estar vacío')
                    self.nombre = texto
                elif campo == 'Planta':
                    niveles = load(self.dibujo)['levels']
                    nivel = next((n for n in niveles if texto.casefold() in
                                  (n['id'].casefold(), n['name'].casefold())), None)
                    if nivel is None:
                        raise ValueError('Planta inexistente')
                    self.opciones['level_id'] = nivel['id']
                else:
                    valor = _texto_numero(texto)
                    clave = CAMPOS[campo]
                    if valor is None:
                        raise ValueError('Se requiere un número finito')
                    if campo == 'Angulo' and not 10 <= valor <= 120:
                        raise ValueError('El ángulo debe estar entre 10 y 120 grados')
                    if (campo == 'Objetivo' and valor < 0 or campo == 'Ojo' and valor <= 0
                            or campo == 'Marco' and valor <= 0
                            or campo == 'Alcance' and valor <= self.opciones['cercano']):
                        raise ValueError('La medida no deja una cámara válida')
                    self.opciones[clave] = valor
                    if campo == 'Marco':
                        self.opciones['alto_marco'] = valor * .75
                self._preparar()
            except (ValueError, RuntimeError) as error:
                self.ctx.echo(f'{self.name}: {error}')
                return True
            self.esperando = None
            self._pedir()
            return True
        opcion = next((n for n in (*CAMPOS, 'Planta', 'Nombre')
                       if n.casefold() == texto.casefold()), None)
        if opcion:
            self.esperando = opcion
            self.prompt(f'{self.name}: {opcion} ' + (
                '(m sobre el suelo de la planta):' if opcion in ('Ojo', 'Objetivo') else ':'))
            return True
        if texto.casefold() in ('actualizar', 'obsoletas'):
            try:
                actualizar(self.ctx, solo_obsoletas=texto.casefold() == 'obsoletas')
            except (ValueError, RuntimeError) as error:
                self.ctx.echo(f'{self.name}: {error}')
            self.ctx.finish()
            return True
        return False

    def on_point(self, punto):
        if self.esperando:
            self.ctx.echo('Responda antes a la pregunta pendiente')
            return
        if not all(math.isfinite(float(v)) for v in punto[:2]):
            self.ctx.echo('Indique un punto finito')
            return
        try:
            if len(self.puntos) < 2:
                self.puntos.append(tuple(punto[:2]))
                self._preparar()
            else:
                datos = deepcopy(self.datos)
                datos.update(nombre=self.nombre, insert=list(punto[:2]))
                cambio = generar(self.ctx, datos)
                self.ctx.echo(f"{self.name}: {cambio.resumen['lineas']} líneas; imagen sin escala. "
                              'Actualizar la regenera desde el modelo.')
                self.segmentos = []
                self.ctx.finish()
                return
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f'{self.name}: {error}')
            self.datos = None
            self.segmentos = []
            if len(self.puntos) == 2:
                self.puntos.pop()
        self._pedir()

    def preview_segments(self, cursor):
        return [((a[0] + cursor[0], a[1] + cursor[1]),
                 (b[0] + cursor[0], b[1] + cursor[1])) for a, b in self.segmentos]

    def overlay(self, cursor):
        if len(self.puntos) != 2 or self.datos is None:
            return {'points': self.puntos}
        p, q, ojo = (tuple(self.datos[c]) for c in ('p', 'q', 'lado'))
        return {'chosen': [(ojo, p), (ojo, q), (p, q), (ojo, self.puntos[1])], 'points': [ojo]}

    def on_enter(self):
        self.ctx.finish()

texto_numero = _texto_numero
