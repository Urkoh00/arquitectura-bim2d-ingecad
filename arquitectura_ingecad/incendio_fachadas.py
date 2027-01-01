# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: propagación exterior por fachadas (DB-SI 2, 1): separación entre huecos, franja EI 60 y reacción al fuego.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-SI 2, apartado 1, sin interfaz.

Entre dos sectores, un local de riesgo especial alto o una escalera protegida y
sus vecinos, mide en el modelo la distancia entre huecos de la misma planta
(1.2) y la franja entre huecos superpuestos (1.3). La reacción al fuego (1.4 a
1.6) se declara en la tipología del muro o, para todo el edificio, en DATOSCTE.

La parte ciega de la fachada también tiene que ser EI 60 en esas distancias: se
compara con la clase declarada del muro. Las cubiertas no se comprueban.
"""
from __future__ import annotations

import math

from . import planta_recintos as PR
from .cumplimiento import cantidad_comprobada as _cuantos, numero_comprobado as _num, detalle, fila, peor
from .incidencias_ejecucion import primero

#: 1.2: ángulo entre los planos exteriores (°) y separación (m); 0° son fachadas enfrentadas
SEPARACION = ((0.0, 3.00), (45.0, 2.75), (60.0, 2.50), (90.0, 2.00), (135.0, 1.25), (180.0, 0.50))
FRANJA = 1.00                                       # 1.3
EI_FACHADA = 60
#: altura total de la fachada hasta la que vale cada clase (m)
SISTEMA = ((10.0, "D-s3,d0"), (18.0, "C-s3,d0"), (math.inf, "B-s3,d0"))     # 1.4
CAMARA = ((10.0, "D-s3,d0"), (28.0, "B-s3,d0"), (math.inf, "A2-s3,d0"))     # 1.5
ARRANQUE = (18.0, 3.50, "B-s3,d0")                                          # 1.6: fachada hasta, altura, clase
PARTE_MINIMA = 0.10                                 # 1.4: sistemas que ocupan más del 10 %
DEFECTOS = {"reaccion": "", "camara_ventilada": "", "reaccion_camara": "", "barreras": "", "arranque": "",
            "altura": None}
TOL = 1e-6


def separacion(angulo):
    """Distancia d de 1.2 para un ángulo de 0 a 180°, con interpolación lineal."""
    for (a0, d0), (a1, d1) in zip(SEPARACION, SEPARACION[1:]):
        if angulo <= a1:
            return d0 + (d1 - d0) * (angulo - a0) / (a1 - a0)
    return SEPARACION[-1][1]


def clase_minima(tabla, altura):
    return primero((clase for hasta, clase in tabla if altura <= hasta + TOL), "el valor queda fuera de la tabla")


def _especial(zona):
    """Zona que el apartado 1.2 protege de sus vecinas: la clave de su sector, o None."""
    if zona.riesgo == "alto" or zona.clase in ("aparcamiento", "otro", "escalera"):
        return zona[:2]
    return None


def separadas(a, b):
    """Las dos zonas están en sectores distintos, o una es escalera protegida o local de riesgo alto."""
    return a[:2] != b[:2] and (_especial(a) is not None or _especial(b) is not None)


def huecos_de_fachada(modelo, zona, declaradas):
    """Huecos que dan al exterior y no son EI 60, con su tramo en planta, su normal y sus cotas."""
    from . import fuego

    salida = []
    for hueco in modelo["huecos"]:
        for signo, recinto in hueco["recintos"].items():
            if recinto is None or not recinto["interior"] or not PR.en_fachada(modelo, hueco, signo):
                continue
            clase = declaradas.de(hueco["registro"])[0]
            if clase and fuego.cumple(clase, "EI", EI_FACHADA):
                continue
            muro = modelo["red"].specs[hueco["muro"]]
            s0 = float(hueco["registro"]["offset"])
            cara = muro.hi if signo < 0 else muro.lo         # la cara contraria a la del recinto
            a, b = (tuple(muro.point(s, cara)) for s in (s0, s0 + float(hueco["registro"]["width"])))
            dentro = muro.point(s0, muro.lo if signo < 0 else muro.hi)
            largo = math.dist(a, dentro)
            salida.append({"hueco": hueco, "recinto": recinto, "zona": zona[recinto["id"]], "a": a, "b": b,
                           "normal": ((a[0] - dentro[0]) / largo, (a[1] - dentro[1]) / largo),
                           "z0": hueco["base"], "z1": hueco["base"] + float(hueco["registro"]["height"])})
    return salida


def _punto_segmento(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / (vx * vx + vy * vy)))
    q = (a[0] + t * vx, a[1] + t * vy)
    return math.dist(p, q), p, q


def _mas_cerca(x, y):
    """(distancia, punto de x, punto de y) entre dos huecos en planta."""
    casos = [_punto_segmento(p, y["a"], y["b"]) for p in (x["a"], x["b"])]
    casos += [(d, q, p) for d, p, q in (_punto_segmento(p, x["a"], x["b"]) for p in (y["a"], y["b"]))]
    return min(casos, key=lambda c: c[0])


def angulo(x, y, p, q):
    """Ángulo exterior entre las dos fachadas, o None si no se ven (esquina saliente o espaldas)."""
    coseno = max(-1.0, min(1.0, x["normal"][0] * y["normal"][0] + x["normal"][1] * y["normal"][1]))
    alfa = 180.0 - math.degrees(math.acos(coseno))
    ida = (q[0] - p[0]) * x["normal"][0] + (q[1] - p[1]) * x["normal"][1]
    vuelta = (p[0] - q[0]) * y["normal"][0] + (p[1] - q[1]) * y["normal"][1]
    if alfa >= 179.0:
        return 180.0
    return alfa if ida > TOL and vuelta > TOL else None


def _tapado(modelo, p, q, z0, z1, propios):
    """Un muro del modelo corta la línea entre los dos huecos en toda su altura."""
    for muro in modelo["red"].specs.values():
        registro = modelo["muros"][muro.id]
        base = float(registro.get("base", 0.0))
        if muro.id in propios or base > z0 + TOL or base + float(registro["height"]) < z1 - TOL:
            continue
        (s0, t0), (s1, t1) = muro.local(p), muro.local(q)
        medio = (muro.lo + muro.hi) / 2
        if (t0 - medio) * (t1 - medio) < 0:
            s = s0 + (s1 - s0) * (medio - t0) / (t1 - t0)
            if 0 <= s <= muro.length:
                return True
    return False


def _saliente(modelo, x, cota0, cota1):
    """Vuelo del forjado sobre el hueco, entre las dos cotas, en el centro del vano."""
    from .geom import polygon as P

    medio = ((x["a"][0] + x["b"][0]) / 2, (x["a"][1] + x["b"][1]) / 2)
    vuelo = 0.0
    for forjado in modelo["forjados"]:
        if not cota0 - TOL <= forjado["arriba"] <= cota1 + TOL:
            continue
        for k in range(1, 21):
            d = 0.05 * k
            punto = (medio[0] + x["normal"][0] * (d - 0.01), medio[1] + x["normal"][1] * (d - 0.01))
            if not any(P.point_in_polygon(punto, pieza) for pieza in forjado["piezas"]):
                break
            vuelo = max(vuelo, d)
    return vuelo


def _en_planta(x, y):
    """Metros que se superponen los dos huecos a lo largo de la fachada, si están en el mismo plano."""
    u = ((x["b"][0] - x["a"][0]), (x["b"][1] - x["a"][1]))
    largo = math.hypot(*u)
    u = (u[0] / largo, u[1] / largo)
    paralelas = x["normal"][0] * y["normal"][0] + x["normal"][1] * y["normal"][1] > 0.99
    fuera = abs((y["a"][0] - x["a"][0]) * x["normal"][0] + (y["a"][1] - x["a"][1]) * x["normal"][1])
    if not paralelas or fuera > 0.30:
        return 0.0
    proyeccion = sorted((p[0] - x["a"][0]) * u[0] + (p[1] - x["a"][1]) * u[1] for p in (y["a"], y["b"]))
    return min(largo, proyeccion[1]) - max(0.0, proyeccion[0])


def distancias(modelo, zona, declaradas):
    """(horizontales, verticales): [(estado, texto, manejadores de los dos huecos, muro)] de 1.2 y 1.3."""
    lista = huecos_de_fachada(modelo, zona, declaradas)
    horizontal, vertical = [], []
    for i, x in enumerate(lista):
        for y in lista[i + 1:]:
            if not separadas(x["zona"], y["zona"]):
                continue
            nombres = f"{x['recinto']['nombre']} y {y['recinto']['nombre']}"
            ids = [x["hueco"]["id"], y["hueco"]["id"]]
            muros = {x["hueco"]["muro"], y["hueco"]["muro"]}
            if min(x["z1"], y["z1"]) - max(x["z0"], y["z0"]) > TOL:
                d, p, q = _mas_cerca(x, y)
                alfa = angulo(x, y, p, q)
                if alfa is None or d > SEPARACION[0][1] + TOL or _tapado(
                        modelo, p, q, max(x["z0"], y["z0"]), min(x["z1"], y["z1"]), muros):
                    continue
                pide = separacion(alfa)
                horizontal.append(("CUMPLE" if d + TOL >= pide else "INCUMPLE",
                                   f"{nombres}: {_num(d)} m entre huecos, mínimo {_num(pide)} (ángulo {_num(alfa, 0)}°)",
                                   ids, muros))
                continue
            bajo, alto = (x, y) if x["z1"] <= y["z0"] + TOL else (y, x)
            libre = alto["z0"] - bajo["z1"]
            if libre > FRANJA + TOL or _en_planta(bajo, alto) <= TOL:
                continue
            pide = max(0.0, FRANJA - _saliente(modelo, bajo, bajo["z1"], alto["z0"]))
            vertical.append(("CUMPLE" if libre + TOL >= pide else "INCUMPLE",
                             f"{nombres}: {_num(libre)} m de franja entre huecos superpuestos, mínimo {_num(pide)}",
                             ids, muros))
    return horizontal, vertical


def _fachadas(modelo, cota):
    """Muros de fachada que asoman sobre la planta de acceso: [(id, registro, m², base, techo)]."""
    from .wall_categories import category

    salida = []
    for ident, muro in modelo["muros"].items():
        base = float(muro.get("base", 0.0))
        techo = base + float(muro["height"])
        if category(muro) == "fachada" and techo > cota + 0.50 and ident in modelo["red"].specs:
            salida.append((ident, muro, modelo["red"].specs[ident].length * (techo - max(base, cota)), base, techo))
    return salida


def _ciegos(modelo, zona, cota):
    """Muros de fachada por los que pasa el límite entre dos sectores, de lado o de una planta a otra."""
    de_recinto, salida = {}, {}
    for ident, _muro, _area, base, techo in _fachadas(modelo, cota):
        spec, dentro = modelo["red"].specs[ident], set()
        pasos = max(1, math.ceil(spec.length / 0.25))
        for k in range(pasos):
            for cara, signo in ((spec.hi, 1), (spec.lo, -1)):
                r = PR.recinto_en(modelo, spec.point(spec.length * (k + 0.5) / pasos, cara + signo * PR.SONDA),
                                  base, techo - base)
                if r is not None and r["interior"]:
                    dentro.add(r["id"])
        for a in dentro:
            de_recinto.setdefault(a, []).append(ident)
            if any(separadas(zona[a], zona[b]) for b in dentro if b != a):
                salida[ident] = None
    for a, b, _forjado, _area in PR.superpuestos(modelo):
        if separadas(zona[a["id"]], zona[b["id"]]) and a["id"] in de_recinto and b["id"] in de_recinto:
            salida.update(dict.fromkeys(de_recinto[a["id"]] + de_recinto[b["id"]]))
    return salida


def filas(modelo, zona, declaradas, valores, datos, cota, manejadores):
    """Las dos filas del panel: separación entre huecos y reacción al fuego."""
    if not any(r["interior"] for r in modelo["recintos"]):
        return []
    return [_separaciones(modelo, zona, declaradas, cota, manejadores),
            _reaccion(modelo, zona, valores, datos, cota, manejadores)]


def _separaciones(modelo, zona, declaradas, cota, manejadores):
    from . import fuego

    horizontal, vertical = distancias(modelo, zona, declaradas)
    casos, lineas, ciegos = horizontal + vertical, [], _ciegos(modelo, zona, cota)
    for estado, texto, ids, muros in casos:
        lineas.append(detalle(texto, estado, [manejadores.get(i, i) for i in ids]))
        ciegos.update(dict.fromkeys(muros))
    estados, sin_clase = [c[0] for c in casos], {}
    for ident in ciegos:
        muro = modelo["muros"][ident]
        clase = declaradas.de(muro)[0]
        estado = ("PENDIENTE" if not clase else "CUMPLE" if fuego.cumple(clase, "EI", EI_FACHADA) else "INCUMPLE")
        estados.append(estado)
        nombre = muro.get("type_name") or muro.get("name") or "Fachada"
        sin_clase.setdefault((estado, nombre, clase), []).append(manejadores.get(ident, ident))
    for (estado, nombre, clase), handles in sorted(sin_clase.items()):
        cuantos = f" ({len(handles)})" if len(handles) > 1 else ""
        lineas.append(detalle(f"{nombre}{cuantos}: {clase or 'sin declarar'}; la parte ciega junto al límite entre sectores "
                              "debe ser EI 60", estado, handles))
    return fila("si2_huecos", "DB-SI", "SI 2 · Separación entre huecos de fachada", "DB-SI 2, 1.2 y 1.3",
                peor(estados) if estados else "NO APLICA",
                valor=_cuantos(len(casos), "pareja", "parejas") + " a menos de la distancia de control" if casos else "",
                limite="0,50 a 3,00 m según el ángulo; franja de 1,00 m", detalle=lineas,
                alcance="Huecos del modelo entre sectores distintos, locales de riesgo alto y escaleras protegidas. Las "
                        "viviendas y sus zonas comunes son un mismo sector. No mide la distancia al edificio colindante")


def _reaccion(modelo, zona, valores, datos, cota, manejadores):
    from . import fuego
    from .tipologias import tipologia_de

    comun = ("si2_reaccion", "DB-SI", "SI 2 · Reacción al fuego de las fachadas", "DB-SI 2, 1.4 a 1.6")
    muros = _fachadas(modelo, cota)
    if not muros:
        return fila(*comun, "PENDIENTE", detalle=[detalle("No hay muros de categoría fachada sobre la planta de acceso",
                                                          "PENDIENTE")])
    altura = datos["altura"] if datos["altura"] is not None else max(m[4] for m in muros) - cota
    total, grupos = sum(m[2] for m in muros), {}
    for ident, muro, area, base, _techo in muros:
        tipo = tipologia_de(valores, "muro", muro)[0] or {}
        nombre = tipo.get("name") or muro.get("type_name") or "Fachada sin tipo"
        clase = tipo.get(fuego.REACCION) or datos["reaccion"]
        camara = tipo.get(fuego.REACCION_CAMARA) or (datos["reaccion_camara"] if datos["camara_ventilada"] == "si" else "")
        g = grupos.setdefault((nombre, clase, camara, bool(tipo.get(fuego.REACCION_CAMARA))),
                              {"area": 0.0, "handles": [], "abajo": False})
        g["area"] += area
        g["handles"].append(manejadores.get(ident, ident))
        g["abajo"] = g["abajo"] or base < cota + ARRANQUE[1]
    estados, lineas = [], []

    def anota(texto, estado, handles=()):
        estados.append(estado)
        lineas.append(detalle(texto, estado, handles))

    sistema, aislamiento = clase_minima(SISTEMA, altura), clase_minima(CAMARA, altura)
    for (nombre, clase, camara, propia), g in sorted(grupos.items()):
        parte = g["area"] / total
        pide, motivo = sistema, f"fachada de {_num(altura)} m"
        if parte <= PARTE_MINIMA:
            pide, motivo = None, f"ocupa el {_num(100 * parte, 0)} % de la fachada, no más del 10 %"
        abajo = g["abajo"] and altura <= ARRANQUE[0] + TOL
        if pide is None:
            anota(f"{nombre}: no se exige, {motivo}", "CUMPLE", g["handles"])
        elif not clase:
            anota(f"{nombre}: sin declarar; exige {pide}, {motivo}", "PENDIENTE", g["handles"])
        else:
            anota(f"{nombre}: {clase}; exige {pide}, {motivo}", "CUMPLE" if fuego.cumple_reaccion(clase, pide) else "INCUMPLE",
                  g["handles"])
            if abajo and fuego.cumple_reaccion(clase, pide) and not fuego.cumple_reaccion(clase, ARRANQUE[2]):
                _arranque(anota, nombre, clase, datos["arranque"], g["handles"])
        if propia or datos["camara_ventilada"] == "si":
            if not camara:
                anota(f"{nombre}: aislamiento de la cámara ventilada sin declarar; exige {aislamiento}", "PENDIENTE",
                      g["handles"])
            else:
                bien = fuego.cumple_reaccion(camara, aislamiento)
                anota(f"{nombre}: aislamiento de la cámara {camara}; exige {aislamiento}, fachada de {_num(altura)} m",
                      "CUMPLE" if bien else "INCUMPLE", g["handles"])
                if abajo and bien and not fuego.cumple_reaccion(camara, ARRANQUE[2]):
                    _arranque(anota, nombre + ", aislamiento de la cámara", camara, datos["arranque"], g["handles"])
    hay_camara = datos["camara_ventilada"] == "si" or any(k[3] for k in grupos)
    if not datos["camara_ventilada"] and not hay_camara:
        anota("Declare en DATOSCTE si hay fachadas con cámara ventilada", "PENDIENTE")
    if hay_camara and datos["barreras"] != "si" and any(
            separadas(zona[a["id"]], zona[b["id"]]) for a, b, _f, _m2 in PR.superpuestos(modelo)):
        anota("La cámara ventilada debe cortarse en los forjados que separan sectores (barreras E 30)",
              "INCUMPLE" if datos["barreras"] == "no" else "PENDIENTE")
    return fila(*comun, peor(estados), valor=f"altura de la fachada {_num(altura)} m",
                limite=f"sistema {sistema}; cámara ventilada {aislamiento}", detalle=lineas,
                alcance="Clase declarada en la tipología del muro o en DATOSCTE, en su condición de uso final. Incluye las "
                        "capas interiores que no estén tras otra de EI 30: el plugin no las reconoce. Tampoco comprueba los "
                        "petos, celosías y protecciones solares")


def _arranque(anota, nombre, clase, accesible, handles):
    if accesible == "no":
        return
    anota(f"{nombre}: {clase}; con arranque accesible al público exige {ARRANQUE[2]} hasta 3,50 m",
          "INCUMPLE" if accesible == "si" else "PENDIENTE", handles)
