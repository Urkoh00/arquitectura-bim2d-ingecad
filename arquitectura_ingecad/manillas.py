# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: define una manilla en L mediante sus ejes y dos cuerpos sin solapamiento.

BRAZO_LARGO = 0.12
BRAZO_CORTO = 0.05
GRUESO = 0.012


def piezas(hoja, bisagra, altura, *, nombre, material, ambas, lado, separacion, vertical=False):
    """Las longitudes se miden entre extremos del eje de la L; no se encogen."""
    from .geom.soldadura import TOLERANCIA

    inicio_hoja, fin_hoja, cara0, cara1, inferior, superior = hoja
    ancho = fin_hoja - inicio_hoja
    radio = GRUESO / 2
    if not vertical and ancho < BRAZO_LARGO + GRUESO - TOLERANCIA:
        raise ValueError('No cabe una manilla de 12 cm en el ancho libre de la hoja')
    if vertical and (altura - BRAZO_LARGO - radio < inferior - TOLERANCIA
                     or altura + radio > superior + TOLERANCIA):
        raise ValueError('No cabe la manilla vertical de 12 cm dentro de la hoja')
    margen = min(0.06, ancho / 2) if vertical else min(0.06, (ancho - BRAZO_LARGO) / 2)
    cierre = fin_hoja - margen if bisagra == 0 else inicio_hoja + margen
    inicio = cierre - BRAZO_LARGO if bisagra == 0 else cierre + BRAZO_LARGO
    minimo = min(inicio, cierre) - radio
    maximo = max(inicio, cierre) + radio
    semialtura = min(radio, (altura - inferior) / 2, (superior - altura) / 2)
    if semialtura <= 0:
        raise ValueError('La manilla queda fuera de la hoja')
    caras = [(cara0 - separacion, -1), (cara1 + separacion, 1)]
    if not ambas:
        # ``lado`` es el lado hacia el que abre la hoja (el interior del recinto
        # en una ventana): la manilla queda en esa cara, nunca hacia el hueco exterior.
        caras = [caras[1] if lado > 0 else caras[0]]
    resultado = []
    for cercana, signo in caras:
        alejada = cercana + signo * BRAZO_CORTO
        fondo0, fondo1 = alejada - radio, alejada + radio
        vastago0, vastago1 = sorted((cercana, alejada - signo * radio))
        cota0, cota1 = altura - semialtura, altura + semialtura
        cajas = [(minimo, maximo, fondo0, fondo1, cota0, cota1),
                 (cierre - radio, cierre + radio, vastago0, vastago1, cota0, cota1)]
        eje3 = ((inicio, alejada, altura), (cierre, alejada, altura),
                (cierre, cercana, altura))
        if vertical:
            minimo, maximo = cierre - radio, cierre + radio
            cota0, cota1 = altura - BRAZO_LARGO - radio, altura + radio
            cajas = [(minimo, maximo, fondo0, fondo1, cota0, cota1),
                     (minimo, maximo, vastago0, vastago1, altura - radio, altura + radio)]
            eje3 = ((cierre, alejada, altura - BRAZO_LARGO),
                    (cierre, alejada, altura), (cierre, cercana, altura))
        resultado.append({
            'name': nombre, 'role': 'handle', 'material': material,
            'axis': tuple((s, fondo) for s, fondo, _z in eje3),
            'axis3': eje3,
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
            proyeccion = []
            for s, fondo in dict.fromkeys(pieza['axis']):
                actual = punto(s, fondo)
                if not proyeccion or actual != proyeccion[-1]:
                    proyeccion.append(actual)
            if len(proyeccion) >= 2:
                resultado.append(('poly', proyeccion, False))
    return resultado


def tiradores(hoja, bisagra, altura, *, nombre, material, ambas, lado, separacion,
              horizontal=False):
    """Barra con dos apoyos; armarios y altillos no reciben una palanca en L."""
    from .geom.soldadura import TOLERANCIA
    a, b, cara0, cara1, inferior, superior = hoja
    radio = GRUESO / 2
    cierre = b - min(.06, (b - a) / 2) if bisagra == 0 else a + min(.06, (b - a) / 2)
    largo = BRAZO_LARGO
    if horizontal:
        inicio = cierre - largo if bisagra == 0 else cierre + largo
        if min(inicio, cierre) - radio < a or max(inicio, cierre) + radio > b:
            raise ValueError('No cabe el tirador horizontal en la hoja')
        puntos = [(inicio, altura), (cierre, altura)]
    else:
        if (altura - largo / 2 - radio < inferior - TOLERANCIA
                or altura + largo / 2 + radio > superior + TOLERANCIA):
            altura = (inferior + superior) / 2
        if superior - inferior < largo + GRUESO - TOLERANCIA:
            raise ValueError('No cabe el tirador vertical en la hoja')
        puntos = [(cierre, altura - largo / 2), (cierre, altura + largo / 2)]
    cercana = cara0 - separacion if lado > 0 else cara1 + separacion
    signo = -1 if lado > 0 else 1
    alejada = cercana + signo * .03
    fondo0, fondo1 = alejada - radio, alejada + radio
    s0, s1 = sorted(p[0] for p in puntos)
    z0, z1 = sorted(p[1] for p in puntos)
    cajas = [(s0 - radio, s1 + radio, fondo0, fondo1, z0 - radio, z1 + radio)]
    for s, z in puntos:
        p, q = sorted((cercana, alejada - signo * radio))
        cajas.append((s - radio, s + radio, p, q, z - radio, z + radio))
    eje3 = ((puntos[0][0], cercana, puntos[0][1]),
            (puntos[0][0], alejada, puntos[0][1]),
            (puntos[1][0], alejada, puntos[1][1]),
            (puntos[1][0], cercana, puntos[1][1]))
    return [{'name': nombre, 'role': 'handle', 'material': material,
             'hardware_kind': 'tirador', 'axis3': eje3,
             'axis': tuple((s, fondo) for s, fondo, _z in eje3), 'boxes': cajas,
             'box': (s0 - radio, s1 + radio, min(cercana, fondo0), max(cercana, fondo1),
                     z0 - radio, z1 + radio)}]


def solido(cajas, punto):
    """Une en coordenadas del herraje y solo después lo coloca en el edificio.

    Transformar primero cada caja deja caras casi coplanares distintas en UTM.
    La unión local conserva las incidencias, incluso en la palanca vertical.
    """
    from .geom import solids as S
    celdas = [([(a, p), (b, p), (b, q), (a, q)], (z0, z1))
              for a, b, p, q, z0, z1 in cajas]
    locales = S.boundary(celdas)

    def transformar(lazo):
        return [(*punto(s, fondo), z) for s, fondo, z in lazo]

    return [(transformar(exterior), [transformar(patio) for patio in patios])
            for exterior, patios in locales]
