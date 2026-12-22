# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: familias de elementos de la exportación BIM y el filtro del contrato para revisiones parciales.
"""Exportar solo algunas familias, para revisiones parciales.

Cada elemento del contrato pertenece a una familia (muros, estructura, carpintería…). El
filtro quita las que no se piden y, con ellas, lo que depende de lo quitado: una puerta sin
su muro no se exporta, porque su hueco estaría en un muro que no viaja. Lo que se quita por
dependencia se avisa.

Una exportación parcial es una revisión: si se reimporta en IngeTrazo **con el mismo
nombre** que el modelo completo, lo que falta se retiraría. Por eso se aconseja otro nombre."""

#: (clave, rótulo), en el orden del diálogo.
FAMILIAS = (
    ("muros", "Muros y revestimientos"),
    ("estructura", "Pilares y vigas"),
    ("carpinteria", "Puertas, ventanas y protecciones solares"),
    ("forjados", "Forjados, suelos y techos"),
    ("cubiertas", "Cubiertas, petos y pavimentos de cubierta"),
    ("escaleras", "Escaleras, rampas y barandillas"),
    ("recintos", "Recintos"),
    ("instalaciones", "Instalaciones: pluviales, saneamiento y ascensores"),
    ("mobiliario", "Mobiliario y armarios"),
    ("plantas", "Plantas 2D de referencia"),
)
CLAVES = tuple(clave for clave, _r in FAMILIAS)
_POR_CLASE = {
    "IfcWall": "muros", "IfcCovering": "muros",
    "IfcColumn": "estructura", "IfcBeam": "estructura", "IfcMember": "estructura",
    "IfcDoor": "carpinteria", "IfcWindow": "carpinteria", "IfcShadingDevice": "carpinteria",
    "IfcSlab": "forjados",
    "IfcRoof": "cubiertas",
    "IfcStair": "escaleras", "IfcRamp": "escaleras", "IfcRailing": "escaleras",
    "IfcSpace": "recintos",
    "IfcPipeSegment": "instalaciones", "IfcWasteTerminal": "instalaciones",
    "IfcTransportElement": "instalaciones",
    "IfcBuildingElementProxy": "mobiliario", "IfcFurniture": "mobiliario",
}


def familia(elemento, por_id=None):
    """La familia de un elemento del contrato."""
    clase = elemento["ifc_class"]
    params = elemento.get("params") or {}
    tipo = (elemento.get("enums") or {}).get("PredefinedType")
    if params.get("drainage"):
        return "instalaciones"
    if params.get("roof_finish") or params.get("roof_id") or (
            por_id and (por_id.get(elemento.get("host")) or {}).get("ifc_class") == "IfcRoof"):
        return "cubiertas"
    if params.get("furniture_type"):
        return "mobiliario"
    if clase == "IfcCovering" and tipo in ("CEILING", "FLOORING"):
        return "forjados"
    return _POR_CLASE.get(clase, "muros" if clase.startswith("IfcWall") else "mobiliario")


def validar(familias):
    familias = list(familias)
    desconocidas = [f for f in familias if f not in CLAVES]
    if desconocidas:
        raise ValueError("Familias desconocidas: " + ", ".join(desconocidas)
                         + ". Use: " + ", ".join(CLAVES))
    if not familias:
        raise ValueError("Elija al menos una familia")
    return familias


def filtrar(contrato, familias):
    """El contrato solo con las familias pedidas y lo que no dependa de lo quitado.

    Devuelve un contrato nuevo; los avisos van a ``issues``."""
    familias = set(validar(familias))
    if familias == set(CLAVES):
        return contrato
    por_id = {e["id"]: e for e in contrato["elements"]}
    quedan = {e["id"] for e in contrato["elements"] if familia(e, por_id) in familias}
    arrastrados = []
    cambio = True
    while cambio:                       # una barandilla de un balcón cuyo forjado se quita…
        cambio = False
        for e in contrato["elements"]:
            if e["id"] in quedan and e.get("host") and e["host"] not in quedan:
                quedan.discard(e["id"])
                arrastrados.append(e)
                cambio = True
    nuevo = dict(contrato)
    nuevo["elements"] = [e for e in contrato["elements"] if e["id"] in quedan]
    if "plantas" not in familias:
        nuevo.pop("plan_references", None)
    if "muros" not in familias:
        nuevo["virtual_partitions"] = []
    juntas = contrato.get("joins") or {}
    if juntas:
        muros = {e["id"] for e in nuevo["elements"] if e["ifc_class"] == "IfcWall"}
        nuevo["joins"] = {
            "nodes": [n for n in juntas.get("nodes", []) if set(n["walls"]) <= muros],
            "tees": [t for t in juntas.get("tees", []) if {t["wall"], t["host"]} <= muros],
            "clips": [c for c in juntas.get("clips", []) if {c["loser"], c["winner"]} <= muros],
        }
    rotulos = dict(FAMILIAS)
    nuevo["issues"] = list(contrato.get("issues", [])) + [
        "Exportación parcial: " + ", ".join(rotulos[f] for f in CLAVES if f in familias)
        + ". Reimpórtela en IngeTrazo con otro nombre: con el del modelo completo se retiraría lo que falta."]
    for e in arrastrados:
        nuevo["issues"].append(f"{e.get('name') or e['ifc_class']}: no se exporta, porque su anfitrión "
                               "es de una familia que no se exporta")
    nuevo["partial_export"] = sorted(familias)
    return nuevo


def leer(texto):
    """Familias desde texto: «muros,cubiertas» o «todas»."""
    partes = [p.strip().casefold() for p in str(texto).replace(";", ",").split(",") if p.strip()]
    if not partes or partes == ["todas"]:
        return list(CLAVES)
    return validar(partes)
