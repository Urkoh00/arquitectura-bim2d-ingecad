# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: lectura común de los recintos para las comprobaciones: puertas, ventanas, barridos, muebles y unidad.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Los recintos del dibujo con lo que los rodea, en una sola lectura.

La usan las superficies, la habitabilidad, el DB-SI, el DB-HS 3, el DB-SUA 9 y
el amueblado, para que todos vean el mismo modelo. No comprueba nada.

Cada recinto lleva sus huecos de paso y ventanas. Un hueco es de un recinto si
al cruzar la cara del muro, en el centro del vano, se pisa ese recinto.
``otro`` es el recinto del lado contrario; ``None``, si da al exterior o a un
sitio sin recinto. ``sin_suelo`` son las escaleras y los huecos de forjado que
lo pisan. Sin dependencias de Qt.
"""
from __future__ import annotations

import math

#: usos de recinto agrupados (sin tildes ni mayúsculas) por lo que son
GRUPOS = (
    ("baño", ("bano", "aseo", "ducha")),
    ("dormitorio", ("dormitorio", "habitacion", "alcoba")),
    ("cocina", ("cocina",)),
    ("estar", ("estar", "salon", "comedor", "sala de")),
    ("acceso", ("vestibulo", "recibidor", "portal", "entrada", "zaguan")),
    ("paso", ("pasillo", "distribuidor", "corredor", "rellano")),
    ("escalera", ("escalera",)),
    ("garaje", ("garaje", "aparcamiento", "cochera")),
    ("trastero", ("trastero", "despensa", "almacen")),
    ("lavadero", ("lavadero", "lavander", "tendedero")),
    ("despacho", ("despacho", "estudio", "juegos")),
)
SONDA = 0.02
#: tipos de unidad de uso y su rótulo
UNIDADES = {"vivienda": "Vivienda", "comun": "Zona común", "otro": "Otro uso"}


def llano(texto):
    import unicodedata

    return "".join(c for c in unicodedata.normalize("NFD", str(texto or "").casefold())
                   if unicodedata.category(c) != "Mn").strip()


def grupos(registro, por_uso=True):
    """Conjunto de grupos de uso del recinto («Salón-cocina» es estar y cocina)."""
    uso, nombre = llano(registro.get("use")), llano(registro.get("name"))
    texto = (uso or nombre) if por_uso or uso else nombre
    return {grupo for grupo, palabras in GRUPOS if any(p in texto for p in palabras)}


def _barrido(figura):
    """Sector que recorre la hoja de una puerta."""
    _tipo, centro, radio, inicio, final = figura
    amplitud = (final - inicio) % 360.0
    pasos = max(2, math.ceil(amplitud / 7.5))
    return [tuple(centro)] + [
        (centro[0] + radio * math.cos(math.radians(inicio + amplitud * i / pasos)),
         centro[1] + radio * math.sin(math.radians(inicio + amplitud * i / pasos)))
        for i in range(pasos + 1)]


def _puntos(muro, registro):
    """Centro del vano en cada cara y un punto justo detrás de ella."""
    s = float(registro["offset"]) + float(registro["width"]) / 2
    return [(tuple(muro.point(s, cara)), tuple(muro.point(s, cara + signo * SONDA)), signo)
            for cara, signo in ((muro.hi, 1), (muro.lo, -1))]


def leer(dibujo):
    """{'recintos', 'huecos', 'red', 'muros', 'construida', 'avisos', 'por_uso'} del dibujo.

    Recinto: id, registro (efectivo), sala, util (sin escalera, armarios ni
    huecos), nombre, grupos, unidad, huecos, muebles, handle y base. Hueco: id,
    registro, tipo, muro, recintos ({signo: recinto}), caras y barridos."""
    from . import cabinets as C
    from . import huecos_planta as HP
    from . import muebles, muebles_catalogo
    from . import openings as OP
    from . import particiones_virtuales as VP
    from . import space_envelope as SE
    from .architectural import metadata
    from .exchange import read_model, read_spaces
    from .frame import reconcile
    from .geom import polygon as P
    from .geom.bands import solve_records
    from .incidencias_ejecucion import registrar
    from .parameters_arq import general_options
    from .superficie_construida import medir
    from .superficies_calculo import useful_result

    muros, pilares, aberturas, _avisos = read_model(dibujo, strict=False)
    red = solve_records(muros, pilares, VP.read(dibujo))
    registros = dict(muros)
    opciones = general_options(dibujo)
    red_util = useful_result(None, pilares, records=muros, partitions=red.virtual_partitions)
    limites, armarios, suelo = SE.boundaries(dibujo), C.placed(dibujo), HP.leer(dibujo)
    salida, avisos = [], []
    for ident, m, entidad in read_spaces(dibujo):
        nombre = m.get("name") or "Recinto"
        try:
            sala, motivo = SE.outline(m, red, entidad)
            if sala is None:
                raise ValueError("dentro de un muro o pilar" if motivo == "muro" else "no está cerrado")
            efectivo = SE.effective(m, SE.resolve(m, sala, limites))
        except ValueError as error:
            avisos.append(f"Recinto {nombre}: {error}")
            continue
        util = SE.outline(m, red_util, entidad)[0] if red_util is not None else sala
        util = C.useful_by_criterion(util or sala, C.obstacles(dibujo, efectivo, sala, armarios),
                                     opciones.get("armarios_superficie_util", "computan"))
        util, escalera = HP.descontar(efectivo, util, suelo)
        salida.append({"id": ident, "registro": efectivo, "sala": sala, "util": util, "escalera": escalera,
                       "nombre": nombre, "grupos": grupos(m, opciones["usar_usos"]), "handle": entidad.dxf.handle,
                       "base": float(efectivo.get("base", 0.0)), "unidad": str(m.get("unidad_uso") or "").strip(),
                       "tipo_unidad": m.get("unidad_tipo") or "", "accesible": bool(m.get("unidad_accesible")),
                       "interior": (m.get("enclosure") or "interior") == "interior",
                       "caja": P.bbox(sala["pieces"]), "huecos": [], "muebles": [],
                       "sin_suelo": [c for c, *_ in HP.en_recinto(efectivo, sala, suelo)]})

    def recinto_en(punto, base, alto):
        for r in salida:
            x0, y0, x1, y1 = r["caja"]
            if (x0 <= punto[0] <= x1 and y0 <= punto[1] <= y1
                    and r["base"] - 0.30 < base + alto and base < r["base"] + float(r["registro"]["height"])
                    and P.point_in_polygon(punto, r["sala"]["outer"])
                    and not any(P.point_in_polygon(punto, h) for h in r["sala"]["holes"])):
                return r
        return None

    huecos = []
    for registro in aberturas:
        muro = red.specs.get(registro.get("wall_id"))
        if muro is None or registro.get("cabinet") or registro.get("cabinet_mode"):
            continue
        suelo_hueco = float(registros[muro.id].get("base", 0.0)) + float(registro.get("sill", 0.0))
        hueco = {"id": registro["id"], "registro": registro, "tipo": registro.get("type"), "muro": muro.id,
                 "base": suelo_hueco, "caras": {}, "recintos": {}, "barridos": []}
        for cara, dentro, signo in _puntos(muro, registro):
            hueco["caras"][signo] = cara
            hueco["recintos"][signo] = recinto_en(dentro, suelo_hueco, float(registro["height"]))
        if hueco["tipo"] == "door":
            try:
                hueco["barridos"] = [_barrido(f) for f in OP.plan_symbol(muro, registro) if f[0] == "arc"]
            except ValueError as error:
                registrar("planta_recintos.barrido", error, identificador=registro["id"])
        for signo, r in hueco["recintos"].items():
            if r is not None:
                r["huecos"].append((hueco, signo))
        huecos.append(hueco)
    for entidad in dibujo.modelspace():
        datos = metadata(entidad) or {}
        if datos.get("kind") != "furniture":
            continue
        try:
            datos = muebles_catalogo.validar(reconcile(entidad, datos))
            if datos["solo_2d"]:
                continue
            contorno = muebles.puntos_planta(datos, muebles_catalogo.contorno(datos))
        except ValueError as error:
            registrar("planta_recintos.mueble", error, identificador=datos.get("id"))
            continue
        piezas = P.convex_parts(contorno)
        for r in salida:
            if (r["base"] - 0.30 <= datos["base"] < r["base"] + float(r["registro"]["height"])
                    and P.overlap_area(piezas, r["sala"]["pieces"]) > 1e-6):
                r["muebles"].append({"datos": datos, "contorno": contorno})
    return {"recintos": salida, "huecos": huecos, "red": red, "muros": registros, "avisos": avisos,
            "por_uso": opciones["usar_usos"], "construida": medir(salida, red, registros)}


def otro(hueco, signo):
    """Recinto del lado contrario del hueco, o None."""
    return hueco["recintos"].get(-signo)


def al_exterior(hueco, signo):
    """El hueco ilumina y ventila desde fuera: exterior, o un recinto exterior del modelo."""
    vecino = otro(hueco, signo)
    return vecino is None or not vecino["interior"]


def obstaculos(recinto, *, barridos=True, muebles=True):
    """Lo que ocupa el suelo: escaleras, huecos del forjado, barridos de puertas y
    muebles apoyados a menos de 2 m de altura."""
    salida = list(recinto["sin_suelo"])
    if barridos:
        salida += [b for hueco, _signo in recinto["huecos"] for b in hueco["barridos"]]
    if muebles:
        salida += [m["contorno"] for m in recinto["muebles"]
                   if m["datos"]["base"] - recinto["base"] < 2.0 and m["datos"]["furniture_type"] != "bide"]
    return salida


def anchura_de_paso(recinto):
    """((anchura, longitud) entre paredes, la menor junto a una escalera o un hueco) o (None, None).

    La segunda puede ser un rincón sin uso al lado de la escalera: solo avisa."""
    from .geom import pasos

    sala = recinto["sala"]
    paredes = pasos.anchuras(sala["outer"], sala["holes"])
    if not paredes:
        return None, None
    junto = pasos.anchuras(sala["outer"], sala["holes"] + recinto["sin_suelo"]) if recinto["sin_suelo"] else []
    return paredes[0], junto[0] if junto and junto[0][0] < paredes[0][0] - 1e-3 else None


def unidades(modelo, tipo_edificio):
    """{nombre: {'tipo', 'accesible', 'recintos'}} de las unidades de uso.

    En una vivienda unifamiliar, o en una sola vivienda de un bloque, los
    recintos sin asignar son esa vivienda. En los demás edificios quedan bajo
    la clave vacía: hay que asignarlos con UNIDADUSO."""
    sola = tipo_edificio in ("ViviendaUnifamiliar", "ViviendaIndividualEnBloque")
    salida = {}
    for r in modelo["recintos"]:
        nombre, tipo = r["unidad"], r["tipo_unidad"]
        if not nombre and sola:
            nombre, tipo = "Vivienda", "vivienda"
        unidad = salida.setdefault(nombre, {"tipo": tipo if nombre else "", "accesible": False, "recintos": []})
        unidad["accesible"] = unidad["accesible"] or r["accesible"]
        unidad["recintos"].append(r)
    return salida
