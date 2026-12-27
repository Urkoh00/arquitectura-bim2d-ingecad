# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: retícula, cuadro y contrato comparten las barras derivadas de la cubierta.
import csv
import math
from copy import deepcopy

from . import cubiertas_estructura as E
from . import estructura_secciones as secciones
from .architectural import guardar_datos_bim as _xdata

MIEMBRO = "roof_member"
CUADRO = "roof_schedule"
DERIVADOS = ("roof_edge", MIEMBRO, CUADRO)
NOMBRES = {
    "cumbrera": "Viga de cumbrera",
    "par": "Par",
    "correa": "Correa",
    "lima": "Viga de lima",
    "brochal": "Brochal",
}


def extremos(modelo, pieza, elevacion):
    return [
        [
            p[0] + modelo["origin_xy"][0],
            p[1] + modelo["origin_xy"][1],
            p[2] + modelo["base_offset"] + elevacion,
        ]
        for p in (pieza["a"], pieza["b"])
    ]


def dibujar(espacio, fuente, modelo, elevacion):
    creadas = []
    for pieza in E.generar(modelo):
        inicio, final = extremos(modelo, pieza, elevacion)
        entidad = espacio.add_line(
            inicio, final, dxfattribs={"layer": fuente.dxf.layer, "color": 32}
        )
        registro = {
            "kind": MIEMBRO,
            "schema": 1,
            "id": pieza["id"],
            "roof_id": modelo["id"],
            "level_id": modelo["level_id"],
            "ifc_class": pieza["ifc_class"],
            "role": pieza["role"],
            "reference": pieza["reference"],
            "derived": True,
        }
        if "support_declaration" in pieza:
            registro["support_declaration"] = deepcopy(pieza["support_declaration"])
        creadas.append(_xdata(espacio, entidad, registro))
    config = modelo.get("structure")
    if config and config["enabled"] and config.get("table_insert") is not None:
        x, y = [modelo["origin_xy"][i] + config["table_insert"][i] for i in range(2)]
        medicion = E.medir(modelo)
        con_bim = config.get("table_include_bim", False)
        lineas = [
            "DESPIECE DE SUBESTRUCTURA",
            (
                "Papel | material | ancho x canto (m) | piezas | longitud (m) | m³ / kg"
                if con_bim
                else "Papel | piezas | longitud real (m)"
            ),
        ]
        for fila in medicion["despiece"]:
            cantidad = fila["volumen"] if fila["material"] == "madera" else fila["masa"]
            unidad = "m³" if fila["material"] == "madera" else "kg"
            texto = (
                f"{fila['papel']} | {fila['material']} | {fila['ancho']:g} x {fila['canto']:g}"
                f" | {fila['piezas']} | {fila['longitud']:.3f} | {cantidad:.4f} {unidad}"
            )
            lineas.append(
                texto
                if con_bim
                else f"{fila['papel']} | {fila['piezas']} | {fila['longitud']:.3f}"
            )
        if con_bim:
            lineas.append(
                f"TOTAL: madera {medicion['volumen_madera']:.4f} m³; "
                f"acero {medicion['masa_acero']:.3f} kg"
            )
            lineas.append("Cubicación bruta por piezas; encuentros sin descontar.")
        if con_bim and config.get("verification"):
            from .estructura_apoyos import resolver
            from .estructura_modelo import verificar
            from .estructura_modelo import lineas as textos_verificacion

            lineas_verificacion = textos_verificacion(
                verificar(modelo, resolver(espacio.doc, modelo))
            )
            lineas.extend(["VERIFICACIÓN DE SUBESTRUCTURA", *lineas_verificacion])
        from . import cubiertas as C

        lineas.append("ARISTAS DE LA CUBIERTA | longitud real (m)")
        for papel, longitud in sorted(C.medir(modelo)["longitudes"].items()):
            lineas.append(f"{papel} | {longitud:.3f}")
        for indice, texto in enumerate(lineas):
            entidad = espacio.add_text(
                texto,
                dxfattribs={
                    "layer": fuente.dxf.layer,
                    "height": 0.15,
                    "insert": (x, y - 0.25 * indice),
                },
            )
            creadas.append(
                _xdata(
                    espacio,
                    entidad,
                    {
                        "kind": CUADRO,
                        "schema": 1,
                        "roof_id": modelo["id"],
                        "role": "fila",
                    },
                )
            )
    return creadas


def elementos(modelo, nivel):
    from .exchange import crear_elemento as _element

    resultado = []
    for pieza in E.generar(modelo):
        inicio, final = extremos(modelo, pieza, nivel["elevation"])
        perfil = pieza["profile"]
        caras, volumen = secciones.solido(inicio, final, perfil)
        largo = math.dist(inicio, final)
        registro = {
            "name": NOMBRES[pieza["role"]],
            "height": perfil["height"],
            "base": min(p[2] for cara, _h in caras for p in cara),
            "material": "Madera" if perfil["material"] == "madera" else "Acero",
            "type_name": (
                f"{NOMBRES[pieza['role']]} {perfil.get('catalogue_code', 'rectangular')} "
                f"{perfil['width']!r} x {perfil['height']!r} m; "
                f"{perfil['material']} {perfil['density']!r} kg/m³"
            ),
        }
        elemento = _element(
            pieza["id"],
            pieza["ifc_class"],
            registro,
            caras,
            volumen,
            largo * perfil["width"],
            nivel["name"],
        )
        elemento["level_id"] = modelo["level_id"]
        elemento["params"].update(
            derived=True,
            roof_id=modelo["id"],
            role=pieza["role"],
            facet_ids=pieza["facet_ids"],
            reference=deepcopy(pieza["reference"]),
            axis={"start": inicio, "end": final},
            section={
                "profile": perfil.get("catalogue_code", "rect"),
                "width": perfil["width"],
                "height": perfil["height"],
                "anchor": "mc",
            },
            density=perfil["density"],
        )
        if perfil.get("catalogue_code"):
            propiedades = secciones.propiedades(perfil)
            if propiedades["forma"] in ("SHS", "RHS"):
                elemento["params"]["section"].update(
                    thickness=propiedades["espesor"],
                    r_ext=propiedades["r_ext"],
                    r_int=propiedades["r_int"],
                    radius_rule=propiedades["criterio_radios"],
                )
        if "support_declaration" in pieza:
            elemento["params"]["support_declaration"] = deepcopy(
                pieza["support_declaration"]
            )
        elemento["enums"] = {
            "PredefinedType": (
                "BEAM"
                if pieza["ifc_class"] == "IfcBeam"
                else "RAFTER"
                if pieza["role"] == "par"
                else "PURLIN"
                if pieza["role"] == "correa"
                else "MEMBER"
            )
        }
        elemento["psets"]["ARQ_EstructuraCubierta"] = {
            "Cubierta": modelo["id"],
            "Papel": pieza["role"],
            "Ancho": perfil["width"],
            "Canto": perfil["height"],
            "Densidad": perfil["density"],
        }
        superficie = secciones.perimetro(perfil) * largo + 2 * secciones.area(perfil)
        elemento["quantities"] = {
            "Length": largo,
            "CrossSectionArea": secciones.area(perfil),
            "GrossSurfaceArea": superficie,
            "NetSurfaceArea": superficie,
            "GrossVolume": volumen,
            "NetVolume": volumen,
            "GrossWeight": largo * secciones.masa_lineal(perfil),
            "NetWeight": largo * secciones.masa_lineal(perfil),
        }
        resultado.append(elemento)
    return resultado


def escribir_csv(modelo, ruta, apoyos=None):
    from . import cubiertas as C

    medicion = E.medir(modelo)
    columnas = (
        "registro",
        "papel",
        "material",
        "ancho",
        "canto",
        "densidad",
        "piezas",
        "longitud",
        "volumen",
        "masa",
        "perfil",
        "estado",
        "luz",
        "sigma",
        "fd",
        "aprovechamiento",
        "flecha",
        "flecha_limite",
        "motivo",
        "alcance",
    )
    from .escritura import abrir_atomico
    with abrir_atomico(ruta) as fichero:
        escritor = csv.DictWriter(fichero, fieldnames=columnas, delimiter=";")
        escritor.writeheader()
        escritor.writerows(
            {"registro": "barra", **fila} for fila in medicion["despiece"]
        )
        if modelo["structure"].get("verification"):
            from .estructura_modelo import verificar

            resultado = verificar(modelo, apoyos)
            for grupo in resultado["grupos"]:
                fila = {k: grupo[k] for k in columnas if k in grupo}
                fila.update(
                    registro="verificacion",
                    piezas=0,
                    longitud=0.0,
                    volumen=0.0,
                    masa=0.0,
                    alcance=resultado["alcance"],
                )
                escritor.writerow(fila)
        for papel, longitud in sorted(C.medir(modelo)["longitudes"].items()):
            escritor.writerow(
                {
                    "registro": "arista",
                    "papel": papel,
                    "piezas": 0,
                    "longitud": longitud,
                    "volumen": 0.0,
                    "masa": 0.0,
                }
            )
    return medicion

guardar_datos_bim = _xdata
