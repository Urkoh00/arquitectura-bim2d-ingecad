# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: franjas y recorte del forro de pilar a partir de datos ya resueltos.
from . import polygon as poligonos
from .secciones_pilar import column_geometry

def en_altura(datos, elevacion):
    """Una sección de pilar; las franjas se consultan sin alterar el registro."""
    salida = dict(datos)
    for franja in datos.get('insulation_bands', []):
        if franja['base'] <= elevacion < franja['base'] + franja['height']:
            salida.update({campo: franja[campo] for campo in (
                'insulation_resolved_thickness', 'insulation_resolved_material')})
            salida['cover_sides'] = dict(franja.get('cover_sides', {}))
            break
    return salida

def _recortar_cara(piezas, muro, exterior):
    """Solo la zona situada más allá de la cara interior puede recibir el forro."""
    medio = muro.hi if exterior == 'derecha' else muro.lo
    if not muro.curved:
        direccion = muro.u if exterior == 'derecha' else (-muro.u[0], -muro.u[1])
        punto = muro.point(0, medio)
        return [recorte for pieza in piezas
                if (recorte := poligonos.clip_halfplane(pieza, punto, direccion))]
    if not piezas:
        return []
    minimo_x, minimo_y, maximo_x, maximo_y = poligonos.bbox(piezas)
    hacia_centro = [(minimo_x, minimo_y), (maximo_x, minimo_y),
                   (maximo_x, maximo_y), (minimo_x, maximo_y)]
    eje = muro.run(medio, muro.point(0, medio), muro.point(muro.length, medio))
    # Las mismas cuerdas del muro evitan otra aproximación de la curva.
    for inicio, final in zip(eje, eje[1:]):
        direccion = poligonos.mul(poligonos.sub(final, inicio), muro.d)
        hacia_centro = poligonos.clip_halfplane(hacia_centro, inicio, direccion)
        if not hacia_centro:
            break
    exterior_hacia_centro = (exterior == 'izquierda') == (muro.d > 0)
    if exterior_hacia_centro:
        return poligonos.subtract(piezas, hacia_centro) if hacia_centro else piezas
    if not hacia_centro:
        return []
    return [recorte for pieza in piezas
            if (recorte := poligonos.convex_intersection(pieza, hacia_centro))]

def recortar_al_interior(resultado, pilares, muros):
    """Modifica solo el resultado derivado; nunca el núcleo estructural ni el registro."""
    por_id = {muro.id: muro for muro in muros}
    for identificador, pilar in pilares:
        caras = pilar.get('cover_sides', {})
        if not caras or identificador not in resultado.columns:
            continue
        nucleo = column_geometry(pilar['center'], {**pilar, 'cover': 0,
                                 'insulation_resolved_thickness': 0})['footprint']
        libres = poligonos.subtract(poligonos.convex_parts(resultado.columns[identificador]), nucleo)
        for muro_id, exterior in caras.items():
            if exterior is None:
                libres = []
                break
            if muro_id in por_id:
                libres = _recortar_cara(libres, por_id[muro_id], exterior)
        contornos = poligonos.merge(poligonos.convex_parts(nucleo) + libres)
        conectados = [contorno for contorno in contornos
                      if poligonos.point_in_polygon(pilar['center'], contorno[0])]
        # Una banda separada del núcleo por el muro no es un forro del pilar.
        if len(conectados) != 1 or conectados[0][1]:
            raise ValueError(f'Pilar {identificador}: no se obtuvo un recubrimiento interior conectado')
        resultado.columns[identificador] = conectados[0][0]
