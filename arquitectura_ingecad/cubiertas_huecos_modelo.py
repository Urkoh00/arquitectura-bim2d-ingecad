# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: elementos del contrato BIM de las ventanas de tejado y las buhardillas: huecos del
#   faldón, ventanas, frente, paredes laterales y cubierta propia.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
from __future__ import annotations

import math

from . import cubiertas_huecos as H
from .geom import dominio_cubierta as D
from .geom import solido_afin as A


def _al_dibujo(celdas, modelo, base):
    """Las celdas locales de la cubierta, en coordenadas del dibujo y cota absoluta."""
    ox, oy = modelo["origin_xy"]
    llevar = lambda p: {"point": [p["point"][0] + ox, p["point"][1] + oy, p["point"][2] + base], "gradient": p["gradient"]}
    horizontal = lambda p: {"point": [0.0, 0.0, p["point"][2] + base], "gradient": [0.0, 0.0]}
    mover = lambda p: horizontal(p) if p["gradient"] == [0.0, 0.0] and p["point"][:2] == [0.0, 0.0] else llevar(p)
    return [([(x + ox, y + oy) for x, y in poligono], mover(bajo), mover(alto)) for poligono, bajo, alto in celdas]


def _area(celdas):
    return math.fsum(D.area(p) for p, _b, _a in celdas)


def _inclinada(celdas):
    return math.fsum(D.area(p) * math.sqrt(1 + math.fsum(g * g for g in alto["gradient"])) for p, _b, alto in celdas)


def huecos_de(modelo, elevacion):
    """Huecos (``IfcOpeningElement``) que las piezas abren en su cubierta."""
    from .exchange import caras_a_json as _faces_json, ifc_guid

    base, grueso = elevacion + modelo["base_offset"], modelo["thickness"]["value"]
    salida = []
    for pieza, sitio, trazado, motivo in H.resolver(modelo):
        if motivo:
            continue
        fondo = grueso * (sitio.factor if modelo["thickness"]["direction"] == "normal" else 1.0)
        caras, _volumen = A.frontera(_al_dibujo([(trazado["hueco"], sitio.faldon(-fondo), sitio.faldon())], modelo, base))
        cotas = [p[2] for cara, _h in caras for p in cara]
        identidad = pieza["id"] + "-hueco"
        salida.append({"id": identidad, "guid": ifc_guid(identidad), "name": "Hueco de " + H.nombre(pieza),
                       "kind": "window" if pieza["tipo"] == "ventana" else "void",
                       "params": {"base": min(cotas), "height": max(cotas) - min(cotas), "width": pieza["width"]},
                       "faces": _faces_json(caras)})
    return salida


def _simple(identidad, clase, datos, celdas, planta):
    from .exchange import crear_elemento as _element

    caras, volumen = A.frontera(celdas)
    cotas = [p[2] for cara, _h in caras for p in cara]
    datos = {**datos, "base": min(cotas), "height": max(cotas) - min(cotas)}
    elemento = _element(identidad, clase, datos, caras, volumen, _area(celdas), planta)
    elemento["footprint"] = []
    return elemento, caras, volumen


def elementos(modelo, planta, cuerpos=None):
    """Lo que se levanta sobre los huecos de una cubierta."""
    base = planta["elevation"] + modelo["base_offset"]
    salida = []
    for pieza, sitio, trazado, motivo in H.resolver(modelo):
        if not motivo:
            hacer = _ventana if pieza["tipo"] == "ventana" else _buhardilla
            salida.extend(hacer(modelo, pieza, sitio, trazado, base, planta["name"], cuerpos))
    return salida


def _ventana(modelo, pieza, sitio, trazado, base, planta, _cuerpos):
    from .exchange import crear_elemento as _element, repartir_piezas as _repartir_piezas, ifc_guid

    caras, partes, volumen = [], [], 0.0
    for nombre, papel, material, celdas in trazado["piezas"]:
        propias, v = A.frontera(_al_dibujo(celdas, modelo, base))
        caras.extend(propias)
        volumen += v
        partes.append({"name": nombre, "role": papel, "material": material, "faces": len(propias), "volume": v})
    cotas = [p[2] for cara, _h in caras for p in cara]
    tipo = f"Ventana de tejado {H.APERTURAS[pieza['operation']].lower()}"
    el = _element(pieza["id"], "IfcWindow", {"name": H.nombre(pieza), "type_name": tipo, "material": pieza["material"],
                                             "base": min(cotas), "height": max(cotas) - min(cotas)},
                  caras, volumen, D.area(trazado["hueco"]), planta)
    _repartir_piezas(el, partes)
    el["fills"], el["host"] = ifc_guid(pieza["id"] + "-hueco"), modelo["id"]
    el["enums"] = {"PredefinedType": "SKYLIGHT"}
    comun = el["psets"].setdefault("Pset_WindowCommon", {})
    comun["IsExternal"] = True
    if pieza["u_value"] is not None:
        comun["ThermalTransmittance"] = float(pieza["u_value"])
    arq = el["psets"]["ARQ_IngeCAD"]
    for clave in ("Thickness", "Reference"):
        arq.pop(clave, None)
    arq.update(Host=modelo["id"], Apertura=H.APERTURAS[pieza["operation"]],
               Pendiente_grados=math.degrees(math.atan(sitio.m)))
    el["params"].update(width=pieza["width"], length=pieza["length"], leaves=1, operation=pieza["operation"],
                        frame_width=pieza["frame_width"], roof_window=True, dormer_of=modelo["id"])
    el["quantities"] = {"Height": pieza["length"], "Width": pieza["width"], "Area": pieza["width"] * pieza["length"]}
    el["footprint"] = []
    return [el]


def ventana_de_buhardilla(modelo, pieza, sitio, base):
    """(muro del frente, registro de su ventana, cota del faldón en su cara exterior).

    La carpintería es la misma de VENTANAARQ, sobre el eje del frente: recorrido hacia la
    derecha mirando cuesta arriba, el interior queda a su izquierda, que es el lado 1."""
    from .geom import junctions as J

    ident, e, ancho = pieza["id"], pieza["wall_thickness"], pieza["win_width"]
    ox, oy = modelo["origin_xy"]
    a, b = ((p[0] + ox, p[1] + oy) for p in (sitio.xy(-pieza["width"] / 2, e / 2), sitio.xy(pieza["width"] / 2, e / 2)))
    registro = {"id": ident + "-ventana", "type": "window", "offset": (pieza["width"] - ancho) / 2, "width": ancho,
                "height": pieza["win_height"], "sill": pieza["win_sill"], "leaves": pieza["win_leaves"], "side": 1,
                "face": "centrada", "leaf": ancho / pieza["win_leaves"], "name": "Ventana de " + H.nombre(pieza)}
    if pieza["win_leaves"] == 2:
        registro["leaf2"] = ancho / 2
    return J.Wall(ident + "-frente", a, b, e, "eje", bulge=0), registro, sitio.z + base


def _buhardilla(modelo, pieza, sitio, trazado, base, planta, cuerpos):
    from .exchange import caras_a_json as _faces_json, crear_relleno as _filling, ifc_guid

    nombre, ident, e = H.nombre(pieza), pieza["id"], pieza["wall_thickness"]
    material = pieza["material"]
    muro = {"material": material, "thickness": e, "type_name": f"Pared de buhardilla de {H._cm(e)} m"}
    salida = []

    def pared(sufijo, titulo, celdas):
        el, caras, volumen = _simple(ident + sufijo, "IfcWall", {**muro, "name": f"{titulo} de {nombre}"}, celdas, planta)
        el["psets"]["Pset_WallCommon"]["IsExternal"] = True
        if pieza["u_opaque"] is not None:
            el["psets"]["Pset_WallCommon"]["ThermalTransmittance"] = float(pieza["u_opaque"])
        el["params"].update(thickness=e, dormer_of=modelo["id"])
        el["host"] = modelo["id"]
        # Cara vista: el sólido dividido por su grueso, descontada la ventana.
        el["quantities"] = {"Width": e, "NetVolume": volumen, "GrossVolume": volumen, "NetSideArea": volumen / e,
                            "GrossSideArea": volumen / e, "Length": pieza["width"] if sufijo == "-frente" else
                            volumen / e / max(el["params"]["height"], 1e-9)}
        salida.append(el)
        return el, caras

    frente, _caras = pared("-frente", "Frente", _al_dibujo(trazado["frente"], modelo, base))
    entero, volumen = A.frontera(_al_dibujo(trazado["frente_entero"], modelo, base))
    frente["quantities"].update(GrossVolume=volumen, GrossSideArea=volumen / e)
    if cuerpos is not None:
        cuerpos[frente["id"]] = {"faces": entero}
    ancho, alto, antepecho = pieza["win_width"], pieza["win_height"], pieza["win_sill"]
    hueco_id = ident + "-ventana-hueco"
    cota = sitio.z + base
    rect = [sitio.xy(s, d) for s, d in ((-ancho / 2, 0.0), (ancho / 2, 0.0), (ancho / 2, e), (-ancho / 2, e))]
    caras, _v = A.frontera(_al_dibujo([(rect, A.horizontal(sitio.z + antepecho), A.horizontal(sitio.z + antepecho + alto))],
                                      modelo, base))
    frente["openings"] = [{"id": hueco_id, "guid": ifc_guid(hueco_id), "name": "Hueco de ventana de " + nombre, "kind": "window",
                           "params": {"base": cota + antepecho, "height": alto, "width": ancho}, "faces": _faces_json(caras)}]
    eje, ventana, _cota = ventana_de_buhardilla(modelo, pieza, sitio, base)
    el = _filling(ventana, eje, {"base": cota, "thickness": e, "_external": True}, planta, ifc_guid(hueco_id), frente["id"])
    el["params"]["dormer_of"] = modelo["id"]
    if pieza["u_value"] is not None:
        el["psets"]["Pset_WindowCommon"]["ThermalTransmittance"] = float(pieza["u_value"])
    salida.append(el)
    for numero, celdas in enumerate(trazado["mejillas"], 1):
        pared(f"-lateral-{numero}", "Pared " + ("izquierda" if numero == 1 else "derecha"), _al_dibujo(celdas, modelo, base))
    tejado = _al_dibujo(trazado["cubierta"], modelo, base)
    el, _caras, volumen = _simple(ident + "-cubierta", "IfcRoof", {
        "name": "Cubierta de " + nombre, "material": modelo["material"], "thickness": pieza["roof_thickness"],
        "type_name": f"Cubierta de buhardilla {H.REMATES[pieza['roof_shape']].lower()}"}, tejado, planta)
    el["host"] = modelo["id"]
    el["enums"] = {"PredefinedType": H.PREDEFINIDOS[pieza["roof_shape"]]}
    el["psets"].setdefault("Pset_RoofCommon", {})["IsExternal"] = True
    el["params"].update(thickness=pieza["roof_thickness"], dormer_of=modelo["id"])
    real = _inclinada(tejado)
    el["quantities"] = {"GrossArea": real, "NetArea": real, "GrossVolume": volumen, "NetVolume": volumen}
    salida.append(el)
    return salida
