# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ARMARIOBIM: la interacción de la orden, separada de la geometría (cabinets.py) para que esta
#   pueda viajar a IngeTrazo sin cargar IngeCAD.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""CAD interaction separated from the shared cabinet geometry."""
from copy import deepcopy

from . import cabinets
from .architectural import metadata
from .compat import require_document
from .opening_tools import CarpinteriaTool


class CabinetTool(CarpinteriaTool):
    name = 'ARMARIOBIM'

    def start(self):
        self.name = type(self).name
        self._cache = None
        self.active = True
        documento = require_document(self.ctx)
        self.values = cabinets.valores_iniciales()
        self.values.update(deepcopy(getattr(documento, '_arq_opciones_armario', {})))
        self.seleccion = self._seleccion_armarios()
        self.values['accion_armario'] = 'insertar'
        self.values['_hay_seleccion'] = bool(self.seleccion)
        from .bim_dialogs import available
        if available(self.ctx):
            dlg, read = cabinets.form(self.ctx, self.values)
            if dlg.exec() != 1:
                self.on_cancel()
                return
            self.values = read()
            self.aplicar_opciones()
        self._prompt()

    def _seleccion_armarios(self):
        seleccionar = getattr(self.ctx.services, 'selected_entities', None)
        entidades = seleccionar() if callable(seleccionar) else []
        return [e for e in entidades if (metadata(e) or {}).get('cabinet')]

    def _prompt(self):
        if self.active:
            self.prompt('ARMARIOBIM: designe la cara frontal o [Ficha/Modificar selección/Fin]:')

    def aplicar_opciones(self):
        if self.values.get('accion_armario') != 'modificar':
            return
        try:
            self.modificar_seleccion()
        except ValueError as error:
            self.ctx.echo('ARMARIOBIM: ' + str(error))

    def modificar_seleccion(self):
        if not self.seleccion:
            self.ctx.echo('ARMARIOBIM: seleccione primero uno o varios armarios.')
            return
        # Tabla y selección comparten la edición; solo cambian las respuestas.
        valores = {clave: self.values[clave]
                   for clave in ('operation', 'maletero', 'altura_division')}
        cabinets.aplicar_tabla(self.ctx, [(entidad, valores) for entidad in self.seleccion])
        self.on_enter()

    def on_point(self, p):
        if not self.active:
            return
        from .transactions import apply_architectural_change
        try:
            muro, especificacion = self._wall_at(tuple(p[:2]))
            if muro is None:
                raise ValueError('Designe una cara de muro de partición')
            estacion, transversal = especificacion.local(tuple(p[:2]))
            valores = dict(self.values, offset=estacion,
                           side=1 if transversal >= (especificacion.lo + especificacion.hi) / 2 else -1,
                           tramo_posicion=estacion / especificacion.length)
            _muros, segmentos, registros = self._model()
            valores = cabinets.ajustar_frente(
                especificacion, valores, segmentos.get(especificacion.id, []),
                registros[especificacion.id]['height'],
                dibujo=require_document(self.ctx).doc, muro=registros[especificacion.id],
            )
            opciones = {clave: valores[clave] for clave in (
                'tamano_hoja', 'forzar_par', 'tramo_armario', 'tramo_posicion',
                'maletero', 'altura_division', 'longitud_maxima', 'altura_puertas')}
            cambio = cabinets.create(
                muro, valores['offset'], valores['width'], valores['niche_depth'],
                valores['height'], valores['leaves'], valores['operation'], valores['side'],
                valores['sill'], mode=valores['cabinet_mode'],
                body_material=valores['body_material'], mark=valores.get('mark', ''), **opciones,
            )
            apply_architectural_change(self.ctx, cambio, kind='opening')
            self._cache = None
            require_document(self.ctx)._arq_opciones_armario = deepcopy(self.values)
            aviso = cabinets.niche_warning(metadata(muro) or {}, valores['cabinet_mode'])
            if aviso:
                self.ctx.echo('ARMARIOBIM: aviso: ' + aviso)
        except ValueError as error:
            self.ctx.echo('ARMARIOBIM: ' + str(error))
        self._prompt()

    def on_enter(self):
        self.active = False
        self.ctx.finish()

    def on_cancel(self):
        self.on_enter()

    def on_option(self, texto):
        opcion = str(texto).strip().casefold()
        if opcion in ('f', 'fin'):
            self.on_enter()
            return True
        if opcion in ('ficha', 'modificar', 'modificar selección', 'modificar seleccion'):
            if opcion != 'ficha':
                self.values['accion_armario'] = 'modificar'
                try:
                    self.modificar_seleccion()
                except ValueError as error:
                    self.ctx.echo('ARMARIOBIM: ' + str(error))
                return True
            from .bim_dialogs import available
            if available(self.ctx):
                cuadro, leer = cabinets.form(self.ctx, self.values)
                if cuadro.exec() == 1:
                    self.values = leer()
                    self.aplicar_opciones()
            return True
        return False

    def on_key(self, key):
        # El armario reutiliza la búsqueda del muro, pero no las cotas temporales
        # de CARPINTERIA ni los estados que inicializa esa herramienta.
        return False

    def tab_ready(self):
        return False

    def on_tab(self, text="", backwards=False):
        return False
