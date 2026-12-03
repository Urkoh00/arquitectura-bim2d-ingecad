# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: puertas y tiradores frontales, con medidas propias, de los muebles de almacenaje.
import math

from .muebles_tipos import ANCLAJES

MAX_MODULOS = 12

TIPOS = frozenset(
    (
        "modulo_bajo",
        "modulo_alto",
        "columna_cocina",
        "isla_cocina",
        "encimera_recta",
        "encimera_l",
        "armario_exento",
        "comoda",
        "mesita",
        "mesita_doble",
        "aparador",
        "vitrina",
        "mueble_tv",
    )
)


APARATOS = frozenset(
    (
        "frigorifico",
        "congelador",
        "lavavajillas",
        "lavadora",
        "secadora",
        "vinoteca",
        "horno",
        "microondas",
        "caldera",
    )
)
TIPOS = TIPOS | APARATOS


def cantidad(datos):
    if "modules" in datos:
        return datos["modules"]
    if (
        datos["furniture_type"] in ("comoda", "mesita", "columna_cocina")
        or datos["furniture_type"] in APARATOS
    ):
        return 1
    return datos.get("modules", max(1, min(MAX_MODULOS, math.ceil(datos["width"] / 0.6))))


def lateral(datos):
    return datos.get(
        "side_modules", max(1, min(MAX_MODULOS, math.ceil(datos["depth"] * 0.7 / 0.6)))
    )


def franja(datos):
    """Dos gruesos físicos y juntas; el tirador no se escala con la hoja."""
    escala = min(datos["width"], datos["depth"], datos["height"])
    return min(0.018, escala * 0.08) * 2 + min(0.0015, escala * 0.01)


def piezas(datos):
    if datos["furniture_type"] not in TIPOS:
        return []
    ancho = datos["width"]
    fondo = datos["depth"]
    alto = datos["height"]
    ancla_x, ancla_y = ANCLAJES[datos["punto_insercion"]]
    espesor = min(0.018, min(ancho, fondo, alto) * 0.08)
    junta = min(0.0005, min(ancho, fondo, alto) * 0.003)
    salida = []
    tipo = datos["furniture_type"]

    def perfil(u0, u1, profundidad0, profundidad1, origen, girado):
        puntos = [
            (u0, profundidad0),
            (u1, profundidad0),
            (u1, profundidad1),
            (u0, profundidad1),
        ]
        if girado:
            puntos = [(origen[0] - v, origen[1] + u) for u, v in puntos]
        else:
            puntos = [(origen[0] + u, origen[1] + v) for u, v in puntos]
        return [(x - ancla_x * ancho, y - ancla_y * fondo) for x, y in puntos]

    def frente(largo, columnas, filas, origen=(0, 0), girado=False):
        margen = 0.035 * largo + junta
        libre = largo - 2 * margen
        altura_libre = 0.93 * alto - 2 * junta
        for fila in range(filas):
            for columna in range(columnas):
                izquierda = margen + columna * libre / columnas + junta
                derecha = margen + (columna + 1) * libre / columnas - junta
                inferior = 0.035 * alto + junta + fila * altura_libre / filas + junta
                superior = (
                    0.035 * alto + junta + (fila + 1) * altura_libre / filas - junta
                )
                indice = len(salida) // 2 + 1
                salida.append(
                    {
                        "nombre": f"Puerta de módulo {indice}",
                        "perfil": perfil(
                            izquierda,
                            derecha,
                            espesor + junta,
                            2 * espesor + junta,
                            origen,
                            girado,
                        ),
                        "huecos": [],
                        "z0": inferior,
                        "z1": superior,
                        "material": "Metal" if tipo in APARATOS else "Madera",
                    }
                )
                longitud = min(0.128, (derecha - izquierda) * 0.45)
                centro = (izquierda + derecha) / 2
                grueso = min(0.012, (superior - inferior) * 0.1)
                proporcion = (
                    0.15 if tipo == "modulo_alto" else 0.8 if filas == 1 else 0.65
                )
                cota = inferior + (superior - inferior) * proporcion
                salida.append(
                    {
                        "nombre": f"Tirador {indice}",
                        "perfil": perfil(
                            centro - longitud / 2,
                            centro + longitud / 2,
                            0,
                            espesor,
                            origen,
                            girado,
                        ),
                        "huecos": [],
                        "z0": cota - grueso / 2,
                        "z1": cota + grueso / 2,
                        "material": "Metal",
                    }
                )

    filas = {"comoda": 3, "mesita": 2, "columna_cocina": 2, "frigorifico": 2}.get(
        tipo, 1
    )
    frente(ancho, cantidad(datos), filas)
    if tipo == "encimera_l":
        frente(fondo * 0.7, lateral(datos), 1, (ancho * 0.25, fondo * 0.3), True)
    return salida
