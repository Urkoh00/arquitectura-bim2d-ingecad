# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ascensor BIM: hueco, cabina, puertas y paradas; símbolo de cada planta, sólido y comprobaciones.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Ascensor BIM: un solo juego de datos para la planta, el sólido y las comprobaciones.

Sigue el patrón de ``escaleras``: los datos van en el XDATA de un INSERT en la
planta más baja. En las demás paradas, la regeneración dibuja el mismo símbolo.

Marco local: el origen es el centro del embarque principal, en la cara interior
del muro delantero del hueco; +x entra en el hueco. Con dos puertas en ángulo,
la segunda está a la izquierda (+y) y, con simetría, a la derecha. Sin Qt.
"""
from __future__ import annotations
from .indice_orden import entidades as entidades_de_orden

import hashlib
import json
import math
import uuid

from .geom.polygon import area
from .geom.soldadura import TOLERANCIA

CAPA = "ARQ-ASCENSORES"
KIND = "elevator"
PUERTAS = {"una": "Un embarque", "enfrentadas": "Dos embarques enfrentados", "angulo": "Dos embarques en ángulo"}
#: m entre la cara del hueco y la cabina en cada lado con puerta: pisadera y hojas
EMBARQUE = 0.12
#: diferencia de cota admitida entre una parada y el suelo de su planta (m)
TOL_PARADA = 0.05

POR_DEFECTO = {
    "shaft_width": 1.60,
    "shaft_depth": 1.75,
    "cabin_width": 1.10,
    "cabin_depth": 1.40,
    "cabin_height": 2.20,
    "door_width": 0.80,
    "doors": "una",
    "rise": 2.80,
    "rotation": 0.0,
    "mirrored": False,
    "base": 0.0,
    "name": "Ascensor",
}
NUMERICOS = ("shaft_width", "shaft_depth", "cabin_width", "cabin_depth", "cabin_height", "door_width", "rise",
             "rotation", "base")
TITULOS = {"shaft_width": "ancho del hueco", "shaft_depth": "fondo del hueco", "cabin_width": "ancho de la cabina",
           "cabin_depth": "fondo de la cabina", "cabin_height": "altura de la cabina",
           "door_width": "paso libre de la puerta", "rise": "recorrido"}


def normalizar(valores):
    """Datos completos y válidos; ValueError con un mensaje para el usuario."""
    datos = {**POR_DEFECTO, **(valores or {})}
    for campo in NUMERICOS:
        valor = datos[campo]
        try:
            numero = math.nan if isinstance(valor, bool) else float(valor)
        except (TypeError, ValueError, OverflowError):
            numero = math.nan
        if not math.isfinite(numero):
            raise ValueError(f"Ascensor: {TITULOS.get(campo, campo)} no es un número finito")
        if campo in TITULOS and numero <= 0:
            raise ValueError(f"Ascensor: {TITULOS[campo]} debe ser positivo")
        datos[campo] = numero
    if datos["doors"] not in PUERTAS:
        raise ValueError("Ascensor: puertas una, enfrentadas o angulo")
    if type(datos["mirrored"]) is not bool:
        raise ValueError("Ascensor: «mirrored» debe ser lógico")
    fondo = datos["cabin_depth"] + EMBARQUE * (2 if datos["doors"] == "enfrentadas" else 1)
    ancho = datos["cabin_width"] + (EMBARQUE if datos["doors"] == "angulo" else 0.0)
    if datos["shaft_depth"] < fondo - TOLERANCIA or datos["shaft_width"] < ancho - TOLERANCIA:
        raise ValueError(f"Ascensor: la cabina y sus puertas no caben en el hueco; necesita {ancho:.2f} × {fondo:.2f} m"
                         .replace(".", ","))
    if datos["door_width"] > datos["cabin_width"] + TOLERANCIA or (
            datos["doors"] == "angulo" and datos["door_width"] > datos["cabin_depth"] + TOLERANCIA):
        raise ValueError("Ascensor: la puerta es más ancha que la cabina")
    datos["name"] = str(datos["name"]).strip() or "Ascensor"
    return datos


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def disposicion(datos):
    """Hueco, cabina y embarques en el marco local, sin simetría.

    Cada embarque: centro en la cara del hueco, dirección de entrada y los dos
    extremos del paso."""
    medio, fondo, paso = datos["shaft_width"] / 2, datos["shaft_depth"], datos["door_width"] / 2
    ancho = datos["cabin_width"]
    # Con puerta lateral la cabina se arrima al lado contrario; sin ella, va centrada.
    y0 = -ancho / 2 if datos["doors"] != "angulo" else (medio - EMBARQUE - ancho + -medio) / 2
    cabina = _rect(EMBARQUE, y0, EMBARQUE + datos["cabin_depth"], y0 + ancho)
    eje = y0 + ancho / 2
    embarques = [{"centro": (0.0, eje), "entrada": (1.0, 0.0), "paso": [(0.0, eje - paso), (0.0, eje + paso)]}]
    if datos["doors"] == "enfrentadas":
        embarques.append({"centro": (fondo, eje), "entrada": (-1.0, 0.0),
                          "paso": [(fondo, eje - paso), (fondo, eje + paso)]})
    elif datos["doors"] == "angulo":
        x = EMBARQUE + datos["cabin_depth"] / 2
        embarques.append({"centro": (x, medio), "entrada": (0.0, -1.0), "paso": [(x - paso, medio), (x + paso, medio)]})
    return {"hueco": _rect(0.0, -medio, fondo, medio), "cabina": cabina, "embarques": embarques}


def a_planta(datos, punto):
    """Del marco local a planta: simetría, giro y posición."""
    x, y = punto[0], -punto[1] if datos.get("mirrored") else punto[1]
    angulo = math.radians(datos["rotation"])
    c, s = math.cos(angulo), math.sin(angulo)
    return (datos["position"][0] + x * c - y * s, datos["position"][1] + x * s + y * c)


def simbolo(datos):
    """Trazos locales: hueco, cabina con sus diagonales y puertas."""
    forma = disposicion(datos)
    (x0, y0), _b, (x1, y1), _d = forma["cabina"]
    trazos = [(forma["hueco"], True), (forma["cabina"], True), ([(x0, y0), (x1, y1)], False),
              ([(x0, y1), (x1, y0)], False)]
    for e in forma["embarques"]:
        grueso = 0.05
        (ax, ay), (bx, by) = e["paso"]
        ux, uy = e["entrada"][0] * grueso, e["entrada"][1] * grueso
        trazos.append(([(ax, ay), (bx, by), (bx + ux, by + uy), (ax + ux, ay + uy)], True))
    return [{"points": [[float(v) for v in p] for p in puntos], "closed": cerrado} for puntos, cerrado in trazos]


def nombre_bloque(datos):
    contenido = json.dumps(simbolo(datos), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return "ARQ_ASC_" + hashlib.sha256(contenido).hexdigest()


def registro(punto, angulo, valores):
    """Datos para guardar: UUID nuevo, posición y giro."""
    datos = normalizar({**valores, "rotation": angulo})
    posicion = [float(v) for v in punto[:2]]
    if not all(map(math.isfinite, posicion)):
        raise ValueError("Ascensor: posición no finita")
    datos.update(kind=KIND, schema=1, id=uuid.uuid4().hex, ifc_class="IfcTransportElement", position=posicion)
    return datos


def huella_planta(datos):
    return [[a_planta(datos, p) for p in disposicion(datos)["hueco"]]]


def embarques_planta(datos, separacion=0.30):
    """[(centro en la cara del hueco, punto delante de la puerta)] en planta."""
    return [(a_planta(datos, e["centro"]),
             a_planta(datos, tuple(c - v * separacion for c, v in zip(e["centro"], e["entrada"]))))
            for e in disposicion(datos)["embarques"]]


# --- paradas -------------------------------------------------------------------

def paradas(datos, cotas):
    """Cotas en las que para, de abajo arriba: la primera, la última y las plantas intermedias."""
    abajo, arriba = datos["base"], datos["base"] + datos["rise"]
    medias = sorted(c for c in cotas if abajo + TOL_PARADA < c < arriba - TOL_PARADA)
    salida = [abajo]
    for cota in (*medias, arriba):
        if cota - salida[-1] > TOL_PARADA:
            salida.append(cota)
    return salida


def paradas_del_dibujo(dibujo, datos):
    from .levels import load

    return paradas(datos, [float(n["elevation"]) for n in load(dibujo)["levels"]])


# --- DB-SUA, Anejo A: ascensor accesible ------------------------------------------

#: cabina mínima (ancho × fondo): (una puerta o enfrentadas, en ángulo)
CABINA = {"basica": ((1.00, 1.25), (1.40, 1.40)), "amplia": ((1.10, 1.40), (1.40, 1.40))}
PASO_LIBRE = 0.80


def comprobaciones(datos, amplia=False):
    """[(criterio, valor, límite, estado)]. ``amplia``: edificio con viviendas accesibles para usuarios
    de silla de ruedas o, en otros usos, más de 1000 m² útiles fuera de la planta de acceso."""
    def m(*valores):
        return " × ".join(f"{v:.2f}" for v in valores).replace(".", ",") + " m"

    ancho, fondo = CABINA["amplia" if amplia else "basica"][datos["doors"] == "angulo"]
    cabe = datos["cabin_width"] >= ancho - 1e-6 and datos["cabin_depth"] >= fondo - 1e-6
    return [("Cabina", m(datos["cabin_width"], datos["cabin_depth"]), "≥ " + m(ancho, fondo),
             "CUMPLE" if cabe else "INCUMPLE"),
            ("Paso libre de la puerta", m(datos["door_width"]), "≥ " + m(PASO_LIBRE),
             "CUMPLE" if datos["door_width"] >= PASO_LIBRE - 1e-6 else "INCUMPLE")]


# --- dibujo y contrato ------------------------------------------------------------

def leer(entidad):
    """Datos de un ascensor del dibujo, con lo que IngeCAD le haya hecho."""
    from .architectural import metadata
    from .frame import reconcile

    registro_ = metadata(entidad) or {}
    if registro_.get("kind") != KIND:
        raise ValueError("La entidad no es un ascensor BIM")
    return normalizar(reconcile(entidad, registro_))


def elementos(dibujo, omitir=()):
    """Elementos IfcTransportElement del contrato: la cabina en la parada más baja."""
    from .architectural import metadata
    from .exchange import caras_a_json as _faces_json, ifc_guid
    from .geom import solids

    salida = []
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") != KIND or entidad.dxf.handle in omitir:
            continue
        datos = leer(entidad)
        perfil = [a_planta(datos, p) for p in disposicion(datos)["cabina"]]
        perfil = perfil if area(perfil) > 0 else perfil[::-1]
        caras, volumen = solids.prism_solid(perfil, datos["base"], datos["cabin_height"])
        cotas = paradas_del_dibujo(dibujo, datos)
        hueco = huella_planta(datos)[0]
        propias = {"Puertas": PUERTAS[datos["doors"]], "PasoLibre": datos["door_width"], "Paradas": len(cotas),
                   "Recorrido": datos["rise"], "AnchoHueco": datos["shaft_width"], "FondoHueco": datos["shaft_depth"]}
        if datos.get("resistencia_fuego"):
            propias["ResistenciaFuegoPuertas"] = datos["resistencia_fuego"]
        salida.append({
            "id": datos["id"], "guid": ifc_guid(datos["id"]), "ifc_class": "IfcTransportElement",
            "name": datos["name"], "level": datos.get("level", "Planta baja"), "material": "Acero",
            "type_name": f"Ascensor {datos['cabin_width']:.2f} × {datos['cabin_depth']:.2f} m".replace(".", ","),
            "params": {**datos, "stops": cotas},
            "enums": {"PredefinedType": "ELEVATOR"},
            "psets": {"Pset_TransportElementElevator": {"ClearWidth": datos["cabin_width"],
                                                        "ClearDepth": datos["cabin_depth"],
                                                        "ClearHeight": datos["cabin_height"]},
                      "ARQ_Ascensor": propias},
            "volume": volumen, "plan_area": abs(area(perfil)), "quantities": {},
            "faces": _faces_json(caras), "footprint": [[[list(p) for p in hueco], []]],
        })
    return salida
