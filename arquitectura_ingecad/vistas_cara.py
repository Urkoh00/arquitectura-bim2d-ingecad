# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cámara del alzado por cara real; conserva muro y planta por su identidad.
"""El alcance es una decisión de vista, no una medida nueva del edificio.

La cara lo/hi sigue la normal izquierda del eje dirigido del muro. No se
adivina un recinto ni se cambia el modelo para obtener un dibujo más limpio.
"""
from copy import deepcopy
import math

from .architectural import metadata
from .geom.junctions import walls_from_records
from .geom.soldadura import TOLERANCIA
from .levels import load
from .validacion_fuentes import exigir
from .wall_constraints import resolve


CAMPOS = ('guia_cara', 'guia_recinto', 'guia_edificio', 'recorte_cercano', 'cota_minima', 'cota_maxima',
          'quiebros', 'cotas_alturas')


def _muro(dibujo, identificador, lectura=None):
    if lectura is not None:
        registro = lectura['fuentes'].get(identificador)
        fuentes = [registro] if registro is not None else []
    else:
        fuentes = [datos for e in dibujo.modelspace()
                   if (datos := metadata(e) or {}).get('kind') == 'wall'
                   and datos.get('id') == identificador]
    if len(fuentes) != 1 or fuentes[0].get('kind') != 'wall':
        raise ValueError('Muro de la cara inexistente o con identidad duplicada; elija otra cara')
    exigir(fuentes[0])
    return resolve(fuentes[0], load(dibujo), dibujo)


def resolver(dibujo, datos, lectura=None):
    """Recalcula la misma cámara desde su propietario actual, también al actualizar."""
    if 'guia_recinto' in datos:
        from .vistas_recinto import resolver as resolver_recinto
        return resolver_recinto(dibujo, datos, lectura)
    if 'guia_edificio' in datos:
        from .alzados_edificio import resolver as resolver_edificio
        return resolver_edificio(datos, lectura)
    if 'guia_cara' not in datos:
        return datos
    nuevos = deepcopy(datos)
    guia = nuevos['guia_cara']
    if not isinstance(guia, dict) or guia.get('side') not in ('lo', 'hi'):
        raise ValueError('Cara del alzado no válida; vuelva a designarla')
    for campo in ('wall_id', 'level_id'):
        if not isinstance(guia.get(campo), str) or not guia[campo].strip():
            raise ValueError('La guía necesita identidades válidas de muro y planta')
    distancia = guia.get('distancia')
    if (isinstance(distancia, bool) or not isinstance(distancia, (int, float))
            or not math.isfinite(distancia) or distancia <= TOLERANCIA):
        raise ValueError('El alcance debe ser una distancia positiva y finita')
    registro = _muro(dibujo, guia.get('wall_id'), lectura)
    spec, = walls_from_records([(registro['id'], registro)])
    if spec.curved:
        raise ValueError('La cara curva requiere un alzado por línea, no un desarrollo supuesto')
    catalogo = load(dibujo)
    nivel = next((n for n in catalogo['levels'] if n['id'] == guia.get('level_id')), None)
    if nivel is None:
        raise ValueError('La planta del alzado ya no existe; vuelva a designar la cara')
    base = float(registro['base'])
    cima = base + float(registro['height'])
    inferior = float(nivel['elevation'])
    siguientes = [float(n['elevation']) for n in catalogo['levels']
                  if n['elevation'] > inferior + TOLERANCIA]
    superior = min(siguientes) if siguientes else cima
    if cima <= inferior + TOLERANCIA or base >= superior - TOLERANCIA:
        raise ValueError('El muro no atraviesa la planta elegida')
    signo = 1 if guia['side'] == 'hi' else -1
    fuera = (spec.n[0] * signo, spec.n[1] * signo)
    offset = getattr(spec, guia['side']) + signo * distancia
    primero = spec.point(0, offset)
    segundo = spec.point(spec.length, offset)
    # Mirar la cara desde cada lado invierte la derecha de la imagen.
    if signo == 1:
        primero, segundo = segundo, primero
    medio = tuple((a + b) / 2 for a, b in zip(primero, segundo))
    nuevos.update(p=list(primero), q=list(segundo),
                  lado=[medio[0] - fuera[0], medio[1] - fuera[1]],
                  profundidad=distancia + spec.thickness, recorte_cercano=0.0,
                  cota_minima=inferior, cota_maxima=superior)
    return nuevos


def cara_recta(dibujo, entidad):
    """Solo una cara longitudinal con un único propietario da una dirección inequívoca."""
    if entidad is None or entidad.dxftype() != 'LINE':
        raise ValueError('Designe una cara longitudinal recta del muro')
    datos = metadata(entidad) or {}
    propietarios = datos.get('wall_ids', [])
    if datos.get('kind') != 'junction_edge' or len(propietarios) != 1:
        raise ValueError('Designe una cara de un único muro; no su eje ni un encuentro compartido')
    registro = _muro(dibujo, propietarios[0])
    spec, = walls_from_records([(registro['id'], registro)])
    if spec.curved:
        raise ValueError('La cara curva requiere un alzado por línea')
    extremos = [spec.local(entidad.dxf.start), spec.local(entidad.dxf.end)]
    lado = next((clave for clave in ('lo', 'hi')
                 if all(abs(p[1] - getattr(spec, clave)) <= TOLERANCIA for p in extremos)), None)
    if lado is None or abs(extremos[0][0] - extremos[1][0]) <= TOLERANCIA:
        raise ValueError('Designe la cara longitudinal, no la testa ni el eje del muro')
    return registro, spec, lado, tuple(sorted(p[0] for p in extremos))


def desde_cara(dibujo, entidad, punto, distancia=2.0):
    """La vista y la colocación de muebles leen la misma cara física."""
    registro, spec, lado, _tramo = cara_recta(dibujo, entidad)
    # La elección se guarda por identidad; cambiar la planta activa después no
    # debe trasladar una vista existente a otra planta.
    guia = {'wall_id': registro['id'], 'side': lado,
            'level_id': load(dibujo)['active'], 'distancia': distancia}
    return resolver(dibujo, {'tipo': 'alzado', 'guia_cara': guia})
