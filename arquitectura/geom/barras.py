# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sección rectangular perpendicular al eje espacial de una barra, con math puro.
# Adaptación de la convención de _ring_frames y del cierre de build_body de
# OpenTrace BIM, OpenTrace_BIM/beam_model.py. Autoría indicada por su README:
# Leandro Lopes (crédito de proyecto del README); se conserva GPL-3.0-or-later.
# Origen fijado en docs/ESTRUCTURA_CUBIERTA_R34.md y el manifiesto de entrega.
# Blob original: 64fecde211b4b4ce18136d0915b34e1b0546293f.
import math


def producto(primero, segundo):
    return math.fsum(a * b for a, b in zip(primero, segundo))


def cruz(primero, segundo):
    return [
        primero[1] * segundo[2] - primero[2] * segundo[1],
        primero[2] * segundo[0] - primero[0] * segundo[2],
        primero[0] * segundo[1] - primero[1] * segundo[0],
    ]


def base(inicio, final, tolerancia):
    """Como el modelo estudiado: ancho horizontal y canto perpendicular al eje."""
    vector = [b - a for a, b in zip(inicio, final)]
    largo = math.hypot(*vector)
    planta = math.hypot(*vector[:2])
    if not math.isfinite(largo) or largo <= tolerancia or planta <= tolerancia:
        raise ValueError(
            "La barra requiere un eje finito no vertical de longitud positiva"
        )
    eje = [valor / largo for valor in vector]
    ancho = [-vector[1] / planta, vector[0] / planta, 0.0]
    canto = cruz(eje, ancho)
    return {"eje": eje, "ancho": ancho, "canto": canto, "longitud": largo}


def solido(inicio, final, ancho, canto, tolerancia):
    """Seis caras orientadas y volumen exacto; no se transforma con vectores float32."""
    if not all(math.isfinite(v) and v > tolerancia for v in (ancho, canto)):
        raise ValueError("La sección de barra debe tener ancho y canto positivos")
    marco = base(inicio, final, tolerancia)
    perfil = [
        (-ancho / 2, -canto / 2),
        (ancho / 2, -canto / 2),
        (ancho / 2, canto / 2),
        (-ancho / 2, canto / 2),
    ]
    anillos = []
    for centro in (inicio, final):
        anillos.append(
            [
                [
                    centro[i]
                    + marco["ancho"][i] * lateral
                    + marco["canto"][i] * vertical
                    for i in range(3)
                ]
                for lateral, vertical in perfil
            ]
        )
    caras = [(list(reversed(anillos[0])), []), (anillos[1], [])]
    for indice in range(4):
        siguiente = (indice + 1) % 4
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
    return caras, marco["longitud"] * ancho * canto


def descenso(plano, marco, ancho, canto):
    """Descenso vertical mínimo para que toda la sección quede bajo ese plano.

    Una correa horizontal puede tener ancho en dirección de pendiente: bajar
    solo medio canto dejaría una esquina dentro de la cubierta.
    """
    gradiente = plano["gradient"]

    def distancia_vertical(vector):
        return vector[2] - producto(vector[:2], gradiente)

    return (
        abs(distancia_vertical(marco["ancho"])) * ancho
        + abs(distancia_vertical(marco["canto"])) * canto
    ) / 2
