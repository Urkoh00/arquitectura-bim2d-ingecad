# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: pasamanos de una rampa: recorrido por sus bordes, tubos en 3D, planta e IfcRailing.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Pasamanos de los lados de una rampa (DB-SUA 1, 4.3.4).

Cada pasamanos sigue el borde de la pisada, metido ``RETRANQUEO`` hacia dentro,
a ``handrail_height`` sobre ella (también en las mesetas), y se prolonga
``handrail_extend`` en horizontal en los dos extremos. En un itinerario
accesible lleva además un segundo pasamanos a ``SEGUNDO`` m. La sección y la
junta en inglete son las del pasamanos de la escalera
(``escaleras_pasamanos._tubo``). «En un lado» pone el del lado izquierdo al
subir, que es el interior del giro.
"""
from __future__ import annotations

import math

from . import escaleras_pasamanos as EP

RETRANQUEO = 0.07          # m del borde al eje del pasamanos, como en la escalera
SEGUNDO = 0.70             # m: segundo pasamanos de un itinerario accesible (65–75 cm)
LADOS = {"izquierdo": "-pasamanos-izquierdo", "derecho": "-pasamanos-derecho"}


def bordes(datos):
    """{"izquierdo": [(x, y, z)], "derecho": [...]} de la pisada, en el marco local."""
    from . import rampas as RA
    from . import rampas_trazado as T

    if datos["ramp_type"] != "recta":
        return T.disposicion(datos)["bordes"]
    piezas = RA.cuerpo(datos)
    w = datos["width"] / 2
    return {lado: [(piezas[0]["x0"], y, piezas[0]["z0"])] + [(p["x1"], y, p["z1"]) for p in piezas]
            for lado, y in (("izquierdo", w), ("derecho", -w))}


def puestos(datos):
    return {"ninguno": [], "un_lado": ["izquierdo"], "ambos": ["izquierdo", "derecho"]}[datos["handrails"]]


def alturas(datos):
    return [datos["handrail_height"]] + ([SEGUNDO] if datos["accessible"] else [])


def recorrido(datos, lado, altura, borde=None):
    """Vértices (x, y, z) del eje de un pasamanos en el marco local, con sus prolongaciones."""
    from . import rampas_trazado as T

    if 2 * RETRANQUEO >= datos["width"]:
        raise ValueError("Rampa demasiado estrecha para llevar pasamanos")
    borde = borde if borde is not None else bordes(datos)[lado]
    puntos = T.desplazar(borde, -RETRANQUEO if lado == "izquierdo" else RETRANQUEO)
    puntos = [(x, y, z + altura) for x, y, z in puntos]
    largo = datos["handrail_extend"]
    if largo > 1e-6 and len(puntos) > 1:
        def fuera(a, b):
            d = math.dist(a[:2], b[:2])
            return (a[0] + (a[0] - b[0]) / d * largo, a[1] + (a[1] - b[1]) / d * largo, a[2])
        puntos = [fuera(puntos[0], puntos[1]), *puntos, fuera(puntos[-1], puntos[-2])]
    return EP._sin_alineados(puntos)


def solidos(datos, lado):
    """(caras en coordenadas del dibujo, longitud) de los pasamanos de un lado."""
    from . import rampas as RA

    borde = bordes(datos)[lado]
    caras, largo = [], 0.0
    for altura in alturas(datos):
        puntos = recorrido(datos, lado, altura, borde)
        caras += EP._tubo(puntos)
        largo += math.fsum(math.dist(a, b) for a, b in zip(puntos, puntos[1:]))
    salida = []
    for cara in caras:
        cara = [(*RA.a_planta(datos, v[:2]), datos["base"] + v[2]) for v in cara]
        salida.append((cara[::-1] if datos.get("mirrored") else cara, []))
    return salida, largo


def planta(datos):
    """Líneas del símbolo: el eje del pasamanos superior de cada lado."""
    salida = []
    for lado in puestos(datos):
        try:
            salida.append([p[:2] for p in recorrido(datos, lado, datos["handrail_height"])])
        except ValueError:
            continue
    return salida


def elementos(datos):
    """``IfcRailing`` de cada lado, derivados de la rampa."""
    from .exchange import _faces_json, ifc_guid
    from .geom.solids import face_volume

    salida = []
    for lado in puestos(datos):
        caras, largo = solidos(datos, lado)
        xs, ys = ([v[eje] for cara, _h in caras for v in cara] for eje in (0, 1))
        ident = datos["id"] + LADOS[lado]
        salida.append({
            "id": ident, "guid": ifc_guid(ident), "ifc_class": "IfcRailing",
            "name": f"Pasamanos {lado} de {datos['name']}", "level": datos.get("level", "Planta baja"),
            "material": "Acero", "type_name": "Pasamanos de rampa", "host": datos["id"],
            "params": {"base": datos["base"], "height": datos["handrail_height"], "railing_of": datos["id"],
                       "handrail_type": "pasamanos", "length": largo},
            "enums": {"PredefinedType": "HANDRAIL"},
            "psets": {"Pset_RailingCommon": {"Reference": "Pasamanos de rampa", "Height": datos["handrail_height"],
                                             "IsExternal": False},
                      "ARQ_Pasamanos": {"Rampa": datos["id"], "Lado": lado,
                                        "Prolongacion": datos["handrail_extend"],
                                        "Alturas": " y ".join(f"{a:.2f}" for a in alturas(datos)).replace(".", ",")}},
            "volume": face_volume(caras), "plan_area": (max(xs) - min(xs)) * (max(ys) - min(ys)),
            "quantities": {"Length": largo}, "faces": _faces_json(caras), "footprint": [],
        })
    return salida
