# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cámara persistente por planta; el marco mundial y los ajustes proceden de una definición.
"""p/q son los extremos horizontales del plano de imagen; lado, el observador XY.

Las alturas de observador y objetivo se miden desde el nivel elegido. El marco
impreso es otra medida: representa una imagen sin escala métrica del edificio.
"""
from copy import deepcopy
import math

from .geom.perspectiva import Camara, CamaraParalela, numero_finito as _numero
from .levels import load

PREDETERMINADOS = {'altura_ojo': 1.6, 'altura_objetivo': 1.6, 'angulo': 60.0,
                  'ancho_marco': 10.0, 'alto_marco': 7.5, 'cercano': .05, 'alcance': 100.0}


def camara(datos):
    ajustes = datos.get('perspectiva')
    if not isinstance(ajustes, dict):
        raise ValueError('Faltan los ajustes de la perspectiva')
    if es_isometrica(datos):
        try:
            return CamaraParalela((*ajustes['objetivo_xy'][:2], ajustes['base']), ajustes['direccion'])
        except (KeyError, TypeError) as error:
            raise ValueError('La isometría contiene datos incompletos o no válidos') from error
    try:
        ojo = [*datos['lado'][:2], ajustes['base'] + ajustes['altura_ojo']]
        objetivo = list(ajustes['objetivo_xy'])
        objetivo.append(ajustes['base'] + ajustes['altura_objetivo'])
        return Camara(ojo, objetivo, angulo=ajustes['angulo'], ancho=ajustes['ancho_marco'],
                      alto=ajustes['alto_marco'], cercano=ajustes['cercano'],
                      alcance=ajustes['alcance'])
    except (KeyError, TypeError, IndexError) as error:
        raise ValueError('La cámara contiene datos incompletos o no válidos') from error


def es_isometrica(datos):
    """Una perspectiva en proyección isométrica (``ISOMETRIAARQ``), no cónica."""
    ajustes = datos.get('perspectiva')
    return isinstance(ajustes, dict) and ajustes.get('proyeccion') == 'isometrica'


def resolver(dibujo, datos, lectura=None):
    if 'guia_cara' in datos:
        raise ValueError('La perspectiva no admite una guía de alzado por cara')
    nuevos = deepcopy(datos)
    ajustes = nuevos.get('perspectiva')
    if not isinstance(ajustes, dict) or not isinstance(ajustes.get('level_id'), str):
        raise ValueError('Falta la planta o la definición de perspectiva')
    niveles = load(dibujo)['levels'] if lectura is None else lectura['niveles']
    nivel = next((n for n in niveles if n['id'] == ajustes['level_id']), None)
    if nivel is None:
        raise ValueError('La planta de la perspectiva ya no existe; vuelva a definir la cámara')
    for clave in PREDETERMINADOS:
        ajustes[clave] = _numero(ajustes.get(clave), clave)
    if ajustes['altura_ojo'] <= 0 or ajustes['altura_objetivo'] < 0:
        raise ValueError('La altura del observador debe ser positiva y la del objetivo no negativa')
    objetivo = ajustes.get('objetivo_xy')
    if not isinstance(objetivo, (list, tuple)) or len(objetivo) != 2:
        raise ValueError('Falta el objetivo XY de la cámara')
    for valor in objetivo:
        _numero(valor, 'Objetivo XY')
    ajustes['base'] = float(nivel['elevation'])
    try:
        puntos = [nuevos[campo] for campo in ('p', 'q', 'lado')]
        if any(len(p) != 2 for p in puntos):
            raise ValueError('El encuadre necesita puntos XY')
        for punto in puntos:
            for valor in punto:
                _numero(valor, 'Coordenada de cámara')
    except (KeyError, TypeError) as error:
        raise ValueError('Faltan los puntos XY de la cámara') from error
    cam = camara(nuevos)
    centro = tuple(ajustes['objetivo_xy'])
    if isinstance(cam, CamaraParalela):
        # En planta, la guía va del lado del observador al centro; p y q marcan su anchura.
        nuevos['p'] = [centro[i] - cam.derecha[i] * 2.0 for i in (0, 1)]
        nuevos['q'] = [centro[i] + cam.derecha[i] * 2.0 for i in (0, 1)]
        return nuevos
    semiancho = math.dist(cam.ojo, cam.objetivo) * cam.tangente
    _numero(semiancho, 'Plano de imagen')
    nuevos['p'] = [centro[i] - cam.derecha[i] * semiancho for i in (0, 1)]
    nuevos['q'] = [centro[i] + cam.derecha[i] * semiancho for i in (0, 1)]
    return nuevos


def definir(dibujo, ojo, objetivo, **opciones):
    nivel = load(dibujo)['active']
    ajustes = {**PREDETERMINADOS, 'level_id': nivel,
               'objetivo_xy': list(objetivo[:2]), **opciones}
    # La resolución reconstruye el plano de imagen desde su centro real.
    datos = {'tipo': 'perspectiva', 'p': list(objetivo[:2]), 'q': list(objetivo[:2]),
             'lado': list(ojo[:2]), 'profundidad': None, 'perspectiva': ajustes}
    return resolver(dibujo, datos)

numero_finito = _numero
