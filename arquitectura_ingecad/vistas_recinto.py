# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: alzados interiores vinculados al contorno y al volumen reales del recinto.
from copy import deepcopy
import math

from .architectural import metadata
from .geom.soldadura import TOLERANCIA


def espacio(lectura, identidad):
    candidatos = [e for e in lectura['elementos']
                  if e['id'] == identidad and e['ifc_class'] == 'IfcSpace']
    if (len(candidatos) != 1 or identidad not in lectura['fuentes']
            or identidad in lectura.get('fuentes_duplicadas', ())):
        raise ValueError('Recinto inexistente, abierto o con identidad duplicada')
    return candidatos[0]


def _anillos(elemento):
    for exterior, huecos in elemento.get('footprint', []):
        yield exterior
        yield from huecos


def _limpiar(anillo):
    puntos = [tuple(p[:2]) for p in anillo]
    if len(puntos) > 1 and math.dist(puntos[0], puntos[-1]) <= TOLERANCIA:
        puntos.pop()
    cambio = True
    while cambio and len(puntos) > 3:
        cambio = False
        for i, b in enumerate(puntos):
            a, c = puntos[i - 1], puntos[(i + 1) % len(puntos)]
            largo = math.dist(a, c)
            if largo <= TOLERANCIA:
                continue
            distancia = abs((b[0] - a[0]) * (c[1] - a[1])
                            - (b[1] - a[1]) * (c[0] - a[0])) / largo
            producto = sum((b[j] - a[j]) * (c[j] - b[j]) for j in (0, 1))
            if distancia <= TOLERANCIA and producto >= 0:
                puntos.pop(i)
                cambio = True
                break
    return puntos


def tramos(lectura, identidad):
    """Cada lado real puede elegirse; una curva no se convierte en un desarrollo supuesto."""
    from .geom.junctions import walls_from_records

    recinto = espacio(lectura, identidad)
    cotas = [p[2] for cara in recinto['faces'] for p in cara['outer']]
    paredes = set()
    for elemento in lectura['elementos']:
        if elemento['ifc_class'] != 'IfcWall':
            continue
        alturas = [p[2] for cara in elemento['faces'] for p in cara['outer']]
        if alturas and min(alturas) < max(cotas) - TOLERANCIA and max(alturas) > min(cotas) + TOLERANCIA:
            paredes.add(elemento['id'])
    registros = [(i, m) for i, m in lectura['fuentes'].items()
                 if m.get('kind') == 'wall' and i in paredes]
    if paredes.intersection(lectura.get('fuentes_duplicadas', ())):
        raise ValueError('Hay muros con identidad duplicada; revise las copias antes de crear alzados')
    muros = walls_from_records(registros)
    resultado = []
    for numero_anillo, anillo in enumerate(_anillos(recinto)):
        puntos = _limpiar(anillo)
        for i, a in enumerate(puntos):
            b = puntos[(i + 1) % len(puntos)]
            if math.dist(a, b) <= TOLERANCIA:
                raise ValueError('El recinto contiene un tramo degenerado')
            referencias = []
            curva = False
            for muro in muros:
                if muro.curved:
                    # Las caras facetadas pertenecen a una curva, no a paredes
                    # rectas independientes. Se ofrecen como no disponibles.
                    from .geom.curves import arcs_in
                    circulos = {muro.id: [(muro.c, muro.r - muro.d * offset)
                                          for offset in (muro.lo, muro.hi)]}
                    if any(pieza[0] == 'arc' for pieza in arcs_in([(a, b, [muro.id])], circulos)):
                        curva = True
                    continue
                locales = [muro.local(p) for p in (a, b)]
                for lado in ('lo', 'hi'):
                    if all(abs(p[1] - getattr(muro, lado)) <= TOLERANCIA for p in locales):
                        minimo, maximo = sorted(p[0] for p in locales)
                        if maximo > TOLERANCIA and minimo < muro.length - TOLERANCIA:
                            referencias.append({'wall_id': muro.id, 'side': lado,
                                                'posicion': (minimo + maximo) / 2})
            vinculo = {'space_id': identidad, 'anillo': numero_anillo}
            if len(referencias) == 1:
                vinculo.update(referencias[0])
            else:
                # Un borde libre o de pilar conserva su geometría explícita.
                # Si cambia, se pide redefinirlo; nunca se elige el más cercano.
                vinculo['borde'] = [list(a), list(b)]
                vinculo['wall_ids'] = sorted({referencia['wall_id'] for referencia in referencias})
            resultado.append({'a': list(a), 'b': list(b), 'longitud': math.dist(a, b),
                              'vinculo': vinculo, 'disponible': not curva,
                              'motivo': 'Cara curva: utilice ALZADOARQ por línea' if curva else ''})
    for tramo in resultado:
        vinculo = tramo['vinculo']
        if 'wall_id' not in vinculo:
            continue
        hermanos = sorted((t for t in resultado
                           if t['vinculo'].get('wall_id') == vinculo['wall_id']
                           and t['vinculo'].get('side') == vinculo['side']
                           and t['vinculo']['anillo'] == vinculo['anillo']),
                          key=lambda t: t['vinculo']['posicion'])
        vinculo['parte'] = hermanos.index(tramo)
        vinculo['partes'] = len(hermanos)
    for tramo in resultado:
        tramo['vinculo'].pop('posicion', None)
    return resultado


def resolver(dibujo, datos, lectura=None):
    from .vistas_estado import contexto

    lectura = contexto(dibujo) if lectura is None else lectura
    guia = datos['guia_recinto']
    if not isinstance(guia, dict) or not isinstance(guia.get('space_id'), str):
        raise ValueError('Referencia de recinto no válida')
    distancia = guia.get('distancia')
    if (isinstance(distancia, bool) or not isinstance(distancia, (int, float))
            or not math.isfinite(distancia) or distancia <= TOLERANCIA):
        raise ValueError('La distancia del observador debe ser positiva y finita')
    candidatos = tramos(lectura, guia['space_id'])
    if 'wall_id' in guia:
        candidatos = [t for t in candidatos
                      if all(t['vinculo'].get(k) == guia.get(k)
                             for k in ('wall_id', 'side', 'anillo', 'parte', 'partes'))]
    else:
        borde = guia.get('borde')
        if not isinstance(borde, list) or len(borde) != 2:
            raise ValueError('El borde del recinto no está definido')
        candidatos = [t for t in candidatos if all(math.dist(a, b) <= TOLERANCIA
                      for a, b in zip((t['a'], t['b']), borde))]
    if len(candidatos) != 1 or not candidatos[0]['disponible']:
        raise ValueError('El contorno del recinto ha cambiado; redefina este alzado interior')
    tramo = candidatos[0]
    # Los anillos de aire tienen su interior a la izquierda. Desde el interior,
    # invertir el lado conserva la derecha de la imagen del observador.
    a, b = tramo['a'], tramo['b']
    largo = tramo['longitud']
    interior = (-(b[1] - a[1]) / largo, (b[0] - a[0]) / largo)
    p = [b[i] + interior[i] * distancia for i in (0, 1)]
    q = [a[i] + interior[i] * distancia for i in (0, 1)]
    recinto = espacio(lectura, guia['space_id'])
    cotas = [punto[2] for cara in recinto['faces'] for punto in cara['outer']]
    propietarios = [guia['wall_id']] if guia.get('wall_id') else guia.get('wall_ids', [])
    espesor = max((lectura['fuentes'][i]['thickness'] for i in propietarios
                   if i in lectura['fuentes']), default=.5)
    nuevos = deepcopy(datos)
    nuevos.update(p=p, q=q, lado=[(a[i] + b[i]) / 2 for i in (0, 1)],
                  profundidad=distancia + espesor, recorte_cercano=0.0,
                  cota_minima=min(cotas), cota_maxima=max(cotas))
    return nuevos


def _poligonos(caras, transformar):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    poligonos = []
    for cara in caras:
        exterior = cara['outer'] if isinstance(cara, dict) else cara[0]
        huecos = cara.get('holes', []) if isinstance(cara, dict) else cara[1]
        anillo = transformar(exterior)
        interiores = [transformar(h) for h in huecos]
        if len(anillo) < 3:
            continue
        poligono = Polygon(anillo, [h for h in interiores if len(h) >= 3])
        if poligono.area > TOLERANCIA ** 2:
            if not poligono.is_valid:
                raise ValueError('La proyección del recinto contiene una cara no válida')
            poligonos.append(poligono)
    return unary_union(poligonos)


def seleccionar(elementos, guia):
    """No deja que una pared de otro recinto tape el paramento interior elegido."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    recinto = next(e for e in elementos if e['id'] == guia['space_id'])
    planta = unary_union([Polygon(exterior, huecos) for exterior, huecos in recinto['footprint']])
    resultado = [recinto]
    propietarios = set(guia.get('wall_ids', []))
    if guia.get('wall_id'):
        propietarios.add(guia['wall_id'])
    for elemento in elementos:
        if elemento is recinto or elemento['ifc_class'] == 'IfcSpace':
            continue
        if elemento['id'] in propietarios or elemento.get('host') in propietarios:
            resultado.append(elemento)
            continue
        proyeccion = _poligonos(elemento['faces'], lambda anillo: [p[:2] for p in anillo])
        interseccion = proyeccion.intersection(planta)
        if elemento['ifc_class'] == 'IfcWall':
            incluir = interseccion.area > TOLERANCIA ** 2
        else:
            incluir = proyeccion.distance(planta) <= TOLERANCIA
        if incluir:
            resultado.append(elemento)
    return resultado


def proyectar(elementos, camara):
    """Recorta contra la pared de aire real, también bajo un techo inclinado."""
    from shapely.geometry import LineString
    from .geom import vistas

    guia = camara.recinto
    recinto = next(e for e in elementos if e['id'] == guia['space_id'])
    distancia = guia['distancia']

    def pared(anillo):
        locales = [camara.local(p) for p in anillo]
        for eje, valor, signo in [(2, distancia - TOLERANCIA, 1),
                                  (2, distancia + TOLERANCIA, -1), *camara.planos()]:
            locales = vistas._recortar(locales, eje, valor, signo)
        return [(p[0], p[1]) for p in locales]

    mascara = _poligonos(recinto['faces'], pared)
    if mascara.is_empty:
        raise ValueError('No se encuentra la cara interior del recinto para este alzado')
    resultado = vistas.vista(elementos, camara)
    lineas = []
    for a, b, identidad in resultado['vistos']:
        recorte = LineString([a, b]).intersection(mascara)
        piezas = [recorte] if recorte.geom_type == 'LineString' else getattr(recorte, 'geoms', [])
        for pieza in piezas:
            if pieza.geom_type == 'LineString' and pieza.length > TOLERANCIA:
                puntos = list(pieza.coords)
                lineas.extend((puntos[i], puntos[i + 1], identidad) for i in range(len(puntos) - 1))
    resultado['vistos'] = lineas
    if guia.get('wall_id') or guia.get('wall_ids'):
        # El borde del volumen de aire es la referencia real de suelo y techo,
        # aunque la pared continúe por encima. No se convierte en otra pared.
        anillos = [mascara.exterior, *mascara.interiors] if mascara.geom_type == 'Polygon' else [
            anillo for poligono in mascara.geoms for anillo in (poligono.exterior, *poligono.interiors)]
        for anillo in anillos:
            puntos = list(anillo.coords)
            lineas.extend((a, b, recinto['id']) for a, b in zip(puntos, puntos[1:])
                          if math.dist(a, b) > TOLERANCIA)
        resultado['vistos'] = vistas._sin_duplicados(lineas)
    resultado['cotas'] = (mascara.bounds[1], mascara.bounds[3])
    return resultado


def preparar(contexto, entidad, insercion, indices=None, distancia=1.5, separacion=2.0):
    from .compat import require_document
    from .linea_campos import numero
    from .vistas_arq import VistaArq, vistas
    from .vistas_edicion import punto
    from .vistas_estado import contexto as leer

    dibujo = require_document(contexto).doc
    from .unidades_exportacion import exigir_metros
    exigir_metros(dibujo, 'ALZADOSRECINTO')
    registro = metadata(entidad) or {}
    if (not entidad.is_alive or entidad.doc is not dibujo
            or entidad.dxf.owner != dibujo.modelspace().block_record_handle
            or registro.get('kind') != 'space'):
        raise ValueError('Designe un recinto del dibujo activo')
    lectura = leer(dibujo)
    lista = tramos(lectura, registro['id'])
    indices = list(range(len(lista))) if indices is None else list(indices)
    if not indices or len(set(indices)) != len(indices):
        raise ValueError('Seleccione al menos un tramo, sin repetirlo')
    if any(type(i) is not int or i < 0 or i >= len(lista) for i in indices):
        raise ValueError('La selección de tramos no es válida')
    distancia = numero(distancia)
    separacion = numero(separacion)
    if distancia <= TOLERANCIA or separacion < 2.0:
        raise ValueError('Distancia positiva y separación mínima de 2 m entre dibujos')
    x, y = punto(insercion, 'Inserción de los alzados')
    usados = {m['nombre'] for _e, m in vistas(dibujo)}
    cambios = []
    for indice in indices:
        tramo = lista[indice]
        if not tramo['disponible']:
            raise ValueError(tramo['motivo'])
        nombre_base = f"{registro.get('name') or 'Recinto'} · {indice + 1}"
        nombre = nombre_base
        sufijo = 2
        while nombre in usados:
            nombre = nombre_base + f' ({sufijo})'
            sufijo += 1
        usados.add(nombre)
        datos = {'tipo': 'alzado', 'nombre': nombre, 'insert': [x, y],
                 'guia_recinto': {**tramo['vinculo'], 'distancia': distancia}}
        datos = resolver(dibujo, datos, lectura)
        cambios.append(VistaArq(datos))
        x += tramo['longitud'] + separacion
    return cambios


def generar(contexto, entidad, insercion, **opciones):
    from .transactions import SafeArchitecturalCommand

    cambios = preparar(contexto, entidad, insercion, **opciones)
    contexto.execute(SafeArchitecturalCommand('ARQ alzados interiores de recinto', cambios))
    return cambios
