# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: propone muebles contenidos en un recinto y los inserta juntos sin ocupar puertas ni otras piezas.
import unicodedata

from . import muebles, muebles_catalogo
from .architectural import metadata
from .geom import polygon
from .geom.soldadura import TOLERANCIA


def receta(uso):
    texto = "".join(
        c
        for c in unicodedata.normalize("NFD", str(uso).casefold())
        if unicodedata.category(c) != "Mn"
    )
    if "cocina" in texto:
        return ("modulo_bajo", "fregadero_doble", "placa_vitro", "frigorifico")
    if any(palabra in texto for palabra in ("bano", "aseo")):
        return ("inodoro", "mueble_lavabo", "ducha")
    if any(palabra in texto for palabra in ("lavander", "lavadero")):
        return ("lavadora", "termo")
    if "dormitorio" in texto:
        return ("cama_doble", "mesita", "armario_exento")
    if any(palabra in texto for palabra in ("salon", "comedor")):
        return ("sofa_2", "mesa_centro", "aparador")
    raise ValueError("El uso del recinto no tiene una propuesta de amueblado")


def caja(puntos, margen=0):
    x0 = min(p[0] for p in puntos) - margen
    y0 = min(p[1] for p in puntos) - margen
    x1 = max(p[0] for p in puntos) + margen
    y1 = max(p[1] for p in puntos) + margen
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def barridos(dibujo, base):
    """Cajas conservadoras del giro completo: pueden dejar más espacio, nunca menos."""
    from .geom.junctions import walls_from_records
    from . import openings

    registros = [metadata(e) for e in dibujo.modelspace() if metadata(e)]
    muros = [(r["id"], r) for r in registros if r.get("kind") == "wall"]
    anfitriones = {m.id: m for m in walls_from_records(muros)}
    zonas = []
    for registro in registros:
        if registro.get("kind") != "opening" or registro.get("type") != "door":
            continue
        anfitrion = anfitriones.get(registro.get("wall_id"))
        if anfitrion is None:
            raise ValueError(
                "Hay una puerta sin muro: revise el modelo antes de amueblar"
            )
        suelo = float(registro.get("base", 0))
        if (
            not suelo - TOLERANCIA
            <= base
            < suelo + float(registro["height"]) - TOLERANCIA
        ):
            continue
        for figura in openings.plan_symbol(anfitrion, registro):
            if figura[0] == "arc":
                _, centro, radio, _inicio, _final = figura
                zonas.append(
                    caja(
                        [
                            (centro[0] - radio, centro[1] - radio),
                            (centro[0] + radio, centro[1] + radio),
                        ],
                        0.04,
                    )
                )
            elif figura[0] == "poly":
                zonas.append(caja(figura[1], 0.04))
    return zonas


def proponer(dibujo, entidad):
    registro = metadata(entidad) or {}
    if registro.get("kind") != "space":
        raise ValueError("Seleccione un recinto del modelo")
    from . import bano_distribucion

    if bano_distribucion.es_accesible(registro.get("use", "")):
        return bano_distribucion.proponer(dibujo, entidad)
    exterior = [tuple(p) for p in entidad.get_points("xy")]
    interior = polygon.convex_parts(exterior)
    for isla in registro.get("islands", ()):
        interior = polygon.subtract(interior, isla)
    base = float(registro.get("base", 0))
    ocupadas = [polygon.convex_parts(zona) for zona in barridos(dibujo, base)]
    existentes = set()
    for otra in dibujo.modelspace():
        datos = metadata(otra) or {}
        cota = float(datos.get("base", 0))
        altura = float(datos.get("height", 0))
        if (
            cota >= base + registro["height"] - TOLERANCIA
            or cota + altura < base - TOLERANCIA
        ):
            continue
        if datos.get("kind") == "furniture":
            contorno = muebles.puntos_planta(datos, muebles_catalogo.contorno(datos))
            ocupadas.append(polygon.convex_parts(contorno))
            if datos.get("space_id") == registro["id"]:
                existentes.add(datos["furniture_type"])
        elif datos.get("kind") == "column" and otra.dxftype() == "LWPOLYLINE":
            ocupadas.append(
                polygon.convex_parts([tuple(p) for p in otra.get_points("xy")])
            )
    x0 = min(p[0] for p in exterior)
    y0 = min(p[1] for p in exterior)
    x1 = max(p[0] for p in exterior)
    y1 = max(p[1] for p in exterior)
    elegidas = []
    omitidas = []
    for tipo in receta(registro.get("use", "")):
        if tipo in existentes:
            omitidas.append((tipo, "Ya existe en el recinto"))
            continue
        elevacion = 0.9 if tipo == "placa_vitro" else 1.2 if tipo == "termo" else 0
        datos = {**muebles_catalogo.definicion(tipo), "base": base + elevacion}
        if elevacion + datos["height"] > registro["height"] + TOLERANCIA:
            omitidas.append((tipo, "No cabe en la altura del recinto"))
            continue
        encontrada = None
        for giro in (0, 90, 180, 270):
            datos["rotation"] = giro
            relativo = muebles.puntos_planta(
                {**datos, "position": (0, 0)}, muebles_catalogo.contorno(datos)
            )
            minimo_x = min(p[0] for p in relativo)
            minimo_y = min(p[1] for p in relativo)
            ancho = max(p[0] for p in relativo) - minimo_x
            fondo = max(p[1] for p in relativo) - minimo_y
            if ancho + 0.1 > x1 - x0 or fondo + 0.1 > y1 - y0:
                continue
            for indice in range(48):
                fraccion = (indice // 4) / 11
                borde = indice % 4
                x = x0 + 0.05 + fraccion * (x1 - x0 - ancho - 0.1)
                y = y0 + 0.05 + fraccion * (y1 - y0 - fondo - 0.1)
                if borde == 0:
                    y = y0 + 0.05
                elif borde == 1:
                    y = y1 - fondo - 0.05
                elif borde == 2:
                    x = x0 + 0.05
                else:
                    x = x1 - ancho - 0.05
                punto = (x - minimo_x, y - minimo_y)
                contorno = muebles.puntos_planta(
                    {**datos, "position": punto}, muebles_catalogo.contorno(datos)
                )
                piezas = polygon.convex_parts(contorno)
                superficie = sum(abs(polygon.area(p)) for p in piezas)
                if (
                    abs(polygon.overlap_area(piezas, interior) - superficie)
                    > TOLERANCIA
                ):
                    continue
                # Se añade una separación de 2 cm entre muebles, sin atribuirle valor normativo.
                reserva = polygon.convex_parts(caja(contorno, 0.02))
                if any(
                    polygon.overlap_area(reserva, zona) > TOLERANCIA
                    for zona in ocupadas
                ):
                    continue
                encontrada = (punto, dict(datos))
                ocupadas.append(reserva)
                break
            if encontrada:
                break
        if encontrada:
            elegidas.append(encontrada)
        else:
            omitidas.append(
                (tipo, "No cabe sin invadir límites, puertas u otros muebles")
            )
    return {"recinto_id": registro["id"], "colocadas": elegidas, "omitidas": omitidas}


def amueblar(ctx, punto):
    """Busca el recinto de la planta activa y aplica la propuesta en un solo Deshacer."""
    from core.layers import NewLayerCommand
    from .compat import require_document
    from .levels import load
    from .level_layers import RouteLevels
    from .transactions import SafeArchitecturalCommand

    documento = require_document(ctx)
    catalogo = load(documento)
    nivel = next(n for n in catalogo["levels"] if n["id"] == catalogo["active"])
    candidatos = []
    for entidad in documento.doc.modelspace():
        datos = metadata(entidad) or {}
        if datos.get("kind") != "space" or entidad.dxftype() != "LWPOLYLINE":
            continue
        if abs(float(datos.get("base", 0)) - nivel["elevation"]) > TOLERANCIA:
            continue
        contorno = [tuple(p) for p in entidad.get_points("xy")]
        if polygon.point_in_polygon(punto, contorno) and not any(
            polygon.point_in_polygon(punto, isla) for isla in datos.get("islands", ())
        ):
            candidatos.append(entidad)
    if len(candidatos) != 1:
        raise ValueError(
            "El punto debe identificar un único recinto de la planta activa"
        )
    informe = proponer(documento.doc, candidatos[0])
    if not informe["colocadas"]:
        return informe
    ordenes = []
    if muebles.CAPA not in documento.doc.layers:
        ordenes.append(NewLayerCommand(muebles.CAPA, color=6))
    ordenes.extend(
        muebles.CrearMueble(posicion, datos) for posicion, datos in informe["colocadas"]
    )
    ordenes.append(RouteLevels())
    ctx.execute(SafeArchitecturalCommand("ARQ amueblar recinto", ordenes))
    return informe
