# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la leyenda separa muestras, encabezados y textos largos para que se puedan leer.
from tests.aceptacion_planos2d import cargar_perfil, modulo

SPEC = cargar_perfil()


def test_el_encabezado_capa_pertenece_a_su_columna():
    alto = 0.2
    datos = {'capas': [{'capa': 'ARQ-MUROS', 'descripcion': 'Muros', 'color': 8}]}
    _, _, textos = modulo('leyenda_cad').layout_leyenda(datos, (0, 0), alto)
    encabezado = next(posicion for texto, posicion, *_ in textos if texto == 'Capa')
    assert encabezado[0] >= 1.8 * alto


def test_los_textos_largos_tienen_aire_antes_de_la_clase():
    alto = 0.2
    nombre = 'Montante 90 + lana mineral'
    datos = {'materiales': [{'nombre': nombre, 'clase': 'Sin clasificar'}]}
    _, _, textos = modulo('leyenda_cad').layout_leyenda(datos, (0, 0), alto)
    posicion = next(p for texto, p, *_ in textos if texto == nombre)
    clase = next(p for texto, p, *_ in textos if texto == 'Sin clasificar')
    # Comprobación de espacio tipográfico, no una medida del elemento constructivo.
    assert clase[0] - posicion[0] > len(nombre) * alto * 0.85
