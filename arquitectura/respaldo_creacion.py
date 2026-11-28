# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: limpia una creación fallida aunque su fábrica no llegue a devolver la entidad.
"""Respaldo temporal de recursos; el diario de cada orden conserva las ediciones."""
from copy import deepcopy


class RespaldoCreacion:
    def __init__(self, documento):
        from .sync import snapshot_groups

        self.dibujo = documento.doc
        self.entidades = list(self.dibujo.modelspace())
        self.manejadores = set(self.dibujo.entitydb)
        self.capas_entidades = [(entidad, entidad.dxf.layer) for entidad in self.entidades]
        self.tablas = {}
        for nombre in ('layers', 'appids', 'linetypes', 'styles', 'dimstyles'):
            tabla = getattr(self.dibujo, nombre)
            self.tablas[nombre] = {
                entrada.dxf.name: deepcopy(entrada.dxf.all_existing_dxf_attribs())
                for entrada in tabla
            }
        self.bloques = {bloque.name for bloque in self.dibujo.blocks}
        self.grupos = snapshot_groups(self.dibujo)
        self.manejadores_grupos = {
            nombre: self.dibujo.groups.get(nombre).dxf.handle
            for nombre, _miembros, _descripcion in self.grupos
        }

    def restaurar(self):
        from .sync import arq_groups, create_group

        espacio = self.dibujo.modelspace()
        originales = {entidad.dxf.handle for entidad in self.entidades}
        for entidad in list(espacio):
            if entidad.dxf.handle not in originales:
                espacio.delete_entity(entidad)
        for entidad, capa in self.capas_entidades:
            if not entidad.is_alive:
                raise RuntimeError('Una creación fallida destruyó una entidad preexistente')
            if entidad.dxf.owner is None:
                espacio.add_entity(entidad)
            entidad.dxf.layer = capa
        for nombre, grupo in arq_groups(self.dibujo):
            grupo.clear()
            if nombre not in self.manejadores_grupos:
                self.dibujo.groups.delete(nombre)
        for nombre, miembros, descripcion in self.grupos:
            entidades = [self.dibujo.entitydb[manejador] for manejador in miembros]
            create_group(self.dibujo, nombre, entidades, descripcion,
                         self.manejadores_grupos[nombre])
        for bloque in list(self.dibujo.blocks):
            if bloque.name not in self.bloques:
                self.dibujo.blocks.delete_block(bloque.name, safe=False)
        for nombre, anteriores in self.tablas.items():
            tabla = getattr(self.dibujo, nombre)
            for entrada in list(tabla):
                if entrada.dxf.name not in anteriores:
                    tabla.remove(entrada.dxf.name)
            for nombre_entrada, atributos in anteriores.items():
                entrada = tabla.get(nombre_entrada)
                for clave in set(entrada.dxf.all_existing_dxf_attribs()) - set(atributos):
                    entrada.dxf.discard(clave)
                entrada.dxf.update(atributos)
        # También se descartan entidades desligadas y piezas de una cota que no
        # llegó a devolver su fábrica. No quedan identificadores parciales en DXF.
        for manejador in set(self.dibujo.entitydb) - self.manejadores:
            entidad = self.dibujo.entitydb.get(manejador)
            if entidad is not None and entidad.is_alive:
                self.dibujo.entitydb.delete_entity(entidad)
