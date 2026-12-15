# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: propone repartos de área igual y conserva la aceptación de esa propuesta concreta.
import hashlib
import json
import math

from . import pluviales_hs5 as HS
from .geom.soldadura import TOLERANCIA


def _limites(fila, desde, hasta, cantidad, area):
    from .cubiertas_pluviales import superficie_tramo

    limites = [desde]
    for indice in range(1, cantidad):
        objetivo = area * indice / cantidad
        inferior = limites[-1]
        superior = hasta
        # La captación no es uniforme en aleros triangulares. Se divide su área,
        # nunca su longitud suponiendo que las dos magnitudes son proporcionales.
        for _ in range(60):
            medio = (inferior + superior) / 2
            if superficie_tramo(fila, desde, medio) < objetivo:
                inferior = medio
            else:
                superior = medio
        limites.append((inferior + superior) / 2)
    limites.append(hasta)
    return limites


def planificar(fila, config, cantidad):
    from .cubiertas_pluviales import superficie_tramo

    seccion = 'rectangular' if fila['rol'] == 'medianera' else config['section']
    tramos = []
    repartos = []
    for estacion in range(cantidad):
        desde = estacion / cantidad
        hasta = (estacion + 1) / cantidad
        area = superficie_tramo(fila, desde, hasta)
        numero, diametro, parte = HS.proponer_reparto(
            area, config['intensity'], config['slope_pct'], seccion)
        if numero > 1:
            repartos.append({'reference': fila['reference'], 'station': estacion,
                             'number': numero, 'downspout_mm': diametro,
                             'area_each': parte, 'area': area})
        # Una propuesta desmesurada se puede informar sin reservar millones
        # de piezas ni bloquear la ficha. Permanece pendiente y no es aplicable.
        if len(tramos) + numero > 4096:
            return [], repartos, False
        limites = _limites(fila, desde, hasta, numero, area) if numero > 1 else [desde, hasta]
        for indice in range(numero):
            referencia = {'edge': fila['reference'], 'station': estacion}
            if numero > 1:
                referencia['division'] = indice
            # La superficie asignada es la división analítica exacta. Se verifica
            # contra el recorte, pero no se usa el error de bisección para saltar
            # al DN siguiente o declarar excedida una tabla en su límite exacto.
            tramos.append({'desde': limites[indice], 'hasta': limites[indice + 1],
                           'area': parte,
                           'area_recortada': superficie_tramo(
                               fila, limites[indice], limites[indice + 1]),
                           'reference': referencia})
    if repartos:
        tolerancia_area = TOLERANCIA * max(math.dist(fila['a'], fila['b']), 1.0)
        if abs(math.fsum(t['area_recortada'] for t in tramos) - fila['area']) > tolerancia_area:
            raise ValueError('El reparto no conserva la superficie tributaria')
        if any(abs(t['area'] - t['area_recortada']) > tolerancia_area for t in tramos):
            raise ValueError('No se puede colocar el reparto con áreas iguales')
    return tramos, repartos, True


ESQUEMA = 'arq.reparto-pluviales/v2'
#: diferencia relativa de área admitida entre lo aceptado y lo que resulta ahora
MARGEN = 1e-6


def _firma(planes, config):
    """Lo que se acepta: cuántos bajantes, de qué DN y con cuánta área.

    No guarda coordenadas ni identificadores. Girar, reflejar o copiar una
    cubierta no cambia su reparto y no obliga a aceptarlo otra vez."""
    colectores = []
    for fila, tramos in planes:
        estaciones = {}
        for tramo in tramos:
            estaciones.setdefault(tramo['reference']['station'], []).append(tramo['area'])
        colectores.append({
            'role': fila['rol'], 'length': math.dist(fila['a'], fila['b']), 'area': fila['area'],
            'stations': [{'number': len(areas), 'area_each': areas[0],
                          'downspout_mm': HS.bajante(areas[0], config['intensity'])}
                         for _estacion, areas in sorted(estaciones.items())]})
    return {'schema': ESQUEMA, 'collectors': colectores,
            **{clave: config[clave] for clave in ('intensity', 'slope_pct', 'section', 'max_run')}}


def _cerca(a, b):
    return abs(a - b) <= MARGEN * max(1.0, abs(a), abs(b))


def _mismo_colector(a, b):
    if (a['role'] != b['role'] or len(a['stations']) != len(b['stations'])
            or not _cerca(a['length'], b['length']) or not _cerca(a['area'], b['area'])):
        return False

    def iguales(estaciones):
        return all(x['number'] == y['number'] and x['downspout_mm'] == y['downspout_mm']
                   and _cerca(x['area_each'], y['area_each'])
                   for x, y in zip(a['stations'], estaciones))
    # una simetría puede invertir el sentido en que se recorre el colector
    return iguales(b['stations']) or iguales(b['stations'][::-1])


def aceptado(aprobacion, propuesta):
    """True si ``aprobacion`` corresponde al reparto que resulta ahora."""
    if not aprobacion:
        return False
    if isinstance(aprobacion, str):         # dibujos hasta la 1.49.25
        return aprobacion == propuesta['huella']
    firma = propuesta['firma']
    if any(aprobacion.get(clave) != firma[clave]
           for clave in ('schema', 'intensity', 'slope_pct', 'section', 'max_run')):
        return False
    libres = list(aprobacion['collectors'])
    for colector in firma['collectors']:
        indice = next((i for i, otro in enumerate(libres) if _mismo_colector(otro, colector)), None)
        if indice is None:
            return False
        del libres[indice]
    return not libres


def validar_aceptacion(aprobacion):
    """Comprueba la forma del dato guardado; no si corresponde a la cubierta."""
    if aprobacion is None:
        return
    correcta = False
    if isinstance(aprobacion, str):
        correcta = len(aprobacion) == 64 and all(c in '0123456789abcdef' for c in aprobacion)
    elif isinstance(aprobacion, dict) and aprobacion.get('schema') == ESQUEMA:
        def numero(valor):
            return type(valor) in (int, float) and math.isfinite(valor)
        colectores = aprobacion.get('collectors')
        correcta = isinstance(colectores, list) and all(
            isinstance(c, dict) and isinstance(c.get('role'), str)
            and numero(c.get('length')) and numero(c.get('area')) and isinstance(c.get('stations'), list)
            and all(isinstance(e, dict) and type(e.get('number')) is int
                    and numero(e.get('area_each')) and numero(e.get('downspout_mm')) for e in c['stations'])
            for c in colectores)
    if not correcta:
        raise ValueError('Aceptación del reparto de pluviales no válida')


def conservar_aceptacion(modelo):
    """Pasa una aceptación antigua, aún vigente, al formato que admite giros y copias."""
    config = modelo.get('drainage')
    if config and config.get('enabled') and isinstance(config.get('distribution_approval'), str):
        propuesta = proponer(modelo)
        if propuesta['repartos'] and aceptado(config['distribution_approval'], propuesta):
            config['distribution_approval'] = propuesta['firma']


def preparar(modelo):
    from . import cubiertas as C
    from . import cubiertas_pluviales as P

    config = modelo.get('drainage')
    if not config or not config['enabled']:
        return {'huella': '', 'firma': None, 'repartos': [], 'aplicable': True}, []
    P.validar(config)
    filas = P.tributarias(modelo)
    aristas = C.clasificar_aristas(modelo)
    minimo = HS.minimo_sumideros(math.fsum(f['area'] for f in filas))
    planes = []
    repartos = []
    aplicable = True
    for original in filas:
        fila = P.orientar(original, modelo, aristas)
        cantidad = max(1, math.ceil(math.dist(fila['a'], fila['b']) / config['max_run']),
                       math.ceil(minimo / len(filas)))
        if cantidad > 4096:
            raise ValueError('Demasiados puntos de recogida en un colector')
        tramos, propuestas, cabe = planificar(fila, config, cantidad)
        planes.append((fila, tramos))
        repartos.extend(propuestas)
        aplicable = aplicable and cabe
    # Huella de las versiones hasta la 1.49.25: solo para leer sus aceptaciones.
    datos = {'planes': planes, 'intensity': config['intensity'],
             'slope_pct': config['slope_pct'], 'section': config['section'],
             'max_run': config['max_run']}
    huella = hashlib.sha256(json.dumps(datos, sort_keys=True, allow_nan=False,
                                      separators=(',', ':')).encode()).hexdigest()
    firma = _firma(planes, config) if repartos and aplicable else None
    return {'huella': huella, 'firma': firma, 'repartos': repartos, 'aplicable': aplicable}, planes


def proponer(modelo):
    return preparar(modelo)[0]


def aceptar(modelo):
    propuesta = proponer(modelo)
    if propuesta['repartos'] and not propuesta['aplicable']:
        raise ValueError('Reparto superior a 4096 recogidas por colector; revise el proyecto')
    modelo['drainage']['distribution_approval'] = propuesta['firma'] or propuesta['huella']


def texto(propuesta):
    mensajes = []
    for fila in propuesta['repartos']:
        mensajes.append(f"{fila['number']} bajantes iguales DN {fila['downspout_mm']} mm, "
                        f"{fila['area_each']:.3f} m² por bajante "
                        f"(área servida {fila['area']:.3f} m²)")
    if not propuesta['aplicable']:
        mensajes.append('Supera el límite de 4096 recogidas por colector; no aplicable')
    return '; '.join(mensajes)
