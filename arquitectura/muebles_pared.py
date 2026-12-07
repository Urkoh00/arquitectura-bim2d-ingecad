# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: coloca la trasera del mueble sobre una cara física sin modificar el muro.
"""La guía solo vive durante la orden; no crea una dependencia oculta del modelo."""
from copy import deepcopy
import math

from . import muebles, muebles_catalogo
from .compat import require_document
from .geom import polygon as P
from .geom.soldadura import TOLERANCIA
from .muebles_tipos import ANCLAJES
from .vistas_cara import cara_recta


def designar(ctx, entidad):
    """Congela la lectura de la cara y los obstáculos hasta cambiar el documento."""
    documento = require_document(ctx)
    dibujo = documento.doc
    if (entidad is None or not entidad.is_alive or entidad.doc is not dibujo
            or entidad.dxf.owner != dibujo.modelspace().block_record_handle):
        raise ValueError('Designe una cara del dibujo activo')
    capa = dibujo.layers.get(entidad.dxf.layer)
    if entidad.dxf.get('invisible', 0) or capa.is_off() or capa.is_frozen():
        raise ValueError('Designe una cara visible de pared')
    registro, spec, lado, tramo = cara_recta(dibujo, entidad)
    from .exchange import read_model
    from .geom.bands import solve_records
    paredes, pilares, _huecos, _avisos = read_model(dibujo)
    red = solve_records(paredes, pilares)
    obstaculos = []
    for (inferior, superior), franja in red.vertical_networks:
        poligonos = [p for ident, geometria in franja.walls.items()
                     if ident != registro['id'] for p in geometria['pieces']]
        poligonos.extend(franja.columns.values())
        obstaculos.extend((inferior, superior, P.ccw(p)) for p in poligonos)
    return {'documento': documento, 'revision': documento.revision,
            'entidad': entidad, 'registro': deepcopy(registro), 'spec': spec,
            'lado': lado, 'tramo': tramo, 'obstaculos': obstaculos}


def colocar(ctx, guia, valores, punto, separacion=0.0):
    """Una única transformación sirve para previsualizar y confirmar la inserción."""
    documento = require_document(ctx)
    if (documento is not guia['documento'] or documento.revision != guia['revision']
            or not guia['entidad'].is_alive):
        raise ValueError('La referencia ha cambiado; vuelva a designar Cara')
    if (isinstance(separacion, bool) or not math.isfinite(separacion) or separacion < 0):
        raise ValueError('La separación debe ser finita y no negativa')
    datos = muebles_catalogo.validar(valores)
    base = float(datos['base'])
    muro = guia['registro']
    # Una ayuda solo 2D (altura 0) ocupa el plano de su cota: a la cota base del
    # muro es válida; se le da un grosor mínimo para las comprobaciones de altura.
    alto = 2 * TOLERANCIA if datos.get('solo_2d') else datos['height']
    if (base + alto <= muro['base'] + TOLERANCIA
            or base >= muro['base'] + muro['height'] - TOLERANCIA):
        raise ValueError('La cara no atraviesa la altura de la planta y montaje elegidos')
    spec = guia['spec']
    signo = 1 if guia['lado'] == 'hi' else -1
    estacion = spec.local(punto)[0]
    lateral = getattr(spec, guia['lado']) + signo * separacion
    apoyo = spec.point(estacion, lateral)
    angulo = math.atan2(spec.u[1], spec.u[0]) + (math.pi if signo == 1 else 0)
    if datos.get('mirrored'):
        angulo += math.pi
    _ax, ay = ANCLAJES[datos['punto_insercion']]
    # El anclaje elegido se conserva: desplazarlo evita enterrar una trasera
    # cuando se selecciona una esquina anterior en la ficha.
    hacia_fuera = (signo * spec.n[0], signo * spec.n[1])
    posicion = [apoyo[i] + hacia_fuera[i] * (1 - ay) * datos['depth']
                for i in range(2)]
    datos.update(position=posicion, rotation=math.degrees(angulo) % 360)
    huella = muebles.puntos_planta(datos, muebles_catalogo.contorno(datos))
    estaciones = [spec.local(p)[0] for p in huella]
    a, b = guia['tramo']
    if min(estaciones) < a - TOLERANCIA or max(estaciones) > b + TOLERANCIA:
        raise ValueError('El mueble no cabe en este tramo libre de pared; '
                         'elija otra posición o medida')
    for inferior, superior, poligono in guia['obstaculos']:
        if base + alto <= inferior + TOLERANCIA or base >= superior - TOLERANCIA:
            continue
        for pieza in P.triangulate(P.ccw(huella)):
            for obstaculo in P.triangulate(poligono):
                cruce = P.convex_intersection(pieza, obstaculo)
                if cruce and P.area(cruce) > TOLERANCIA ** 2:
                    raise ValueError('El mueble invade otra pared o pilar; revise su posición')
    return datos
