# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: edita una escalera conservando INSERT, identidad y marco CAD en Deshacer/Rehacer.
from copy import deepcopy

from core.commands import Command

from . import escaleras
from .architectural import guardar_datos_bim as _xdata, metadata
from .frame import FRAME_APPID


class EditarEscalera(Command):
    name = 'ARQ editar escalera'
    modulo = escaleras       # el ascensor usa la misma orden con sus propios datos
    needs_regen = True
    ATRIBUTOS = ('name', 'insert', 'rotation', 'xscale', 'yscale', 'zscale', 'extrusion', 'layer')

    def __init__(self, entidad, valores):
        if entidad.dxftype() != 'INSERT':
            raise ValueError('El elemento debe ser una referencia de bloque')
        normal = entidad.dxf.extrusion
        if abs(normal.x) > 1e-8 or abs(normal.y) > 1e-8:
            raise ValueError('El elemento debe conservar su plano de inserción horizontal')
        originales = self.modulo.leer(entidad)
        nuevos = {**originales, **deepcopy(valores)}
        for clave in ('id', 'kind', 'schema', 'position', 'base', 'level_id', 'level', 'level_offset'):
            if clave in originales:
                nuevos[clave] = originales[clave]
        self.nuevos = self.modulo.normalizar(nuevos)
        self.entidad = entidad
        self.anteriores = deepcopy(metadata(entidad))
        self.atributos = {k: deepcopy(entidad.dxf.get(k)) if entidad.dxf.hasattr(k) else None
                          for k in self.ATRIBUTOS}
        self.marco = deepcopy(list(entidad.get_xdata(FRAME_APPID))) if entidad.has_xdata(FRAME_APPID) else None
        self.nombre = self.modulo.nombre_bloque(self.nuevos)
        self.creado = False

    def do(self, documento):
        from .level_layers import require_new, require_unlocked

        require_unlocked(documento, self.entidad)
        require_new(documento.doc, self.nuevos)
        if self.nombre not in documento.doc.blocks:
            bloque = documento.doc.blocks.new(self.nombre)
            self.creado = True
            for trazo in self.modulo.simbolo(self.nuevos):
                bloque.add_lwpolyline(trazo['points'], close=trazo['closed'],
                                     dxfattribs={'layer': '0', 'color': 0})
        self.entidad.update_dxf_attribs({
            'name': self.nombre,
            'insert': (*self.nuevos['position'], self.nuevos['base'] - self.nuevos.get('level_offset', 0)),
            'rotation': self.nuevos['rotation'], 'extrusion': (0, 0, 1),
            'xscale': 1, 'yscale': -1 if self.nuevos['mirrored'] else 1, 'zscale': 1,
        })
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

guardar_datos_bim = _xdata
