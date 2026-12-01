# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: reúne familias propias de centros juveniles y conserva su clasificación como intención IFC.
from . import muebles_informatica, muebles_deporte, muebles_cultura

FAMILIAS = (muebles_informatica, muebles_deporte, muebles_cultura)
NUEVOS = tuple(fila for familia in FAMILIAS for fila in familia.NUEVOS)
TIPOS = frozenset(fila[0] for fila in NUEVOS)


def opciones(tipo):
    if tipo not in TIPOS:
        return {}
    predefinido = {
        "mesa_ordenadores": "DESK",
        "silla_oficina": "CHAIR",
        "rack_bobinas": "SHELF",
        "mesa_pingpong": "TABLE",
        "mesa_pingpong_plegada": "TABLE",
        "mesa_juegos": "TABLE",
        "mesa_revelado": "TABLE",
        "silla_apilable": "CHAIR",
    }.get(tipo, "USERDEFINED")
    datos = {"ifc_predefined_type": predefinido}
    if predefinido == "USERDEFINED":
        datos["ifc_object_type"] = {
            "impresora_3d": "3D_PRINTER",
            "impresora_3d_cerrada": "3D_PRINTER",
            "plotter_corte": "CUTTING_PLOTTER",
            "monitor_puesto": "MONITOR",
        }.get(tipo, tipo.upper())
    if tipo in ("barra_ballet_mural", "barra_ballet_pie"):
        datos["ifc_object_type"] = "BALLET_BARRE"
    if tipo in ("aro_aereo", "telas_aereas"):
        datos["ifc_object_type"] = "AERIAL_RIG"
    if tipo in {
        fila[0] for fila in muebles_deporte.NUEVOS if fila[2] == "Skate de interior"
    }:
        datos["ifc_object_type"] = "SKATE_" + tipo.upper()
    if tipo == "mesa_ordenadores":
        datos["modules"] = 2
    if tipo == "rack_bobinas":
        datos["modules"] = 3
    return datos


def validar(datos):
    if datos["furniture_type"] in ("mesa_ordenadores", "rack_bobinas"):
        cantidad = datos.get("modules", opciones(datos["furniture_type"])["modules"])
        if type(cantidad) is not int or not 1 <= cantidad <= 4:
            raise ValueError(
                "El número de módulos de esta pieza debe estar entre 1 y 4"
            )


def geometria(datos):
    for familia in FAMILIAS:
        if any(fila[0] == datos["furniture_type"] for fila in familia.NUEVOS):
            return familia.geometria(datos)
    raise ValueError("Tipo juvenil desconocido")
