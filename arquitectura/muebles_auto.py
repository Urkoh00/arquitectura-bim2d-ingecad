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


def barridos(dibujo, base, planta=None, altura=0, *, registros=None):
    """Reserva conservadora: círculo completo de giro y piezas de la hoja."""
    from .amueblado_limites import cajas_puertas

    if registros is None:
        registros = [registro for registro in map(metadata, dibujo.modelspace()) if registro]
    return cajas_puertas(dibujo, registros, base, planta, altura, True, 0.04)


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
    from .amueblado_limites import nivel_id, solapa_altura
    from .frame import reconcile
    from .levels import load
    from .wall_constraints import resolve

    catalogo = load(dibujo)
    planta = nivel_id(dibujo, registro, catalogo)
    if planta is None:
        raise ValueError("El recinto no tiene una planta identificable")
    nivel = next(n for n in catalogo['levels'] if n['id'] == planta)
    # La instantánea pertenece a esta propuesta; otra orden vuelve a leer el dibujo actual.
    entidades = [(otra, metadata(otra) or {}) for otra in dibujo.modelspace()]
    registros = [datos for _otra, datos in entidades if datos]
    ocupadas = [polygon.convex_parts(zona) for zona in barridos(
        dibujo, base, planta, registro["height"], registros=registros)]
    existentes = set()
    for otra, datos in entidades:
        if datos.get('kind') == 'furniture':
            if nivel_id(dibujo, datos, catalogo) != planta:
                continue
            datos = reconcile(otra, datos)
        elif datos.get('kind') == 'column':
            datos = resolve(reconcile(otra, datos), catalogo, dibujo)
        cota = float(datos.get("base", 0))
        altura = float(datos.get("height", 0))
        if not solapa_altura(base, registro['height'], cota, altura):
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
    cajas_ocupadas = [polygon.bbox(zona) for zona in ocupadas]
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
        datos = {**muebles_catalogo.definicion(tipo), "base": base + elevacion,
                 "level_id": planta, "level": nivel['name']}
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
                caja_reserva = polygon.bbox(reserva)
                if any(
                    not polygon.boxes_apart(caja_reserva, caja_zona)
                    and polygon.overlap_area(reserva, zona) > TOLERANCIA
                    for zona, caja_zona in zip(ocupadas, cajas_ocupadas)
                ):
                    continue
                encontrada = (punto, dict(datos))
                ocupadas.append(reserva)
                cajas_ocupadas.append(caja_reserva)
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
        from .amueblado_limites import nivel_id
        if nivel_id(documento.doc, datos, catalogo) != nivel['id']:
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
