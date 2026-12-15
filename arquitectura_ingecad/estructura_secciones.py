# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: asigna secciones de catálogo coherentes en geometría, peso y comprobación.
import math

from . import estructura_catalogo as catalogo
from . import profiles
from .geom import barras
from .geom.soldadura import TOLERANCIA


def _rectangulo_redondeado(ancho, canto, radio):
    puntos = []
    # Dieciséis cuerdas por cuadrante mantienen el error de área acotado.
    # Las coordenadas no se usan como identidad ni se redondean.
    for cx, cy, angulo in (
        (ancho / 2 - radio, canto / 2 - radio, 0),
        (-ancho / 2 + radio, canto / 2 - radio, 90),
        (-ancho / 2 + radio, -canto / 2 + radio, 180),
        (ancho / 2 - radio, -canto / 2 + radio, 270),
    ):
        for paso in range(17):
            theta = math.radians(angulo + paso * 90 / 16)
            puntos.append((cx + radio * math.cos(theta), cy + radio * math.sin(theta)))
    return puntos


def anillos(perfil):
    codigo = perfil.get("catalogue_code")
    if not codigo:
        ancho, canto = perfil["width"], perfil["height"]
    else:
        ficha = catalogo.obtener(codigo)
        escala = perfil.get("section_scale", 1.0)
        ancho, canto = ficha["b"] * escala, ficha["h"] * escala
        if ficha["forma"] in ("IPE", "HEB", "UPN"):
            exterior = [
                (x * escala, y * escala)
                for x, y in profiles.outlines(profiles.parse(codigo.replace("-", " ")))[
                    0
                ]
            ]
            return exterior, []
        if ficha["forma"] in ("SHS", "RHS"):
            espesor = ficha["espesor"] * escala
            exterior = _rectangulo_redondeado(ancho, canto, ficha["r_ext"] * escala)
            interior = _rectangulo_redondeado(
                ancho - 2 * espesor, canto - 2 * espesor, ficha["r_int"] * escala
            )
            return exterior, [list(reversed(interior))]
    return (
        [
            (-ancho / 2, -canto / 2),
            (ancho / 2, -canto / 2),
            (ancho / 2, canto / 2),
            (-ancho / 2, canto / 2),
        ],
        [],
    )


def contorno(perfil):
    return anillos(perfil)[0]


def _area_anillo(poligono):
    return (
        abs(
            math.fsum(
                a[0] * b[1] - b[0] * a[1]
                for a, b in zip(poligono, poligono[1:] + poligono[:1])
            )
        )
        / 2
    )


def area(perfil):
    exterior, huecos = anillos(perfil)
    return _area_anillo(exterior) - math.fsum(_area_anillo(hueco) for hueco in huecos)


def perimetro(perfil):
    exterior, huecos = anillos(perfil)
    return math.fsum(
        math.dist(a, b)
        for anillo in (exterior, *huecos)
        for a, b in zip(anillo, anillo[1:] + anillo[:1])
    )


def asignar(codigo):
    ficha = catalogo.obtener(codigo)
    perfil = {
        "catalogue_code": codigo,
        "resistance_class": ficha["clase"],
        "width": ficha["b"],
        "height": ficha["h"],
        "material": ficha["material"],
    }
    # Esta densidad equivalente hace coincidir la masa lineal nominal y el
    # volumen de la malla de radios facetados; no sustituye la del material.
    perfil["density"] = ficha["peso"] / area(perfil)
    return perfil


def propiedades(perfil):
    if perfil.get("catalogue_code"):
        ficha = dict(catalogo.obtener(perfil["catalogue_code"]))      # nunca se altera el catálogo
        escala = catalogo.numero(perfil.get("section_scale", 1.0), "Escala de sección")
        if (
            perfil["material"] != ficha["material"]
            or abs(perfil["width"] - ficha["b"] * escala) > TOLERANCIA
            or abs(perfil["height"] - ficha["h"] * escala) > TOLERANCIA
        ):
            raise ValueError("La sección no coincide con su designación de catálogo")
        if escala != 1.0:
            ficha["code"] += f" (escala {escala!r}; a medida)"
            for clave, potencia in (
                ("b", 1),
                ("h", 1),
                ("area", 2),
                ("peso", 2),
                ("Iy", 4),
                ("Wy", 3),
            ):
                ficha[clave] *= escala**potencia
            for clave in ("espesor", "r_ext", "r_int"):
                if clave in ficha:
                    ficha[clave] *= escala
        return ficha
    return catalogo.rectangular(
        perfil["width"],
        perfil["height"],
        perfil.get("resistance_class"),
        perfil["density"],
    )


def masa_lineal(perfil):
    if perfil.get("catalogue_code"):
        return (
            catalogo.obtener(perfil["catalogue_code"])["peso"]
            * perfil.get("section_scale", 1.0) ** 2
        )
    return perfil["width"] * perfil["height"] * perfil["density"]


def solido(inicio, final, perfil):
    if not perfil.get("catalogue_code"):
        return barras.solido(
            inicio, final, perfil["width"], perfil["height"], TOLERANCIA
        )
    marco = barras.base(inicio, final, TOLERANCIA)
    exterior, huecos = anillos(perfil)
    extremos = []
    for centro in (inicio, final):
        extremos.append(
            [
                [
                    [
                        centro[i] + marco["ancho"][i] * x + marco["canto"][i] * y
                        for i in range(3)
                    ]
                    for x, y in poligono
                ]
                for poligono in (exterior, *huecos)
            ]
        )
    caras = [
        (
            list(reversed(extremos[0][0])),
            [list(reversed(hueco)) for hueco in extremos[0][1:]],
        ),
        (extremos[1][0], extremos[1][1:]),
    ]
    for inicial, final in zip(extremos[0], extremos[1]):
        for indice in range(len(inicial)):
            siguiente = (indice + 1) % len(inicial)
            caras.append(
                (
                    [
                        inicial[indice],
                        inicial[siguiente],
                        final[siguiente],
                        final[indice],
                    ],
                    [],
                )
            )
    return caras, area(perfil) * marco["longitud"]
