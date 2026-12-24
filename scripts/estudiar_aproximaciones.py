# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: compara las aproximaciones actuales con casos analíticos sin cambiar los motores normativos.
"""Ejecutar desde la raíz: python -m scripts.estudiar_aproximaciones."""
import json
import math

from arquitectura_ingecad import he_global_modelo, rayo_sua8


def casos_rayo():
    """Prismas de sección conocida; la salida exacta es el primer hueco del rayo."""
    casos = (
        ('espesor no múltiplo del paso', [(0.0, 0.305)], 0.305, 0.0),
        ('dos capas contiguas', [(0.0, 0.205), (0.205, 0.413)], 0.413, 0.0),
        ('capas solapadas', [(0.0, 0.305), (0.2, 0.413)], 0.413, 0.0),
        ('cara girada 30 grados', [(0.0, 0.305)], 0.305, math.pi / 6),
        ('hueco menor que el paso', [(0.0, 0.205), (0.207, 0.8)], 0.205, 0.0),
        ('lámina menor que la sonda inicial', [(0.0, 0.000003)], 0.000003, 0.0),
        ('salida antes del alcance', [(0.0, 2.999)], 2.999, 0.0),
        ('salida fuera del alcance', [(0.0, 3.2)], None, 0.0),
    )
    salida = []
    for nombre, intervalos, exacto, angulo in casos:
        normal = math.cos(angulo), math.sin(angulo)
        solidos = []
        for numero, (inicio, final) in enumerate(intervalos):
            contorno = [(x * normal[0] - y * normal[1], x * normal[1] + y * normal[0])
                        for x, y in ((inicio, -1), (final, -1), (final, 1), (inicio, 1))]
            caja = (min(x for x, _y in contorno), min(y for _x, y in contorno),
                    max(x for x, _y in contorno), max(y for _x, y in contorno))
            solidos.append((str(numero), contorno, caja))
        tocados, calculado = he_global_modelo._atravesar((0, 0), normal, solidos)
        error = abs(calculado - exacto) if calculado is not None and exacto is not None else None
        salida.append({'caso': nombre, 'exacto_m': exacto, 'calculado_m': calculado,
                       'error_m': error, 'coincide_alcance': (exacto is None) == (calculado is None),
                       'solidos_detectados': tocados})
    return salida


def area_ampliada(contorno, radio):
    """Fórmula de Steiner para un polígono convexo: A + P r + pi r²."""
    lados = list(zip(contorno, contorno[1:] + contorno[:1]))
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in lados)) / 2
    perimetro = sum(math.dist(a, b) for a, b in lados)
    return area + perimetro * radio + math.pi * radio * radio


def casos_captura():
    """Convexos, copias, unión disjunta y coordenadas UTM con área exacta conocida."""
    cuadrado = [(0, 0), (10, 0), (10, 10), (0, 10)]
    triangulo = [(0, 0), (30, 0), (0, 40)]
    girado = [(x * math.cos(0.7) - y * math.sin(0.7),
               x * math.sin(0.7) + y * math.cos(0.7)) for x, y in triangulo]
    lejos = [(x + 100, y) for x, y in cuadrado]
    utm = [(x + 700000, y + 4300000) for x, y in cuadrado]
    estrecho = [(0, 0), (1, 0), (1, 10000), (0, 10000)]
    casos = (
        ('cuadrado', [(cuadrado, 9)], area_ampliada(cuadrado, 9)),
        ('triángulo', [(triangulo, 9)], area_ampliada(triangulo, 9)),
        ('triángulo girado', [(girado, 9)], area_ampliada(girado, 9)),
        ('copias de distinta altura', [(cuadrado, 3), (cuadrado, 9)], area_ampliada(cuadrado, 9)),
        ('dos polígonos disjuntos', [(cuadrado, 9), (lejos, 9)], 2 * area_ampliada(cuadrado, 9)),
        ('coordenadas UTM', [(utm, 9)], area_ampliada(cuadrado, 9)),
        ('relación de aspecto extrema', [(estrecho, 0.1)], area_ampliada(estrecho, 0.1)),
    )
    salida = []
    for nombre, piezas, exacto in casos:
        calculado = rayo_sua8.superficie_de_captura(piezas)
        salida.append({'caso': nombre, 'exacto_m2': exacto, 'calculado_m2': calculado,
                       'error_m2': abs(calculado - exacto),
                       'error_relativo': abs(calculado - exacto) / exacto})
    return salida


def estudiar():
    """Resultado reproducible; los máximos describen estos casos, no todo modelo posible."""
    rayos, captura = casos_rayo(), casos_captura()
    return {'paso_m': he_global_modelo.PASO, 'alcance_m': he_global_modelo.ALCANCE_MAXIMO,
            'franjas': rayo_sua8.LINEAS, 'rayo': rayos, 'captura': captura,
            'maximo_error_m': max(c['error_m'] for c in rayos if c['error_m'] is not None),
            'maximo_error_m2': max(c['error_m2'] for c in captura),
            'maximo_error_relativo_captura': max(c['error_relativo'] for c in captura)}


if __name__ == '__main__':
    print(json.dumps(estudiar(), ensure_ascii=False, indent=2))
