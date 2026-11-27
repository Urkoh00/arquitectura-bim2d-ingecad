# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: asigna secciones de catálogo coherentes en geometría, peso y comprobación.
import math

from . import estructura_catalogo as catalogo
from . import profiles
from .geom import barras
from .geom.soldadura import TOLERANCIA


def contorno(perfil):
    codigo = perfil.get("catalogue_code")
    if not codigo:
        ancho, canto = perfil["width"], perfil["height"]
    else:
        ficha = catalogo.obtener(codigo)
        escala = perfil.get("section_scale", 1.0)
        ancho, canto = ficha["b"] * escala, ficha["h"] * escala
        if ficha["forma"] in ("IPE", "HEB", "UPN"):
            escala = perfil.get("section_scale", 1.0)
            return [
                (x * escala, y * escala)
                for x, y in profiles.outlines(profiles.parse(codigo.replace("-", " ")))[
                    0
                ]
            ]
        if ficha["forma"] != "rect":
            # El catálogo resistente no aporta radios: no se inventa un tubo
            # macizo ni una pared distinta para conseguir su área nominal.
            raise ValueError(
                "La geometría tubular requiere definir sus radios; no se asigna"
            )
    return [
        (-ancho / 2, -canto / 2),
        (ancho / 2, -canto / 2),
        (ancho / 2, canto / 2),
        (-ancho / 2, canto / 2),
    ]


def area(perfil):
    poligono = contorno(perfil)
    return (
        abs(
            math.fsum(
                a[0] * b[1] - b[0] * a[1]
                for a, b in zip(poligono, poligono[1:] + poligono[:1])
            )
        )
        / 2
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
        ficha = catalogo.obtener(perfil["catalogue_code"])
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
    poligono = contorno(perfil)
    anillos = [
        [
            [
                centro[i] + marco["ancho"][i] * x + marco["canto"][i] * y
                for i in range(3)
            ]
            for x, y in poligono
        ]
        for centro in (inicio, final)
    ]
    caras = [(list(reversed(anillos[0])), []), (anillos[1], [])]
    for indice in range(len(poligono)):
        siguiente = (indice + 1) % len(poligono)
        caras.append(
            (
                [
                    anillos[0][indice],
                    anillos[0][siguiente],
                    anillos[1][siguiente],
                    anillos[1][indice],
                ],
                [],
            )
        )
    return caras, area(perfil) * marco["longitud"]
