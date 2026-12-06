# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: define una manilla en L mediante sus ejes y dos cuerpos sin solapamiento.

BRAZO_LARGO = 0.12
BRAZO_CORTO = 0.05
GRUESO = 0.012


def piezas(hoja, bisagra, altura, *, nombre, material, ambas, lado, separacion):
    """Las longitudes se miden entre extremos del eje de la L; no se encogen."""
    from .geom.soldadura import TOLERANCIA

    inicio_hoja, fin_hoja, cara0, cara1, inferior, superior = hoja
    ancho = fin_hoja - inicio_hoja
    radio = GRUESO / 2
    if ancho < BRAZO_LARGO + GRUESO - TOLERANCIA:
        raise ValueError('No cabe una manilla de 12 cm en el ancho libre de la hoja')
    margen = min(0.06, (ancho - BRAZO_LARGO) / 2)
    cierre = fin_hoja - margen if bisagra == 0 else inicio_hoja + margen
    inicio = cierre - BRAZO_LARGO if bisagra == 0 else cierre + BRAZO_LARGO
    minimo = min(inicio, cierre) - radio
    maximo = max(inicio, cierre) + radio
    semialtura = min(radio, (altura - inferior) / 2, (superior - altura) / 2)
    if semialtura <= 0:
        raise ValueError('La manilla queda fuera de la hoja')
    caras = [(cara0 - separacion, -1), (cara1 + separacion, 1)]
    if not ambas:
        caras = [caras[0] if lado > 0 else caras[1]]
    resultado = []
    for cercana, signo in caras:
        alejada = cercana + signo * BRAZO_CORTO
        fondo0, fondo1 = alejada - radio, alejada + radio
        vastago0, vastago1 = sorted((cercana, alejada - signo * radio))
        cota0, cota1 = altura - semialtura, altura + semialtura
        cajas = [(minimo, maximo, fondo0, fondo1, cota0, cota1),
                 (cierre - radio, cierre + radio, vastago0, vastago1, cota0, cota1)]
        resultado.append({
            'name': nombre, 'role': 'handle', 'material': material,
            'axis': ((inicio, alejada), (cierre, alejada), (cierre, cercana)),
            'boxes': cajas,
            'box': (minimo, maximo, min(fondo0, vastago0), max(fondo1, vastago1), cota0, cota1),
        })
    return resultado



def simbolos(piezas, punto):
    """Una sola proyección por eje: dos alturas iguales en planta no duplican líneas."""
    vistos = set()
    resultado = []
    for pieza in piezas:
        if pieza['role'] == 'handle' and pieza['axis'] not in vistos:
            vistos.add(pieza['axis'])
            resultado.append(('poly', [punto(s, fondo) for s, fondo in pieza['axis']], False))
    return resultado
