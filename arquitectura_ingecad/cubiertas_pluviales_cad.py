# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: dibuja y exporta la misma red derivada, con medición y CSV de tributarias.
import csv
import math
from copy import deepcopy

from . import cubiertas_pluviales as P
from .architectural import guardar_datos_bim as _xdata
from .geom import pluviales as G

RED = "roof_drainage"
CUADRO = "roof_drainage_schedule"
ETIQUETA = "roof_drainage_tag"
NOMBRES = {"canalon": "Canalón", "bajante": "Bajante", "cazoleta": "Cazoleta"}
#: Clase y tipo IFC4 de cada pieza (v1.49.53; antes, IfcBuildingElementProxy): IngeTrazo los
#: admite y así los leen como red de saneamiento los programas de instalaciones.
CLASES = {"canalon": ("IfcPipeSegment", "GUTTER"), "bajante": ("IfcPipeSegment", "RIGIDSEGMENT"),
          "cazoleta": ("IfcWasteTerminal", "ROOFDRAIN")}


def punto_global(modelo, punto, elevacion):
    return [
        punto[0] + modelo["origin_xy"][0],
        punto[1] + modelo["origin_xy"][1],
        punto[2] + modelo["base_offset"] + elevacion,
    ]


def dibujar(espacio, fuente, modelo, elevacion):
    if not (modelo.get("representation") or {}).get("pluviales", True):
        return []
    entidades = []
    for pieza in P.generar(modelo):
        a = punto_global(modelo, pieza["a"], elevacion)
        b = punto_global(modelo, pieza["b"], elevacion)
        atributos = {"layer": fuente.dxf.layer, "color": 4}
        if pieza["role"] == "canalon":
            entidad = espacio.add_line(a, b, dxfattribs=atributos)
        else:
            entidad = espacio.add_circle(a, pieza["diameter_mm"] / 2000, dxfattribs=atributos)
        registro = {
            "kind": RED,
            "schema": 1,
            "id": pieza["id"],
            "derived": True,
            "roof_id": modelo["id"],
            "level_id": modelo["level_id"],
            "role": pieza["role"],
            "reference": pieza["reference"],
        }
        entidades.append(_xdata(espacio, entidad, registro))
    config = modelo.get("drainage")
    if config and config["enabled"]:
        resumen = P.medir(modelo)
        for indice, colector in enumerate(resumen["tributarias"], 1):
            a, b = colector["a"], colector["b"]
            largo = math.dist(a, b)
            if largo <= 0:
                # Una cazoleta: la etiqueta, junto a ella.
                a, b = a, [a[0] + 0.3, a[1]]
                largo = 0.3
            punto = [
                (a[0] + b[0]) / 2 - (b[1] - a[1]) / largo * 0.3 + modelo["origin_xy"][0],
                (a[1] + b[1]) / 2 + (b[0] - a[0]) / largo * 0.3 + modelo["origin_xy"][1],
            ]
            entidad = espacio.add_text(
                "C" + str(indice),
                dxfattribs={
                    "layer": fuente.dxf.layer,
                    "color": 4,
                    "height": 0.15,
                    "insert": punto,
                },
            )
            entidades.append(
                _xdata(
                    espacio,
                    entidad,
                    {
                        "kind": ETIQUETA,
                        "schema": 1,
                        "roof_id": modelo["id"],
                        "derived": True,
                        "reference": colector["reference"],
                    },
                )
            )
    if config and config["enabled"] and config["table_insert"] is not None:
        resumen = P.medir(modelo)
        x, y = [modelo["origin_xy"][i] + config["table_insert"][i] for i in range(2)]
        lineas = ["EVACUACIÓN DE PLUVIALES", "Papel | piezas | longitud real (m)"]
        if resumen["estado"] == "pendiente":
            lineas.append("PENDIENTE DE RESOLVER — sin DN ni sección dimensionada")
            lineas.extend(resumen["avisos"])
        for fila in resumen["despiece"]:
            texto = f"{fila['papel']} | {fila['piezas']} | {fila['longitud']:.3f}"
            if config["table_include_bim"]:
                texto += f" | {fila['seccion']} DN {fila['diametro_mm']} | {fila['material']}"
            lineas.append(texto)
        if config["table_include_bim"]:
            lineas.append(f"i={config['intensity']:g} mm/h; preajuste {config['preset']}")
            for indice, fila in enumerate(resumen["tributarias"], 1):
                lineas.append(
                    f"C{indice} {fila['role']}: {fila['area']:.3f} m²; "
                    f"corregida {fila['area_corrected']:.3f} m²"
                )
        lineas.append(f"Pendiente de canalones: {config['slope_pct']:g}%")
        bajantes = [p for p in P.generar(modelo) if p["role"] == "bajante"]
        for numero, pieza in enumerate(bajantes, 1):
            punto = punto_global(modelo, pieza["a"], elevacion)
            lineas.append(f"B{numero}: X={punto[0]:.3f}; Y={punto[1]:.3f}; cota={punto[2]:+.3f} m")
        for indice, texto in enumerate(lineas):
            entidad = espacio.add_text(
                texto,
                dxfattribs={
                    "layer": fuente.dxf.layer,
                    "height": 0.15,
                    "insert": [x, y - 0.25 * indice],
                },
            )
            entidades.append(
                _xdata(
                    espacio,
                    entidad,
                    {
                        "kind": CUADRO,
                        "schema": 1,
                        "roof_id": modelo["id"],
                        "derived": True,
                    },
                )
            )
    return entidades


def elementos(modelo, nivel):
    from .exchange import crear_elemento as _element

    resultado = []
    config = modelo.get("drainage")
    for pieza in P.generar(modelo):
        a = punto_global(modelo, pieza["a"], nivel["elevation"])
        b = punto_global(modelo, pieza["b"], nivel["elevation"])
        papel = pieza["role"]
        if papel == "canalon":
            caras, volumen = G.canalon(a, b, pieza["sizing"], pieza["wall"])
            diametro = pieza["sizing"]["diametro_mm"]
            seccion = pieza["sizing"]["seccion"]
        else:
            diametro = pieza["diameter_mm"]
            seccion = "circular"
            caras, volumen = G.tubo(a, b[2], diametro, pieza["wall"], papel == "cazoleta")
        largo = math.dist(a, b) if papel != "cazoleta" else 0.12
        registro = {
            "name": NOMBRES[papel],
            "height": max(p[2] for c, _ in caras for p in c)
            - min(p[2] for c, _ in caras for p in c),
            "base": min(p[2] for c, _ in caras for p in c),
            "material": pieza["material"],
            "type_name": f"{NOMBRES[papel]} {seccion} DN {diametro} "
            f"pared {pieza['wall']!r} m; {pieza['material']}",
        }
        elemento = _element(
            pieza["id"],
            CLASES[papel][0],
            registro,
            caras,
            volumen,
            0.0,
            nivel["name"],
        )
        elemento["level_id"] = modelo["level_id"]
        elemento["params"].update(
            derived=True,
            roof_id=modelo["id"],
            role=papel,
            reference=deepcopy(pieza["reference"]),
            axis={"start": a, "end": b},
            diameter_mm=diametro,
            section=seccion,
            wall=pieza["wall"],
            drainage=True,
            hidden=pieza.get("hidden", False),
        )
        elemento["enums"] = {"PredefinedType": CLASES[papel][1]}
        elemento["quantities"] = {
            "Length": largo,
            "NetVolume": volumen,
            "GrossVolume": volumen,
        }
        elemento["psets"]["ARQ_Pluviales"] = {
            "Papel": NOMBRES[papel],
            "Cubierta": modelo["id"],
            "SuperficieTributaria": pieza["area"],
            "Intensidad": config["intensity"],
            "SuperficieCorregida": pieza["area"] * config["intensity"] / 100,
            "DiametroNominal": diametro,
            "Seccion": seccion,
            "PendienteProyecto": config["slope_pct"],
            "Preajuste": config["preset"],
        }
        if papel == "cazoleta":
            elemento["psets"]["ARQ_Pluviales"]["SuperficieFiltro"] = pieza["filter_area_m2"]
        resultado.append(elemento)
    return resultado


def escribir_csv(modelo, ruta):
    medicion = P.medir(modelo)
    columnas = (
        "registro",
        "colector",
        "referencia",
        "papel",
        "seccion",
        "diametro_mm",
        "material",
        "piezas",
        "longitud",
        "superficie",
        "superficie_corregida",
        "preajuste",
        "intensidad",
        "x",
        "y",
        "cota_relativa",
        "nivel_id",
        "pendiente_pct",
        "identificador",
    )
    from .escritura import abrir_atomico

    with abrir_atomico(ruta) as fichero:
        escritor = csv.DictWriter(fichero, fieldnames=columnas, delimiter=";")
        escritor.writeheader()
        if medicion["estado"] == "pendiente":
            escritor.writerow({"registro": "pendiente", "referencia": " | ".join(medicion["avisos"])})
        for numero, pieza in enumerate((p for p in P.generar(modelo) if p["role"] == "bajante"), 1):
            punto = punto_global(modelo, pieza["a"], 0)
            escritor.writerow(
                {
                    "registro": "posicion_bajante",
                    "colector": f"B{numero}",
                    "identificador": pieza["id"],
                    "nivel_id": modelo["level_id"],
                    "x": punto[0],
                    "y": punto[1],
                    "cota_relativa": punto[2],
                    "pendiente_pct": modelo["drainage"]["slope_pct"],
                }
            )
        for fila in medicion["despiece"]:
            escritor.writerow({"registro": "pieza", **fila})
        for indice, fila in enumerate(medicion["tributarias"], 1):
            escritor.writerow(
                {
                    "registro": "tributaria",
                    "colector": "C" + str(indice),
                    "referencia": P.clave_referencia(fila["reference"]),
                    "papel": fila["role"],
                    "superficie": fila["area"],
                    "superficie_corregida": fila["area_corrected"],
                    "preajuste": medicion["preajuste"],
                    "intensidad": medicion["intensidad"],
                }
            )
            for tramo in fila["segments"]:
                escritor.writerow(
                    {
                        "registro": "tramo",
                        "colector": "C" + str(indice),
                        "referencia": P.clave_referencia(tramo["reference"]),
                        "papel": fila["role"],
                        "seccion": tramo["sizing"]["seccion"],
                        "diametro_mm": tramo["sizing"]["diametro_mm"],
                        "superficie": tramo["area"],
                        "superficie_corregida": tramo["sizing"]["area_corregida"],
                        "preajuste": medicion["preajuste"],
                        "intensidad": medicion["intensidad"],
                        "longitud": tramo["length"],
                    }
                )
    return medicion

guardar_datos_bim = _xdata
