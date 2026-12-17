# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las transformaciones nativas de la guía conservan definición, dibujo y un solo Deshacer.
from copy import deepcopy
import math

from core.actions import SnapshotCommand
from core.commands import Command

from .architectural import metadata, reenlazar
from .frame import Affine, marco_bruto, marco_relativo


def _geometria(entidad):
    # Un espejo puede invertir la extrusión OCS de la polilínea. La definición
    # de vista siempre usa coordenadas del dibujo, no las coordenadas locales.
    return tuple((p.x, p.y) for p in entidad.vertices_in_wcs()), marco_bruto(entidad)


def _identidad(datos, clave='id'):
    valor = datos.get(clave)
    return valor if isinstance(valor, str) and valor else None


class RestaurarGuia(Command):
    name = 'ARQ conservar guía vinculada'
    needs_regen = True

    def __init__(self, captura, mensaje):
        self.captura = captura
        self.mensaje = mensaje

    def do(self, documento):
        self.captura.undo(documento)
        documento._arq_aviso_guias = self.mensaje

    def undo(self, documento):
        self.captura.do(documento)


class RetirarGuiaHuerfana(Command):
    name = 'ARQ retirar guía de vista borrada'
    needs_regen = True

    def __init__(self, dibujo, identidad):
        self.identidad = identidad
        self.entidades = [e for e in dibujo.modelspace()
                          if (metadata(e) or {}).get('view_id') == identidad]
        self.grupo = 'ARQGUIA_' + identidad
        self.contenido = list(dibujo.groups.get(self.grupo)) if self.grupo in dibujo.groups else None

    def do(self, documento):
        dibujo = documento.doc
        if self.grupo in dibujo.groups:
            dibujo.groups.get(self.grupo).clear()
            dibujo.groups.delete(self.grupo)
        for entidad in self.entidades:
            if entidad.is_alive and entidad.dxf.owner is not None:
                dibujo.modelspace().unlink_entity(entidad)

    def undo(self, documento):
        dibujo = documento.doc
        for entidad in self.entidades:
            reenlazar(dibujo.modelspace(), entidad)
        if self.contenido is not None:
            if self.grupo not in dibujo.groups:
                dibujo.groups.new(self.grupo)
            dibujo.groups.get(self.grupo).set_data(self.contenido)


class ConservarGuiaBorrada(Command):
    name = 'ARQ conservar guía de vista existente'
    needs_regen = True

    def __init__(self, dibujo, identidad, contenido):
        self.grupo = 'ARQGUIA_' + identidad
        self.contenido = contenido
        self.faltantes = [e for e in contenido if e.dxf.owner is None]
        self.despues = list(dibujo.groups.get(self.grupo)) if self.grupo in dibujo.groups else None

    def do(self, documento):
        dibujo = documento.doc
        for entidad in self.faltantes:
            reenlazar(dibujo.modelspace(), entidad)
        if self.grupo not in dibujo.groups:
            dibujo.groups.new(self.grupo)
        dibujo.groups.get(self.grupo).set_data(self.contenido)
        documento._arq_aviso_guias = ('Se conserva la guía: para borrar la vista, seleccione '
                                      'su dibujo; para ocultar ayudas, apague ARQ-VISTA-GUIAS')

    def undo(self, documento):
        dibujo = documento.doc
        dibujo.groups.get(self.grupo).clear()
        if self.despues is None:
            dibujo.groups.delete(self.grupo)
        else:
            dibujo.groups.get(self.grupo).set_data(self.despues)
        for entidad in self.faltantes:
            dibujo.modelspace().unlink_entity(entidad)


class GuiasReactor:
    name = 'arquitectura_guias'

    def before(self, documento):
        from .vistas_arq import vistas

        dibujo = documento.doc
        por_id = {}
        for ancla, datos in vistas(dibujo):
            if identidad := _identidad(datos):
                por_id.setdefault(identidad, []).append(ancla)
        captura = {'anclas': {identidad: anclas[0].dxf.handle
                             for identidad, anclas in por_id.items()},
                   'guias': {}}
        if not por_id:
            # La mayoría de órdenes de planta no tienen vistas que seguir.
            # Crear la primera vista ya construye sus grupos en VistaArq.
            return captura
        grupos = {}
        portadores = []
        for entidad in dibujo.modelspace():
            datos = metadata(entidad) or {}
            papel = datos.get('role', '')
            if (_identidad(datos, 'view_id') and isinstance(papel, str)
                    and (papel == 'marca' or papel.startswith('guia'))):
                grupos.setdefault(datos['view_id'], []).append(entidad)
            if (datos.get('role') not in ('guia', 'guia_camara')
                    or entidad.dxftype() != 'LWPOLYLINE'):
                continue
            portadores.append(entidad)
        for entidad in portadores:
            candidatas = por_id.get(_identidad(metadata(entidad), 'view_id'), [])
            if len(candidatas) != 1:
                continue
            ancla = candidatas[0]
            identidad = metadata(ancla)['id']
            captura['guias'][entidad.dxf.handle] = {
                'id': identidad, 'datos': deepcopy(metadata(ancla)),
                'geometria': _geometria(entidad), 'captura': SnapshotCommand(grupos[identidad]),
                'contenido': (list(dibujo.groups.get('ARQGUIA_' + identidad))
                              if 'ARQGUIA_' + identidad in dibujo.groups else grupos[identidad]),
            }
        return captura

    def react(self, documento, anteriores):
        if not anteriores['anclas'] and not anteriores['guias']:
            return None
        from .transactions import SafeArchitecturalCommand
        from .vistas_arq import VistaArq, vistas
        from .vistas_edicion import comprobar_edicion, datos_actuales, fuente, normalizar

        dibujo = documento.doc
        actuales = {identidad for _ancla, datos in vistas(dibujo)
                    if (identidad := _identidad(datos))}
        con_guia = {_identidad(datos, 'view_id') for entidad in dibujo.modelspace()
                    if (datos := metadata(entidad) or {}).get('role') in ('guia', 'guia_camara')}
        comandos = [RetirarGuiaHuerfana(dibujo, identidad)
                    for identidad in anteriores['anclas'] if identidad not in actuales]
        procesadas = set()
        for manejador, antes in anteriores['guias'].items():
            entidad = dibujo.entitydb.get(manejador)
            if antes['id'] in procesadas or antes['id'] not in actuales:
                continue
            if entidad is None or not entidad.is_alive or entidad.dxf.owner is None:
                if antes['id'] not in con_guia:
                    comandos.append(ConservarGuiaBorrada(dibujo, antes['id'], antes['contenido']))
                    procesadas.add(antes['id'])
                continue
            geometria = _geometria(entidad)
            if geometria == antes['geometria']:
                continue
            try:
                ancla = fuente(dibujo, entidad)
                if metadata(ancla) != antes['datos']:
                    continue
                comprobar_edicion(dibujo, ancla)
                datos = datos_actuales(ancla)
                if 'guia_cara' in datos or 'guia_recinto' in datos:
                    raise ValueError('El alzado sigue su cara de muro o recinto; use sus agarres o pase expresamente a Por línea')
                transformacion = Affine(marco_relativo(geometria[1], antes['geometria'][1]))
                if not transformacion.uniform:
                    raise ValueError('La guía no admite una escala desigual; edite su definición en la ficha')
                inicial, final = geometria[0][:2]
                if datos.get('quiebros'):
                    # La guía es la línea entera; la vista guarda su línea de referencia.
                    if not all(math.dist(transformacion.point(p), q) <= 1e-7
                               for p, q in zip(antes['geometria'][0], geometria[0])):
                        raise ValueError('La línea quebrada se edita con sus agarres o en la ficha de la vista')
                    inicial, final = (tuple(transformacion.point(datos[c])) for c in ('p', 'q'))
                if datos['tipo'] == 'perspectiva':
                    nuevos = normalizar(ancla, {'ojo_x': inicial[0], 'ojo_y': inicial[1],
                                               'objetivo_x': final[0], 'objetivo_y': final[1]})
                    comandos.append(VistaArq(nuevos, ancla))
                    procesadas.add(antes['id'])
                    continue
                valores = {'accion': 'editar', 'p': inicial, 'q': final}
                if all(math.dist(transformacion.point(p), q) <= 1e-7
                       for p, q in zip(antes['geometria'][0], geometria[0])):
                    lado = transformacion.point(datos['lado'])
                    cruz = ((final[0] - inicial[0]) * (lado[1] - inicial[1])
                            - (final[1] - inicial[1]) * (lado[0] - inicial[0]))
                    valores['mirada'] = 1 if cruz > 0 else -1
                    if datos['profundidad'] is not None:
                        valores['profundidad'] = datos['profundidad'] * transformacion.scale
                    if datos.get('quiebros'):
                        valores['quiebros'] = [[s * transformacion.scale, t * transformacion.scale]
                                               for s, t in datos['quiebros']]
                nuevos = normalizar(ancla, valores)
                comandos.append(VistaArq(nuevos, ancla))
            except (ValueError, KeyError, TypeError) as error:
                antes['captura'].commit(documento)
                comandos.append(RestaurarGuia(antes['captura'], 'Guía sin modificar: ' + str(error)))
            procesadas.add(antes['id'])
        if comandos:
            return SafeArchitecturalCommand('ARQ seguir guía de vista', comandos)
        return None


def notificar(contexto):
    from .compat import require_document

    documento = require_document(contexto)
    mensaje = getattr(documento, '_arq_aviso_guias', None)
    if mensaje:
        contexto.echo(mensaje)
        documento._arq_aviso_guias = None
