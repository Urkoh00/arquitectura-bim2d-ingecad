# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba el dibujo derivado por tolerancia, separado del modelo y de las notas del usuario.
import math

from .architectural import metadata
from .geom.soldadura import TOLERANCIA


def es_papel(datos):
    papel = datos.get('role', '')
    return (datos.get('kind') == 'arq_view_detail'
            and isinstance(papel, str) and papel != 'marca' and not papel.startswith('guia'))


def forma(entidad, origen):
    """Coordenadas relativas: mover el grupo de papel no cambia su validez."""
    def punto(valor):
        return [float(valor[0]) - origen[0], float(valor[1]) - origen[1],
                float(valor[2]) if len(valor) > 2 else 0.0]

    tipo = entidad.dxftype()
    datos = {'tipo': tipo}
    if tipo == 'LINE':
        datos['points'] = [punto(entidad.dxf.start), punto(entidad.dxf.end)]
    elif tipo == 'LWPOLYLINE':
        datos.update(points=[punto(p) for p in entidad.vertices_in_wcs()],
                     cerrado=bool(entidad.closed), bulges=list(entidad.get_points('b')))
    elif tipo == 'HATCH':
        anillos = []
        for camino in entidad.paths:
            if not hasattr(camino, 'vertices'):
                raise ValueError('El relleno derivado debe conservar sus contornos poligonales')
            anillos.append({'points': [punto(v[:2]) for v in camino.vertices],
                            'bulges': [v[2] for v in camino.vertices], 'cerrado': bool(camino.is_closed)})
        datos.update(anillos=anillos, elevation=list(entidad.dxf.elevation),
                     normal=list(entidad.dxf.extrusion))
    elif tipo == 'TEXT':
        datos.update(insert=punto(entidad.dxf.insert), text=entidad.dxf.text,
                     height=entidad.dxf.height, rotation=entidad.dxf.rotation,
                     width=entidad.dxf.width, halign=entidad.dxf.halign, valign=entidad.dxf.valign)
        # MOVE puede añadir align_point a un texto izquierdo sin justificar.
        # Ese atributo no interviene en su dibujo; solo cuenta cuando se utiliza.
        if entidad.dxf.halign or entidad.dxf.valign:
            datos['align_point'] = punto(entidad.dxf.align_point)
    else:
        raise ValueError('Tipo inesperado en el trazado derivado: ' + tipo)
    return datos


def equivalentes(actual, esperado):
    """No cuantiza ni redondea coordenadas para comparar geometría."""
    if isinstance(actual, bool) or isinstance(esperado, bool):
        return type(actual) is type(esperado) and actual == esperado
    if isinstance(actual, (float, int)) and isinstance(esperado, (float, int)):
        return math.isfinite(actual) and math.isfinite(esperado) and abs(actual - esperado) <= TOLERANCIA
    if isinstance(actual, dict) and isinstance(esperado, dict):
        return actual.keys() == esperado.keys() and all(equivalentes(actual[k], esperado[k]) for k in actual)
    if isinstance(actual, (tuple, list)) and isinstance(esperado, (tuple, list)):
        return len(actual) == len(esperado) and all(equivalentes(a, b) for a, b in zip(actual, esperado))
    return actual == esperado


def comprobar(dibujo, datos, lectura=None):
    identidad = datos['id']
    anclas = []
    piezas = []
    if lectura is not None and 'trazados' in lectura:
        trazado = lectura['trazados'].get(identidad, {'anclas': [], 'piezas': []})
        anclas = trazado['anclas']
        piezas = trazado['piezas']
    else:
        for entidad in dibujo.modelspace():
            registro = metadata(entidad) or {}
            if registro.get('kind') == 'arq_view' and registro.get('id') == identidad:
                anclas.append(entidad)
            elif registro.get('view_id') == identidad and es_papel(registro):
                piezas.append((entidad, registro))
    if len(anclas) != 1:
        return 'El trazado no tiene una única ancla de vista; revise las copias'
    esperadas = datos.get('drawing_handles')
    if (not isinstance(esperadas, list) or len(esperadas) != len(piezas)
            or set(esperadas) != {e.dxf.handle for e, _m in piezas}):
        return 'El trazado derivado tiene piezas añadidas o ausentes; Actualizar lo reconstruye'
    origen = anclas[0].dxf.location
    for entidad, registro in piezas:
        if not equivalentes(forma(entidad, origen), registro.get('forma_generada')):
            return (f'El trazado derivado se ha modificado ({entidad.dxftype()} {entidad.dxf.handle}); '
                    'Actualizar lo reconstruye y conserva las notas independientes')
    return ''
