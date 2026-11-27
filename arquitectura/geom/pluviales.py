# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sólidos de pared para canalones abiertos, tubos huecos y cazoletas.
import math

from . import barras
from . import dominio_cubierta as D
from .soldadura import TOLERANCIA

LADOS = 32


def extruir(inicio, final, perfil):
    marco = barras.base(inicio, final, TOLERANCIA)
    if D.area(perfil) < 0:
        perfil = list(reversed(perfil))
    anillos = [
        [
            [p[i] + x * marco["ancho"][i] + y * marco["canto"][i] for i in range(3)]
            for x, y in perfil
        ]
        for p in (inicio, final)
    ]
    caras = [(list(reversed(anillos[0])), []), (anillos[1], [])]
    for indice in range(len(perfil)):
        siguiente = (indice + 1) % len(perfil)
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
    return caras, abs(D.area(perfil)) * marco["longitud"]


def canalon(inicio, final, medida, pared):
    if medida["seccion"] == "rectangular":
        ancho = medida["ancho_m"] / 2
        calado = medida["calado_m"]
        perfil = [
            (-ancho - pared, pared),
            (-ancho - pared, -calado - pared),
            (ancho + pared, -calado - pared),
            (ancho + pared, pared),
            (ancho, pared),
            (ancho, -calado),
            (-ancho, -calado),
            (-ancho, pared),
        ]
    else:
        # La luz facetada circunscribe el semicírculo nominal, nunca reduce
        # por facetado la sección hidráulica empleada en la tabla.
        radio = medida["diametro_mm"] / 2000 / math.cos(math.pi / LADOS)
        angulos = [math.pi + math.pi * i / (LADOS // 2) for i in range(LADOS // 2 + 1)]
        exterior = [
            ((radio + pared) * math.cos(a), (radio + pared) * math.sin(a))
            for a in angulos
        ]
        interior = [
            (radio * math.cos(a), radio * math.sin(a)) for a in reversed(angulos)
        ]
        perfil = exterior + interior
    return extruir(inicio, final, perfil)


def tubo(punto, suelo, diametro, pared, cazoleta=False):
    altura = 0.12 if cazoleta else punto[2] - suelo
    if altura <= TOLERANCIA:
        raise ValueError("Tubo o cazoleta de altura no positiva")
    inferior = punto[2] - altura
    radio = diametro / 2000 / math.cos(math.pi / LADOS)
    radios = [radio, radio * math.sqrt(1.75) if cazoleta else radio]
    anillos = []
    for z, r in zip((inferior, punto[2]), radios):
        anillos.append(
            [
                [
                    (
                        punto[0] + (r + espesor) * math.cos(2 * math.pi * i / LADOS),
                        punto[1] + (r + espesor) * math.sin(2 * math.pi * i / LADOS),
                        z,
                    )
                    for i in range(LADOS)
                ]
                for espesor in (0.0, pared)
            ]
        )
    caras = []
    for i in range(LADOS):
        j = (i + 1) % LADOS
        bi, bo = anillos[0]
        ti, to = anillos[1]
        caras.extend(
            [
                ([bo[i], bo[j], to[j], to[i]], []),
                ([bi[j], bi[i], ti[i], ti[j]], []),
                ([bo[j], bo[i], bi[i], bi[j]], []),
                ([to[i], to[j], ti[j], ti[i]], []),
            ]
        )
    factor = LADOS * math.sin(2 * math.pi / LADOS) / 2

    def tronco(r1, r2):
        return factor * altura * (r1 * r1 + r1 * r2 + r2 * r2) / 3

    volumen = tronco(radios[0] + pared, radios[1] + pared) - tronco(*radios)
    return caras, volumen
