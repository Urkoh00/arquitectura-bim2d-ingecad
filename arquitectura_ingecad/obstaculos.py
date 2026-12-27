# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: OBSTACULOARQ: obstáculos lejanos (edificios vecinos, tapias) que dan sombra a los huecos.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Obstáculo de sombra.

Un prisma por su contorno en planta, su cota de arranque y su altura: el edificio
de enfrente, una tapia o un arbolado que se quiera declarar. No forma parte del
edificio: no cuenta en superficies, mediciones ni envolvente. Se guarda en una
polilínea cerrada de la capa ``ARQ-OBSTACULOS``, así que se mueve, se copia y se
borra con las órdenes del dibujo.

En el modelo es un ``IfcShadingDevice`` sin anfitrión, de tipo «Obstáculo
remoto», que es como lo leen los programas de cálculo energético. El cálculo de
sombras (``sombras_geom``) lo proyecta sobre los huecos como cualquier otra cara.
"""
from __future__ import annotations
from .indice_orden import entidades as entidades_de_orden

import math
import uuid

KIND = "shade_obstacle"
LAYER = "ARQ-OBSTACULOS"
POR_DEFECTO = {"height": 6.0, "base": 0.0, "name": "Edificio vecino"}


def normalizar(valores):
    datos = {**POR_DEFECTO, **{k: v for k, v in valores.items() if k in POR_DEFECTO}}
    for clave, minimo, maximo in (("height", 0.1, 500.0), ("base", -50.0, 500.0)):
        valor = datos[clave]
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
            raise ValueError(f"Obstáculo: {clave} debe ser un número")
        if not minimo <= valor <= maximo:
            raise ValueError(f"Obstáculo: {clave} entre {minimo:g} y {maximo:g}".replace(".", ","))
        datos[clave] = float(valor)
    datos["name"] = str(datos["name"] or "").strip() or POR_DEFECTO["name"]
    return datos


def contorno(entidad):
    """Contorno cerrado de una polilínea, sin arcos, en el sentido antihorario."""
    from .geom import polygon as P

    if entidad.dxftype() != "LWPOLYLINE" or not entidad.closed:
        raise ValueError("designe una polilínea cerrada")
    puntos = list(entidad.get_points("xyb"))
    if any(abs(b) > 1e-9 for _x, _y, b in puntos):
        raise ValueError("el contorno no admite arcos")
    anillo = P.dedupe([(float(x), float(y)) for x, y, _b in puntos])
    if len(anillo) < 3 or abs(P.area(anillo)) <= 1e-6:
        raise ValueError("el contorno no encierra superficie")
    return P.ccw(anillo)


def crear(puntos, valores):
    """Orden que crea el obstáculo sobre una copia del contorno."""
    from core.actions import AddEntityCommand

    from .architectural import guardar_datos_bim as _xdata
    from .level_layers import tagged

    datos = normalizar(valores)
    registro = {"kind": KIND, "schema": 1, "id": uuid.uuid4().hex, "ifc_class": "IfcShadingDevice",
                "name": datos["name"], "base": datos["base"], "height": datos["height"]}

    def fabrica(msp):
        e = msp.add_lwpolyline(puntos, close=True, dxfattribs={"color": 8})
        return _xdata(msp, e, registro)

    return tagged(AddEntityCommand("ARQ OBSTÁCULO", fabrica, layer=LAYER), registro)


def leer(entidad):
    from .architectural import metadata

    datos = metadata(entidad) or {}
    if datos.get("kind") != KIND:
        raise ValueError("No es un obstáculo de sombra")
    return {**datos, **normalizar(datos), "outer": contorno(entidad)}


def elements(dibujo, skip=()):
    """Elementos del contrato: un prisma por obstáculo."""
    from .geom import solids as S
    from .levels import load
    from .architectural import metadata
    from .exchange import caras_a_json as _faces_json, ifc_guid

    salida = []
    planta = min(load(dibujo)["levels"], key=lambda n: float(n["elevation"]))
    for e in entidades_de_orden(dibujo):
        if e.dxf.handle in skip or (metadata(e) or {}).get("kind") != KIND:
            continue
        try:
            m = leer(e)
        except ValueError:
            continue                            # ARQVALIDAR dice qué le pasa
        caras, volumen = S.prism_solid(m["outer"], m["base"], m["height"])
        salida.append({
            "id": m["id"], "guid": ifc_guid(m["id"]), "ifc_class": "IfcShadingDevice", "name": m["name"],
            "material": "", "type_name": "Obstáculo remoto", "level": planta["name"], "level_id": planta["id"],
            "params": {"base": m["base"], "height": m["height"], "shading_kind": "obstaculo"},
            "enums": {"PredefinedType": "USERDEFINED"}, "attributes": {"ObjectType": "Obstáculo remoto"},
            "faces": _faces_json(caras), "volume": volumen,
            "psets": {"Pset_ShadingDeviceCommon": {"Reference": m["name"], "IsExternal": True},
                      "ARQ_IngeCAD": {"SourceId": m["id"], "Sombra": "Obstáculo remoto"}},
            "quantities": {"Height": m["height"]}, "footprint": [[m["outer"], []]]})
    return salida
