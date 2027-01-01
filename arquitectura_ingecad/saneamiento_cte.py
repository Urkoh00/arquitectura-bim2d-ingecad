# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba las aguas residuales del modelo (DB-HS 5): desagües, bajantes, ventilación y colector.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Filas de aguas residuales del panel. Las tablas están en ``saneamiento_hs5``; las bajantes, en ``bajantes``.

Cada cuarto con aparatos va a la bajante más cercana de su planta. El modelo no
dibuja los ramales: las distancias se miden en línea recta y solo se dan por
buenas si también lo sería un trazado en escuadra.
"""
from __future__ import annotations
from .indice_orden import entidades as entidades_de_orden

import math

from . import bajantes as BA
from . import saneamiento_hs5 as HS
from .cumplimiento import cantidad_comprobada as _cuantos, numero_comprobado as _num, detalle, fila, peor

ARTICULO = "DB-HS 5, "
SIFONES = (("Sin declarar", ""), ("Un sifón por aparato", "individual"), ("Bote sifónico en baños y aseos", "bote"))
DESCARGA = (("Sin declarar", ""), ("Cisterna", "cisterna"), ("Fluxómetro", "fluxometro"))
EVACUACION = (("Sin declarar", ""), ("Separativo", "separativo"), ("Mixto", "mixto"))
COLOCACION = (("Sin declarar", ""), ("Colgado", "colgado"), ("Enterrado", "enterrado"))
ADOPTADO = (("Sin declarar", ""), *((f"{d} mm", str(d)) for _l, d in HS.COLECTORES))
DEFECTOS = {"sifones": "", "descarga": "", "evacuacion": "", "colocacion": "", "pendiente": None, "colector": "",
            "bajo_acometida": "", "bombas": None}
#: {mueble del catálogo: aparatos de la tabla 4.1}
MUEBLES = {"inodoro": (HS.INODORO,), "inodoro_suspendido": (HS.INODORO,), "inodoro_accesible": (HS.INODORO,),
           "lavabo": (HS.LAVABO,), "mueble_lavabo": (HS.LAVABO,), "doble_lavabo": (HS.LAVABO, HS.LAVABO),
           "lavabo_accesible": (HS.LAVABO,), "bide": (HS.BIDE,), "ducha": (HS.DUCHA,), "ducha_accesible": (HS.DUCHA,),
           "banera": (HS.BANERA,), "banera_hidromasaje": (HS.BANERA,), "fregadero": (HS.FREGADERO,),
           "fregadero_doble": (HS.FREGADERO,), "lavadero": (HS.LAVADERO,), "lavavajillas": (HS.LAVAVAJILLAS,),
           "lavadora": (HS.LAVADORA,)}
A_BAJANTE, BOTE_BAJANTE, AL_BOTE, MANGUETON = 4.00, 2.00, 2.50, 1.00     # 3.3.1.2, m
AL_BOTE_VAN = (HS.LAVABO, HS.BIDE, HS.DUCHA, HS.BANERA)
PENDIENTE_MINIMA = {"colgado": 1.0, "enterrado": 2.0}                    # 3.3.1.4, %
PENDIENTE_RAMAL = 2.0              # la menor de 3.3.1.2: toma la columna del 2 % de la tabla 4.3
PLANTA_LARGA = 15                  # 3.3.3.2: conexión de la ventilación secundaria en cada planta
RAMAL_LARGO = 5.00                 # 3.3.3.1 y 3.3.3.3, m
PROLONGACION = {False: 1.30, True: 2.00}                                 # 3.3.3.1.2, m
BOMBAS = 2                         # 3.3.2.1.2
ORDEN = ("primaria", "secundaria", "terciaria")


def _sanitarios(dibujo, modelo):
    """[{'tipos', 'punto', 'contorno', 'base', 'recinto', 'handle'}] de los aparatos con desagüe, también los de solo planta."""
    from . import muebles, muebles_catalogo
    from .architectural import metadata
    from .fases import fase
    from .frame import reconcile
    from .geom import polygon as P

    salida, avisos = [], []
    for entidad in entidades_de_orden(dibujo):
        datos = metadata(entidad) or {}
        if datos.get("kind") != "furniture" or datos.get("furniture_type") not in MUEBLES:
            continue
        if fase(datos, estricta=False) == "demoler":
            continue
        try:
            datos = muebles_catalogo.validar(reconcile(entidad, datos))
            contorno = muebles.puntos_planta(datos, muebles_catalogo.contorno(datos))
        except ValueError as error:
            avisos.append(f"Aparato ({entidad.dxf.handle}): {error}")
            continue
        piezas, base = P.convex_parts(contorno), float(datos["base"])
        dentro = [(P.overlap_area(piezas, r["sala"]["pieces"]), i) for i, r in enumerate(modelo["recintos"])
                  if r["base"] - 0.30 <= base < r["base"] + float(r["registro"]["height"])]
        solape, i = max(dentro, default=(0.0, -1))
        salida.append({"tipos": MUEBLES[datos["furniture_type"]], "contorno": contorno, "base": base,
                       "punto": tuple(math.fsum(p[k] for p in contorno) / len(contorno) for k in (0, 1)),
                       "recinto": modelo["recintos"][i] if solape > 1e-6 else None, "handle": entidad.dxf.handle})
    return salida, avisos


def red(dibujo, modelo, unidades, datos):
    """Cuartos con aparatos, sus UD y la bajante de cada uno."""
    from .fases import fase

    sanitarios, avisos = _sanitarios(dibujo, modelo)
    bajantes = [{"datos": d, "handle": h, "cuartos": []} for d, h in BA.del_dibujo(dibujo, avisos)
                if fase(d, estricta=False) != "demoler"]
    privados = {r["id"] for u in unidades.values() if u["tipo"] == "vivienda" for r in u["recintos"]}
    cuartos, sueltos = {}, []
    for s in sanitarios:
        if s["recinto"] is None:
            sueltos.append(s)
        else:
            cuartos.setdefault(s["recinto"]["id"], {"recinto": s["recinto"], "aparatos": []})["aparatos"].append(s)
    salida = []
    for cuarto in cuartos.values():
        r = cuarto["recinto"]
        tipos = [t for s in cuarto["aparatos"] for t in s["tipos"]]
        cuarto.update(publico=r["id"] not in privados, tipos=tipos)
        cuarto["ud"] = HS.unidades(tipos, cuarto["publico"], datos["descarga"] == "fluxometro")
        cuarto["desague"] = max((HS.aparato(t, cuarto["publico"]) or HS.aparato(t, False))[1] for t in tipos)
        referencia = next((s["punto"] for s in cuarto["aparatos"] if HS.INODORO in s["tipos"]), None) or tuple(
            math.fsum(s["punto"][k] for s in cuarto["aparatos"]) / len(cuarto["aparatos"]) for k in (0, 1))
        cerca = [(math.dist(referencia, b["datos"]["position"]), i) for i, b in enumerate(bajantes)
                 if BA.plantas(b["datos"], [r["base"]])]
        cuarto["bajante"] = bajantes[min(cerca)[1]] if cerca else None
        if cerca:
            cuarto["bajante"]["cuartos"].append(cuarto)
        try:
            cuarto["ramal"] = HS.ramal(cuarto["ud"], PENDIENTE_RAMAL, cuarto["desague"])
        except HS.CapacidadFueraDeTabla:
            cuarto["ramal"] = None
        salida.append(cuarto)
    for r in modelo["recintos"]:
        if r["id"] not in cuartos and r["interior"] and r["grupos"] & {"baño", "cocina", "lavadero"}:
            avisos.append(f"{_nombre(r)}: sin aparatos dibujados")
    if sueltos:
        avisos.append(f"{_cuantos(len(sueltos), 'aparato', 'aparatos')} fuera de los recintos: no entran en el cálculo")
    return {"cuartos": salida, "bajantes": bajantes, "avisos": avisos, "plantas": len(modelo["construida"])}


def _nombre(r):
    return r["nombre"] + (f" ({r['unidad']})" if r["unidad"] else "") + f", cota {_num(r['base'])} m"


def _distancia(punto, contorno):
    """(al centro del aparato, al punto más cercano de su contorno)."""
    centro = tuple(math.fsum(p[k] for p in contorno) / len(contorno) for k in (0, 1))
    cerca = math.inf
    for (ax, ay), (bx, by) in zip(contorno, contorno[1:] + contorno[:1]):
        dx, dy = bx - ax, by - ay
        largo = dx * dx + dy * dy
        t = 0.0 if largo < 1e-18 else min(1.0, max(0.0, ((punto[0] - ax) * dx + (punto[1] - ay) * dy) / largo))
        cerca = min(cerca, math.hypot(ax + t * dx - punto[0], ay + t * dy - punto[1]))
    return math.dist(punto, centro), cerca


def _desague(tipo, centro, cerca, en_bano, sifones):
    """(estado, texto) de un aparato según 3.3.1.2, o None si no hay distancia que comprobar."""
    medida = f"{tipo} a {_num(centro)} m"
    if tipo == HS.INODORO:
        if HS.seguro(centro, MANGUETON) == "CUMPLE":
            return "CUMPLE", medida
        return "REVISAR", f"{medida}: el manguetón no puede pasar de 1,00 m si no se da al tubo la pendiente necesaria"
    if en_bano and tipo in AL_BOTE_VAN and sifones != "individual":
        if not sifones:
            return "PENDIENTE", f"{medida}: declare en DATOSCTE si hay sifones individuales o bote sifónico"
        if cerca > BOTE_BAJANTE + AL_BOTE:
            return "INCUMPLE", f"{medida}: no hay sitio para el bote (2,00 m a la bajante y 2,50 m al aparato)"
        return "REVISAR", f"{medida}: sitúe el bote a 2,00 m o menos de la bajante y a 2,50 m o menos del aparato"
    if tipo not in (HS.FREGADERO, HS.LAVADERO, HS.LAVABO, HS.BIDE):
        return None
    if cerca > A_BAJANTE:
        return "INCUMPLE", f"{medida} (máximo 4,00)"
    if HS.seguro(centro, A_BAJANTE) == "CUMPLE":
        return "CUMPLE", medida
    return "REVISAR", f"{medida} en línea recta: compruebe que el recorrido no pasa de 4,00 m"


def desagues(red_, datos):
    lineas, estados = [detalle(a, "PENDIENTE") for a in red_["avisos"]], ["PENDIENTE"] * len(red_["avisos"])
    for c in red_["cuartos"]:
        ramal = f"ramal de {c['ramal']} mm" if c["ramal"] else "ramal fuera de la tabla 4.3: divídalo"
        cabeza = f"{_nombre(c['recinto'])}: {c['ud']} UD, {ramal}"
        asas = [s["handle"] for s in c["aparatos"]]
        if c["bajante"] is None:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{cabeza}; su planta no tiene bajante (BAJANTEARQ)", "PENDIENTE", asas))
            continue
        propios, textos = ["CUMPLE"] if c["ramal"] else ["REVISAR"], []
        for s in c["aparatos"]:
            medidas = _distancia(c["bajante"]["datos"]["position"], s["contorno"])
            for tipo in dict.fromkeys(s["tipos"]):
                r = _desague(tipo, *medidas, HS.INODORO in c["tipos"] or "baño" in c["recinto"]["grupos"], datos["sifones"])
                if r:
                    propios.append(r[0])
                    textos.append(r[1])
        estados.append(peor(propios))
        lineas.append(detalle(f"{cabeza}; a {c['bajante']['datos']['name']}" + "".join("; " + t for t in textos),
                              peor(propios), [*asas, c["bajante"]["handle"]]))
    return fila("hs5_residuales_desagues", "DB-HS", "HS 5 · Desagües de los aparatos", ARTICULO + "3.3.1.2 y tablas 4.1 y 4.3",
                peor(estados), valor=_cuantos(len(red_["cuartos"]), "cuarto con aparatos", "cuartos con aparatos"),
                limite="inodoro 1,00 m; lavabo, bidé, fregadero y lavadero 4,00 m", detalle=lineas,
                alcance="Distancias del centro de cada aparato a la bajante más cercana de su planta, sin mirar qué hay en medio. "
                        "Ramales con la columna del 2 %. No comprueba pendientes, rebosaderos ni registros")


def _necesario(b, plantas):
    """(diámetro o None, UD, UD de la planta con más, ¿depende de cómo se unan los ramales?)."""
    por_planta = {}
    for c in b["cuartos"]:
        por_planta.setdefault(c["recinto"]["base"], []).append(c["ud"])
    ud = sum(c["ud"] for c in b["cuartos"])
    juntos, sueltos = max(map(sum, por_planta.values())), max(c["ud"] for c in b["cuartos"])
    minimo = max((c["ramal"] or 0) for c in b["cuartos"])
    salida = []
    for por_ramal in (juntos, sueltos):
        try:
            salida.append(HS.bajante(ud, por_ramal, plantas, minimo))
        except HS.CapacidadFueraDeTabla:
            salida.append(None)
    return salida[0], salida[1], ud, juntos


def _sin_bajantes(red_, clave, exigencia, articulo):
    return fila(clave, "DB-HS", exigencia, ARTICULO + articulo, "PENDIENTE",
                detalle=[detalle("No hay bajantes de residuales en el modelo: dibújelas con BAJANTEARQ", "PENDIENTE")])


def de_bajantes(red_, datos, cotas):
    comun = ("hs5_residuales_bajantes", "HS 5 · Bajantes de aguas residuales", "4.1.2 y tabla 4.4")
    if not red_["bajantes"]:
        return _sin_bajantes(red_, *comun)
    lineas, estados = [], []
    if not datos["descarga"] and any(HS.INODORO in c["tipos"] for c in red_["cuartos"]):
        estados.append("PENDIENTE")
        lineas.append(detalle("Declare en DATOSCTE si los inodoros llevan cisterna o fluxómetro; se calcula con cisterna", "PENDIENTE"))
    if red_["avisos"]:
        estados.append("PENDIENTE")
        lineas.append(detalle("Hay aparatos sin contar: vea la fila «Desagües de los aparatos»", "PENDIENTE"))
    for b in red_["bajantes"]:
        d, n = b["datos"], len(BA.plantas(b["datos"], cotas))
        if not b["cuartos"]:
            estado, texto = "REVISAR", f"{d['name']}: ningún cuarto con aparatos le queda más cerca que a otra"
        else:
            juntos, sueltos, ud, por_ramal = _necesario(b, n)
            texto = f"{d['name']}: {_cuantos(n, 'planta', 'plantas')}, {ud} UD, hasta {por_ramal} por planta; "
            if sueltos is None:
                estado, texto = "INCUMPLE", texto + "supera la tabla 4.4: reparta los cuartos entre más bajantes"
            elif d["diameter"] < sueltos:
                estado, texto = "INCUMPLE", texto + f"necesita {sueltos} mm y tiene {d['diameter']}"
            elif juntos is None or d["diameter"] < juntos:
                estado = "REVISAR"
                texto += (f"con {d['diameter']} mm basta si cada cuarto tiene su ramal; si los de una planta comparten uno, "
                          + (f"necesita {juntos} mm" if juntos else "supera la tabla 4.4"))
            else:
                estado, texto = "CUMPLE", texto + f"necesita {juntos} mm y tiene {d['diameter']}"
        estados.append(estado)
        lineas.append(detalle(texto, estado, [b["handle"]]))
    return fila(comun[0], "DB-HS", comun[1], ARTICULO + comun[2], peor(estados),
                valor=_cuantos(len(red_["bajantes"]), "bajante", "bajantes"), limite="tabla 4.4", detalle=lineas,
                alcance="Bajantes verticales, sin desviaciones. UD de uso privado solo en las viviendas. Ninguna puede ser menor que los ramales que recibe")


def _ventilacion(b, red_, cotas):
    """(estado, texto) de la ventilación de una bajante."""
    d, plantas = b["datos"], red_["plantas"]
    n = len(BA.plantas(d, cotas))
    tipo, textos, estados = d["ventilation"], [], []
    if tipo == "aireacion":
        valvulas = 1 if plantas <= 5 else math.ceil(plantas / 4)
        return "REVISAR", (f"{d['name']}: válvulas de aireación, {valvulas} para {_cuantos(plantas, 'planta', 'plantas')}; "
                           "compruebe que el diseño las justifica (3.3.3.4)")
    necesario, _s, ud, _p = _necesario(b, n) if b["cuartos"] else (None, None, 0, 0)
    sobredimensionada = necesario is not None and d["diameter"] > necesario
    distancias = [_distancia(d["position"], s["contorno"]) for c in b["cuartos"] for s in c["aparatos"]]
    largo = any(cerca >= RAMAL_LARGO for _c, cerca in distancias)
    dudoso = not largo and any(HS.seguro(centro, RAMAL_LARGO) != "CUMPLE" for centro, _c in distancias)
    pide = HS.ventilacion_necesaria(plantas, sobredimensionada, largo)
    if ORDEN.index(tipo) < ORDEN.index(pide):
        motivo = ("hay ramales de más de 5 m" if largo else _cuantos(plantas, "planta", "plantas"))
        estados.append("INCUMPLE")
        textos.append(f"necesita ventilación {pide} ({motivo}) y tiene {tipo}")
    elif dudoso and tipo != "terciaria":
        estados.append("REVISAR")
        textos.append(f"ventilación {tipo}: compruebe que ningún ramal pasa de 5 m; si pasa, hace falta la terciaria")
    else:
        estados.append("CUMPLE")
        textos.append(f"ventilación {tipo}")
    if tipo != "primaria":
        cada_planta = plantas >= PLANTA_LARGA
        try:
            columna = HS.columna_de_ventilacion(d["diameter"], ud, d["rise"], cada_planta)
            textos.append(f"columna de {columna} mm o más, unida en {'cada planta' if cada_planta else 'plantas alternas'}")
        except HS.CapacidadFueraDeTabla as error:
            estados.append("REVISAR")
            textos.append(str(error))
    minimo = PROLONGACION[d["walkable"]]
    bien = d["extension"] >= minimo - 1e-6
    estados.append("CUMPLE" if bien else "INCUMPLE")
    textos.append(f"sale {_num(d['extension'])} m sobre la cubierta{' transitable' if d['walkable'] else ''}"
                  + ("" if bien else f" (mínimo {_num(minimo)})"))
    return peor(estados), f"{d['name']}: " + "; ".join(textos)


def ventilacion(red_, cotas):
    comun = ("hs5_residuales_ventilacion", "HS 5 · Ventilación de las bajantes", "3.3.3, 4.4 y tablas 4.10 y 4.11")
    if not red_["bajantes"]:
        return _sin_bajantes(red_, *comun)
    pares = [(*_ventilacion(b, red_, cotas), b["handle"]) for b in red_["bajantes"]]
    return fila(comun[0], "DB-HS", comun[1], ARTICULO + comun[2], peor([e for e, _t, _h in pares]),
                valor=_cuantos(red_["plantas"], "planta", "plantas"), limite="sobre la cubierta, 1,30 m; transitable, 2,00 m",
                detalle=[detalle(t, e, [h]) for e, t, h in pares],
                alcance="No mira las tomas de aire a menos de 6 m ni los huecos habitables cercanos a la salida. La longitud de la "
                        "columna secundaria es la altura de la bajante")


def _pluviales(dibujo):
    """(m² para 100 mm/h, mayor intensidad, [avisos]) de las cubiertas."""
    from .architectural import metadata
    from .cubiertas_cad import leer
    from .cubiertas_pluviales import medir

    total, intensidad, avisos = 0.0, 0.0, []
    for entidad in entidades_de_orden(dibujo):
        registro = metadata(entidad) or {}
        if registro.get("kind") != "roof":
            continue
        nombre = registro.get("name") or "Cubierta"
        try:
            r = medir(leer(entidad))
        except ValueError as error:
            avisos.append(f"{nombre}: {error}")
            continue
        if r["estado"] != "resuelto":
            avisos.append(f"{nombre}: sin red de pluviales dimensionada (PLUVIALCUBIERTA)")
            continue
        total += r["superficie_corregida"]
        intensidad = max(intensidad, float(r["intensidad"]))
    return total, intensidad, avisos


def colector(dibujo, red_, datos):
    comun = ("hs5_residuales_colector", "DB-HS", "HS 5 · Colector general")
    mixto, articulo = datos["evacuacion"] == "mixto", ARTICULO + "3.3.1.4, 3.3.2.1, 4.1.3 y tabla 4.5"
    if mixto:
        articulo = ARTICULO + "3.3.1.4, 3.3.2.1, 4.3 y tabla 4.9"
    alcance = ("Un solo colector con todas las UD del modelo. No comprueba los tramos intermedios, las arquetas, "
               "los registros cada 15 m ni la acometida; no cuenta sumideros de garaje, patios ni terrazas sin cubierta")
    faltan = [t for c, t in (("evacuacion", "sistema separativo o mixto"), ("colocacion", "colector colgado o enterrado"),
                             ("pendiente", "pendiente del colector"), ("colector", "diámetro del colector"),
                             ("descarga", "descarga de los inodoros"), ("bajo_acometida", "si parte de la red queda bajo la acometida"))
              if datos[c] in ("", None)]
    ud = sum(c["ud"] for c in red_["cuartos"])
    valor = f"{ud} UD"
    if faltan:
        return fila(*comun, articulo, "PENDIENTE", valor=valor, alcance=alcance,
                    detalle=[detalle("Declare en DATOSCTE: " + ", ".join(faltan), "PENDIENTE")])
    lineas, adoptado, pendiente = [], int(datos["colector"]), datos["pendiente"]
    minima = PENDIENTE_MINIMA[datos["colocacion"]]
    lineas.append(detalle(f"Colector {datos['colocacion']}, pendiente {_num(pendiente, 1)} % (mínimo {_num(minima, 0)} %)",
                          "CUMPLE" if pendiente >= minima - 1e-9 else "INCUMPLE"))
    mayor = max((b["datos"]["diameter"] for b in red_["bajantes"]), default=0)
    if pendiente >= HS.PENDIENTES[0]:
        lluvia = _pluviales(dibujo) if mixto else (0.0, 0.0, [])
        lineas += [detalle(a, "PENDIENTE") for a in lluvia[2]]
        if mixto and not lluvia[1]:
            if not lluvia[2]:
                lineas.append(detalle("El sistema es mixto y no hay ninguna cubierta en el modelo", "PENDIENTE"))
        else:
            try:
                if mixto:
                    necesario = HS.colector_pluvial(lluvia[0] * 100 / lluvia[1], lluvia[1], pendiente, ud, mayor)
                    cuenta = (f"{ud} UD equivalen a {_num(HS.superficie_equivalente(ud), 0)} m²; con {_num(lluvia[0], 0)} m² de cubiertas "
                              f"corregidos y {_num(lluvia[1], 0)} mm/h")
                else:
                    necesario, cuenta = HS.colector(ud, pendiente, mayor), f"{ud} UD"
                lineas.append(detalle(f"{cuenta}: necesita {necesario} mm y tiene {adoptado}",
                                      "CUMPLE" if adoptado >= necesario else "INCUMPLE"))
            except HS.CapacidadFueraDeTabla as error:
                lineas.append(detalle(f"{error}: reparta la red entre más colectores", "INCUMPLE"))
    if not red_["bajantes"]:
        lineas.append(detalle("Sin bajantes en el modelo no se sabe si el colector es mayor que ellas", "PENDIENTE"))
    lineas += [detalle(a, "PENDIENTE") for a in red_["avisos"]]
    if datos["bajo_acometida"] == "si":
        bombas = datos["bombas"]
        lineas.append(detalle("Parte de la red queda bajo la acometida: " + (
            "declare el número de bombas" if bombas is None else f"{_cuantos(bombas, 'bomba', 'bombas')} (mínimo 2)"),
            "PENDIENTE" if bombas is None else "CUMPLE" if bombas >= BOMBAS else "INCUMPLE"))
    return fila(*comun, articulo, peor([x["estado"] for x in lineas]), valor=valor, limite="", detalle=lineas, alcance=alcance)


def filas(dibujo, modelo, unidades, datos):
    from .levels import load

    r = red(dibujo, modelo, unidades, datos)
    if not r["cuartos"] and not r["avisos"] and not r["bajantes"]:
        return [fila("hs5_residuales_desagues", "DB-HS", "HS 5 · Aguas residuales", "DB-HS 5", "NO APLICA",
                     alcance="No hay aparatos sanitarios ni cuartos húmedos en el modelo")]
    cotas = [float(n["elevation"]) for n in load(dibujo)["levels"]]
    return [desagues(r, datos), de_bajantes(r, datos, cotas), ventilacion(r, cotas), colector(dibujo, r, datos)]
