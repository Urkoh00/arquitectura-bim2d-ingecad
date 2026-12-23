# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: a qué recintos dan luz y aire las ventanas de tejado y de buhardilla, y su ficha de carpintería.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Las ventanas de la cubierta, vistas desde dentro.

Una ventana de la cubierta es del recinto que queda **justo debajo** de su hueco.
Si entre los dos hay un forjado, lo que ilumina es el espacio de encima, no el
recinto. Si coge parte de dos recintos, se reparte según la planta de cada uno.
"""
from __future__ import annotations
from .indice_orden import entidades as entidades_de_orden

import math

from . import cubiertas_huecos as H
from .geom import polygon as P

MISMA_PLANTA = 0.30      # m: lo que puede variar el suelo de un recinto respecto a su forjado
TEJADO, BUHARDILLA = "tejado", "buhardilla"


def leer(dibujo, avisos=None):
    """Ventanas abiertas de todas las cubiertas: {'cubierta', 'modelo', 'pieza', 'sitio', 'anillo', 'cota', 'punto', 'nivel_id'}."""
    from .architectural import metadata
    from .cubiertas_cad import leer as leer_cubierta
    from .levels import load

    salida, niveles = [], None
    for entidad in entidades_de_orden(dibujo):
        datos = metadata(entidad) or {}
        if datos.get("kind") != "roof" or not datos.get(H.CLAVE):
            continue
        try:
            modelo = leer_cubierta(entidad)
            abiertas = H.resolver(modelo)
        except ValueError as error:
            if avisos is not None:
                avisos.append(f"Cubierta {datos.get('name') or entidad.dxf.handle}: {error}")
            continue
        niveles = niveles if niveles is not None else {n["id"]: float(n["elevation"]) for n in load(dibujo)["levels"]}
        ox, oy = modelo["origin_xy"]
        base = niveles.get(modelo["level_id"], 0.0) + modelo["base_offset"]
        for pieza, sitio, trazado, motivo in abiertas:
            if not motivo:
                salida.append({"cubierta": entidad, "modelo": modelo, "pieza": pieza, "sitio": sitio, "base": base,
                               "anillo": [(x + ox, y + oy) for x, y in trazado["hueco"]], "cota": base + sitio.z,
                               "punto": (pieza["xy"][0] + ox, pieza["xy"][1] + oy), "nivel_id": modelo["level_id"]})
    return salida


def repartir(ventana, salas, forjados):
    """[(sala, fracción del hueco)]. ``salas``: {'base', 'partes'}; ``forjados``: {'arriba', 'piezas'}."""
    resto = P.convex_parts(ventana["anillo"])
    total = math.fsum(abs(P.area(p)) for p in resto)
    # De arriba abajo; el recinto va antes que el forjado que pisa.
    capas = [(s["base"] + MISMA_PLANTA, s, s["partes"]) for s in salas if s["base"] < ventana["cota"]]
    capas += [(f["arriba"], None, f["piezas"]) for f in forjados if f["arriba"] < ventana["cota"]]
    salida = []
    for _cota, sala, partes in sorted(capas, key=lambda capa: -capa[0]):
        area = P.overlap_area(resto, partes)
        if area <= 1e-6 * total:
            continue
        if sala is not None:
            salida.append((sala, area / total))
        for parte in partes:
            resto = P.subtract(resto, parte)
    return salida


def luz_y_aire(pieza):
    """(m² de hueco, m² que se abren) de la ventana de una pieza."""
    if pieza["tipo"] == "ventana":
        area = pieza["width"] * pieza["length"]
        return area, 0.0 if pieza["operation"] == "fija" else area
    area = pieza["win_width"] * pieza["win_height"]
    return area, area


# ------------------------------------------------------- memoria de carpintería

def _ventana_tejado(pieza):
    """Definición y medidas de una ventana de tejado, en el plano del faldón."""
    from . import openings as OP

    ancho, largo, marco, fija = pieza["width"], pieza["length"], pieza["frame_width"], pieza["operation"] == "fija"
    borde = marco + (0.0 if fija else H.HOJA)
    registro = OP.normalise({"id": pieza["id"], "type": "window", "offset": 0.0, "sill": 0.0, "width": ancho, "height": largo,
                             "frame_width": marco, "operation": "FIXED", "sill_kind": "ninguno"})
    aro = lambda nombre, papel, fuera, dentro: {"name": nombre, "role": papel, "prism": (
        _rect(fuera, ancho, largo), [_rect(dentro, ancho, largo)], -H.BAJO_TEJA, H.SOBRE_TEJA)}
    plantillas = [aro("Marco", "frame", 0.0, marco)]
    if not fija:
        plantillas.append(aro("Hoja", "leaf", marco, borde))
    plantillas.append({"name": "Vidrio", "role": "glass", "box": (borde, ancho - borde, 0.0, H.VIDRIO, borde, largo - borde)})
    simbolo = []
    if pieza["operation"] == "proyectante":
        simbolo = [[(borde, borde), (ancho / 2, largo - borde), (ancho - borde, borde)]]
    elif pieza["operation"] == "giratoria":
        simbolo = [[(borde, largo / 2), (ancho - borde, largo / 2)]]
    hojas = [] if fija else [[marco, ancho - marco]]
    material = pieza["material"] or "Madera"
    medidas = {"origen_s": 0.0, "factor_s": 1.0, "ancho": ancho, "alto": largo, "hojas": [b - a for a, b in hojas],
               "limites_hojas": hojas, "antepecho": 0.0, "fondo_cerco": H.BAJO_TEJA + H.SOBRE_TEJA,
               "plantillas": plantillas, "registro": registro, "simbolo": simbolo}
    definicion = {"prefijo": "T", "type": "window", "type_name": H.TIPOS["ventana"], "lugar": TEJADO, "material": material,
                  "leaves": 1, "operation": pieza["operation"], "apertura": H.APERTURAS[pieza["operation"]].lower(),
                  "frame_width": marco, "ancho": ancho, "alto": largo, "antepecho": 0.0, "hojas_reales": medidas["hojas"],
                  "materiales": {"frame": material, "leaf": "—" if fija else material, "glass": "Vidrio", "sill": ""}}
    return definicion, medidas


def _rect(q, ancho, largo):
    return [(q, q), (ancho - q, q), (ancho - q, largo - q), (q, largo - q)]


def carpinterias(dibujo, indice, forjados):
    """Unidades de ``memoria_modelo.leer`` de las ventanas de la cubierta."""
    from . import memoria_carpinteria as memoria
    from .cubiertas_huecos_modelo import ventana_de_buhardilla

    salida = []
    for ventana in leer(dibujo):
        pieza = ventana["pieza"]
        if pieza["tipo"] == "ventana":
            definicion, medidas = _ventana_tejado(pieza)
            espesor, mano, punto = ventana["modelo"]["thickness"]["value"], "sin mano", ventana["punto"]
        else:
            muro, registro, _cota = ventana_de_buhardilla(ventana["modelo"], pieza, ventana["sitio"], ventana["base"])
            definicion, medidas = {**memoria.definir(muro, registro), "lugar": BUHARDILLA}, memoria.medir(muro, registro)
            hecho = medidas["registro"]
            espesor, punto = muro.thickness, muro.point(hecho["offset"] + hecho["width"] / 2, 0.0)
            mano = "izquierda" if (hecho.get("hinge", 0) == 0) == (hecho.get("side", 1) > 0) else "derecha"
        definicion["u_declarada"] = pieza["u_value"] or 0.0
        recintos = [sala for sala, _parte in repartir(ventana, indice, forjados)]
        salida.append({
            "origen": pieza["id"], "indice": 0, "prefijo": definicion["prefijo"], "definicion": definicion, "medidas": medidas,
            "registro": medidas["registro"], "marca_solicitada": pieza.get("mark", ""), "solicitud_manual": False,
            "nivel_id": next((s["nivel"] for s in recintos if s["nivel"]), ventana["nivel_id"]), "espesor_muro": espesor,
            "mano": mano, "recintos": sorted({s["nombre"] for s in recintos}), "posicion": punto, "cubierta": ventana["cubierta"],
            "pendiente": math.degrees(math.atan(ventana["sitio"].m))})
    return salida
