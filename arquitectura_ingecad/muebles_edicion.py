# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: edita el INSERT de un mueble y su recurso paramétrico conservando identidad e historial.
from copy import deepcopy

from core.commands import Command

from . import muebles, muebles_catalogo
from .architectural import guardar_datos_bim as _xdata, metadata
from .frame import FRAME_APPID, reconcile
from .levels import load


def datos_actuales(entidad):
    registro = metadata(entidad) or {}
    from .validacion_fuentes import exigir
    exigir(registro, entidad=entidad.dxf.handle)
    if registro.get('kind') != 'furniture' or entidad.dxftype() != 'INSERT':
        raise ValueError('Seleccione una pieza de mobiliario de Arquitectura')
    normal = entidad.dxf.extrusion
    if abs(normal.x) > 1e-8 or abs(normal.y) > 1e-8:
        raise ValueError('El mueble debe conservar su plano de inserción horizontal')
    return muebles_catalogo.validar(reconcile(entidad, registro))


def preparar(entidad, valores):
    original = datos_actuales(entidad)
    candidata = {**original, **deepcopy(valores)}
    # La ficha devuelve parámetros; identidad, ubicación XY y reflejo pertenecen a la fuente.
    for clave in ('id', 'kind', 'schema', 'position', 'mirrored'):
        candidata[clave] = original[clave]
    candidata.pop('auto_recinto', None)
    catalogo = load(entidad.doc)
    nivel = next((n for n in catalogo['levels'] if n['id'] == candidata.get('level_id')), None)
    if nivel is None:
        raise ValueError('La planta elegida ya no existe')
    candidata['level'] = nivel['name']
    candidata['base'] = nivel['elevation'] + float(candidata.get('level_offset', 0))
    return muebles_catalogo.validar(candidata)


class EditarMueble(Command):
    """Se cambia el recurso, nunca el INSERT ni las otras referencias que lo comparten."""
    name = 'ARQ editar mobiliario'
    needs_regen = True
    ATRIBUTOS = ('name', 'insert', 'rotation', 'xscale', 'yscale', 'zscale', 'extrusion', 'layer')

    def __init__(self, entidad, valores):
        self.entidad = entidad
        self.nuevos = preparar(entidad, valores)
        self.anteriores = deepcopy(metadata(entidad))
        self.atributos = {k: deepcopy(entidad.dxf.get(k)) if entidad.dxf.hasattr(k) else None
                          for k in self.ATRIBUTOS}
        self.marco = (deepcopy(list(entidad.get_xdata(FRAME_APPID)))
                      if entidad.has_xdata(FRAME_APPID) else None)
        self.nombre = muebles.nombre_bloque(self.nuevos)
        self.creado = False

    def do(self, documento):
        from .level_layers import require_new, require_unlocked

        require_unlocked(documento, self.entidad)
        require_new(documento.doc, self.nuevos)
        if self.nombre not in documento.doc.blocks:
            bloque = documento.doc.blocks.new(self.nombre)
            self.creado = True
            muebles.dibujar_bloque(bloque, self.nuevos)
        self.nuevos['space_id'] = muebles.recinto_anfitrion(documento.doc, self.nuevos)
        # La geometría local ya tiene sus medidas efectivas. Se retira la escala
        # nativa para no aplicarla otra vez después de una edición CAD anterior.
        self.entidad.update_dxf_attribs({
            'name': self.nombre, 'insert': (*self.nuevos['position'],
                                           self.nuevos['base'] - self.nuevos['level_offset']),
            'rotation': self.nuevos['rotation'], 'extrusion': (0, 0, 1),
            'xscale': 1, 'yscale': -1 if self.nuevos.get('mirrored') else 1, 'zscale': 1})
        _xdata(documento.doc.modelspace(), self.entidad, self.nuevos)
        documento.dirty = True

    def undo(self, documento):
        for clave, valor in self.atributos.items():
            if valor is None:
                self.entidad.dxf.discard(clave)
            else:
                self.entidad.dxf.set(clave, valor)
        _xdata(documento.doc.modelspace(), self.entidad, self.anteriores)
        if self.marco is None:
            self.entidad.discard_xdata(FRAME_APPID)
        else:
            self.entidad.set_xdata(FRAME_APPID, self.marco)
        if self.creado and self.nombre in documento.doc.blocks:
            from ezdxf.lldxf.const import DXFBlockInUseError

            try:
                documento.doc.blocks.delete_block(self.nombre, safe=True)
            except DXFBlockInUseError:  # el bloque compartido sigue en uso y no debe purgarse
                pass
        documento.dirty = True


def cambio(entidad, valores):
    return EditarMueble(entidad, valores)

guardar_datos_bim = _xdata
