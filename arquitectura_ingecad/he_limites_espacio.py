# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: desglosa las caras del modelo de HE sin cambiar sus superficies ni su cálculo.
import math

from . import he_global_modelo as HE
from .geom import polygon as P
from .geom.solids import normal_newell
from .geom.spaces import network_at

AREA_MINIMA = 1e-10
DISTANCIA = 1e-7


def producto(a, b):
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


class PlanoCara:
    """Coordenadas del plano con la orientación exterior de la cara original."""

    def __init__(self, cara):
        self.origen = cara['outer'][0]
        self.normal, _area = normal_newell(cara['outer'])
        nx, ny, nz = self.normal
        if abs(nz) > 1 - DISTANCIA:
            self.u = (1.0, 0.0, 0.0)
            self.v = (0.0, 1.0 if nz > 0 else -1.0, 0.0)
        elif abs(nz) < DISTANCIA:
            self.u = (-ny, nx, 0.0)
            self.v = (0.0, 0.0, 1.0)
        else:
            raise ValueError('Límite térmico inclinado no resuelto: revise el recinto')

    def proyectar(self, punto):
        relativo = tuple(p - o for p, o in zip(punto, self.origen, strict=True))
        return producto(relativo, self.u), producto(relativo, self.v)

    def punto(self, punto):
        return tuple(self.origen[i] + punto[0] * self.u[i] + punto[1] * self.v[i]
                     for i in range(3))

    def cara(self, poligono):
        return {'outer': [self.punto(p) for p in P.ccw(poligono)], 'holes': []}


def _piezas(cara, plano):
    piezas = P.convex_parts(P.ccw([plano.proyectar(p) for p in cara['outer']]))
    for hueco in cara['holes']:
        recorte = P.ccw([plano.proyectar(p) for p in hueco])
        piezas = [trozo for pieza in piezas for trozo in P.convex_difference(pieza, recorte)]
    return piezas


def _cortar(piezas, recorte):
    dentro, fuera = [], []
    recorte = P.ccw(recorte)
    for pieza in piezas:
        corte = P.convex_intersection(pieza, recorte)
        if corte and P.area(corte) > AREA_MINIMA:
            dentro.append(corte)
            fuera.extend(P.convex_difference(pieza, recorte))
        else:
            fuera.append(pieza)
    return dentro, fuera


def _datos(sala, tipo, elemento=None, *, vecino=None, motivo=''):
    contacto = {'interior': 'INTERNAL', 'terreno': 'EXTERNAL_EARTH',
                'suelo_terreno': 'EXTERNAL_EARTH', 'sin_resolver': 'NOTDEFINED'}.get(tipo, 'EXTERNAL')
    return {'recinto': sala['id'], 'elemento': elemento, 'tipo': tipo,
            'contacto': contacto, 'adyacente': vecino,
            'envolvente': tipo not in ('interior', 'sin_resolver'),
            'motivo': motivo or ('Medianera adiabática según HEGLOBAL' if tipo == 'medianera' else '')}


def _anadir(salida, piezas, plano, datos):
    salida.extend({**datos, 'cara': plano.cara(pieza)}
                  for pieza in piezas if P.area(pieza) > AREA_MINIMA)


def _vertical(cara, plano, sala, salas, modelo, tramos, solidos):
    piezas = _piezas(cara, plano)
    salida = []
    # Primero se toman literalmente los tramos que ya cuenta HE, incluidas las testas unidas.
    for tramo in tramos:
        a = (*tramo['a'], sala['base'])
        b = (*tramo['b'], sala['base'])
        if abs(producto(tuple(a[i] - plano.origen[i] for i in range(3)), plano.normal)) > DISTANCIA:
            continue
        if producto((*tramo['normal'], 0.0), plano.normal) < 1 - DISTANCIA:
            continue
        x0, x1 = sorted((plano.proyectar(a)[0], plano.proyectar(b)[0]))
        ys = [p[1] for pieza in piezas for p in pieza]
        if not ys:
            break
        seleccion, piezas = _cortar(piezas, [(x0, min(ys)), (x1, min(ys)),
                                            (x1, max(ys)), (x0, max(ys))])
        _anadir(salida, seleccion, plano, _datos(sala, tramo['tipo'], tramo['muro']))
    # Los tramos interiores se cortan por los mismos cambios de vecindad que usa HE.
    vecinas = [otra for otra in salas if otra is not sala and HE.solapamiento_vertical(sala, otra)]
    marcas = [p for otra in vecinas for p in otra['room']['outer']]
    finales = []
    for pieza in piezas:
        xs = [p[0] for p in pieza]
        ys = [p[1] for p in pieza]
        a = plano.punto((min(xs), min(ys)))[:2]
        b = plano.punto((max(xs), min(ys)))[:2]
        largo = math.dist(a, b)
        cortes = HE.cortar_tramo(a, b, largo, plano.normal[:2], marcas) if largo else []
        for inicio, final in cortes:
            x0, x1 = sorted((plano.proyectar((*inicio, sala['base']))[0],
                             plano.proyectar((*final, sala['base']))[0]))
            seleccion, _resto = _cortar([pieza], [(x0, min(ys)), (x1, min(ys)),
                                                (x1, max(ys)), (x0, max(ys))])
            medio = tuple((inicio[i] + final[i]) / 2 for i in range(2))
            tocados, distancia = HE.atravesar_solidos(medio, plano.normal[:2], solidos)
            elemento = next((ident for clase, ident in tocados if clase == 'muro'), None)
            vecina = None
            if distancia is not None:
                sonda = tuple(medio[i] + plano.normal[i] * (distancia + HE.MARGEN) for i in range(2))
                vecina = next((otra for otra in vecinas if HE.punto_en_sala(sonda, otra)), None)
            tipo = 'interior' if vecina else 'sin_resolver'
            motivo = '' if vecina else 'Cara no incluida en la envolvente por HE; vecindad sin resolver'
            _anadir(finales, seleccion, plano, _datos(
                sala, tipo, elemento, vecino=vecina['id'] if vecina else None, motivo=motivo,
            ))
    salida.extend(finales)
    return _huecos(salida, plano, sala, modelo)


def _huecos(limites, plano, sala, modelo):
    salida = []
    for limite in limites:
        piezas = _piezas(limite['cara'], plano)
        for hueco in modelo['huecos']:
            if hueco.get('wall_id') != limite['elemento'] or hueco.get('type') not in ('door', 'window'):
                continue
            especificacion = modelo['especificaciones'][limite['elemento']]
            if especificacion.curved or hueco.get('curve_mode') == 'curva':
                raise ValueError('IFC energético: límite de carpintería curva todavía no resuelto')
            muro = modelo['muros'][limite['elemento']]
            a = especificacion.point(float(hueco['offset']), 0.0)
            b = especificacion.point(float(hueco['offset']) + float(hueco['width']), 0.0)
            x0, x1 = sorted((plano.proyectar((*a, 0.0))[0], plano.proyectar((*b, 0.0))[0]))
            inferior = float(muro.get('base', 0)) + float(hueco['sill'])
            y0 = plano.proyectar((*a, inferior))[1]
            y1 = y0 + float(hueco['height'])
            seleccion, piezas = _cortar(piezas, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
            datos = {**limite, 'elemento': hueco['id'], 'anfitrion': limite['elemento'],
                     'tipo': 'hueco' if limite['envolvente'] else 'interior'}
            _anadir(salida, seleccion, plano, datos)
        _anadir(salida, piezas, plano, limite)
    return salida


def _horizontal(cara, plano, sala, salas, result, base_minima):
    piezas = _piezas(cara, plano)
    suelo = plano.normal[2] < 0
    if suelo and sala['base'] <= base_minima + HE.TOL_NIVEL:
        salida = []
        _anadir(salida, piezas, plano, _datos(sala, 'suelo_terreno'))
        return salida
    if suelo:
        vecinas = [otra for otra in salas if otra['base'] < sala['base'] - HE.TOL_NIVEL
                   and otra['base'] + otra['altura'] <= sala['base'] + 2 * HE.TOL_NIVEL]
    else:
        vecinas = [otra for otra in salas if otra['base'] >= sala['base'] + sala['altura'] - HE.TOL_NIVEL
                   and otra['base'] <= sala['base'] + sala['altura'] + 3 * HE.TOL_NIVEL]
    cota = cara['outer'][0][2]
    vecinas.sort(key=lambda otra: abs(cota - (otra['base'] + otra['altura'] if suelo else otra['base'])))
    salida = []
    for otra in vecinas:
        for pieza in otra['room']['pieces']:
            recorte = [plano.proyectar((*p, cota)) for p in pieza]
            seleccion, piezas = _cortar(piezas, recorte)
            _anadir(salida, seleccion, plano, _datos(sala, 'interior', vecino=otra['id']))
    cota_sonda = sala['base'] - HE.MARGEN if suelo else sala['base'] + sala['altura'] + HE.MARGEN
    for pieza in HE.huellas_de_solidos(result, cota_sonda):
        seleccion, piezas = _cortar(piezas, [plano.proyectar((*p, cota)) for p in pieza])
        _anadir(salida, seleccion, plano, _datos(
            sala, 'interior', motivo='Encuentro con masa constructiva; sin recinto correspondiente',
        ))
    _anadir(salida, piezas, plano, _datos(sala, 'suelo_aire' if suelo else 'cubierta'))
    return salida


def generar(modelo, result, salas):
    """Caras de aire de los mismos recintos y clasificaciones que mide HEGLOBAL."""
    salida = []
    base_minima = min((sala['base'] for sala in salas), default=None)
    for sala in salas:
        tramos = HE.tramos_de_envolvente(sala, salas, result, modelo['muros'])
        solidos = HE.solidos_de_planta(network_at(result, sala['base'] + 4 * HE.TOLERANCIA))
        for exterior, huecos in sala['envolvente']['faces']:
            cara = {'outer': exterior, 'holes': huecos}
            plano = PlanoCara(cara)
            if abs(plano.normal[2]) < DISTANCIA:
                salida.extend(_vertical(cara, plano, sala, salas, modelo, tramos, solidos))
            else:
                salida.extend(_horizontal(cara, plano, sala, salas, result, base_minima))
    return salida
