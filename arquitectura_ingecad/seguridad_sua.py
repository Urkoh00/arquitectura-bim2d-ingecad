# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: resbaladicidad de los suelos (DB-SUA 1, 1) e impacto con vidrios (DB-SUA 2, 1.3).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Suelos y vidrios, sin interfaz.

La clase del suelo se declara en el recinto o en la escalera (``clase_suelo``, de
0 a 3) y la del vidrio, en la carpintería o en su tipología (``clase_vidrio``,
«1(B)1» de la UNE-EN 12600, o «barrera» si lo protege una). El modelo dice dónde
hacen falta: uso, humedad, altura del antepecho y desnivel entre los dos lados.
"""
from __future__ import annotations

import re

from . import planta_recintos as PR
from .cumplimiento import cantidad_comprobada as _cuantos, numero_comprobado as _num, detalle, fila, peor
from .incidencias_ejecucion import primero

SUELO, VIDRIO = "clase_suelo", "clase_vidrio"
#: tabla 1.1 de SUA 1: resistencia al deslizamiento Rd hasta la que llega cada clase
RD = ((15, 0), (35, 1), (45, 2), (float("inf"), 3))
#: tabla 1.2 de SUA 1: (pendiente < 6 %, pendiente ≥ 6 % y escaleras)
SECA, HUMEDA, EXTERIOR = (1, 2), (2, 3), (3, 3)
USOS_SUELO = ("Residencial público", "Hospitalario", "Docente", "Comercial", "Administrativo", "Pública concurrencia")
HUMEDOS = ("vestuario", "spa")
DUCHAS_PISCINAS = ("ducha", "piscina")
NULA = "Cualquiera (Zonas de ocupación ocasional)"

ANTEPECHO, ALTO_PUERTA, JUNTO_PUERTA = 0.90, 1.50, 0.30     # 1.3.2 de SUA 2
PIEZA_MINIMA = 0.30                                          # 1.3.1
#: tabla 1.1 de SUA 2: (desnivel, X admitidas, Z admitidas); Y siempre B o C
DESNIVEL_BAJO, DESNIVEL_ALTO = 0.55, 12.0
VIDRIOS = {"bajo": ((1, 2, 3), (0, 1, 2, 3)), "medio": ((0, 1, 2, 3), (1, 2)), "alto": ((0, 1, 2, 3), (1,))}
_VIDRIO = re.compile(r"([0-3])\s*\(?\s*([ABC])\s*\)?\s*([0-3])", re.I)
BARRERA = "barrera"
TOL = 1e-6


def clase_de_rd(rd):
    """Clase del suelo con una resistencia al deslizamiento Rd (tabla 1.1)."""
    return primero((clase for hasta, clase in RD if rd <= hasta), "el valor queda fuera de la tabla")


def leer_suelo(texto, _kind=None):
    """Clase de 0 a 3, escrita como número, como «clase 2» o como «Rd 40»; ValueError si no lo es."""
    if isinstance(texto, int) and not isinstance(texto, bool) and 0 <= texto <= 3:
        return texto
    limpio = " ".join(str(texto if texto is not None else "").split())
    caso = re.fullmatch(r"(?:clase\s*)?([0-3])", limpio, re.I)
    if caso:
        return int(caso[1])
    caso = re.fullmatch(r"Rd\s*=?\s*(\d{1,3}(?:[.,]\d+)?)", limpio, re.I)
    if caso:
        return clase_de_rd(float(caso[1].replace(",", ".")))
    raise ValueError(f"Clase de suelo «{texto}» no válida: escriba de 0 a 3, o el ensayo, por ejemplo, Rd 40")


def leer_vidrio(texto, _kind=None):
    """«1(B)1» en su forma única, o «barrera»; ValueError si no lo es."""
    limpio = " ".join(str(texto or "").split())
    if limpio.casefold() == BARRERA:
        return BARRERA
    caso = _VIDRIO.fullmatch(limpio)
    if not caso:
        raise ValueError(f"Clase de vidrio «{texto}» no válida: escriba, por ejemplo, 1(B)1, o barrera si la tiene delante")
    return f"{caso[1]}({caso[2].upper()}){caso[3]}"


def problemas(registro):
    """Para la validación de fuentes: frases de las clases mal escritas."""
    salida = []
    for campo, leer in ((SUELO, leer_suelo), (VIDRIO, leer_vidrio)):
        if registro.get(campo) not in (None, ""):
            try:
                leer(registro[campo])
            except ValueError as error:
                salida.append(str(error))
    return salida


def suelo_de(registro):
    """Clase declarada o None; una mal escrita cuenta como sin declarar."""
    try:
        return None if registro.get(SUELO) in (None, "") else leer_suelo(registro[SUELO])
    except ValueError:
        return None


def _tramo(desnivel):
    return "bajo" if desnivel < DESNIVEL_BAJO - TOL else "medio" if desnivel <= DESNIVEL_ALTO + TOL else "alto"


def exigencia_vidrio(desnivel):
    """Texto de la fila de la tabla 1.1 de SUA 2."""
    return {"bajo": "X 1, 2 o 3; Y B o C", "medio": "Y B o C; Z 1 o 2", "alto": "Y B o C; Z 1"}[_tramo(desnivel)]


def cumple_vidrio(clase, desnivel):
    if clase == BARRERA:
        return True
    x, y, z = _VIDRIO.fullmatch(clase).groups()
    validas_x, validas_z = VIDRIOS[_tramo(desnivel)]
    return y in "BC" and int(x) in validas_x and int(z) in validas_z


# --- suelos ---------------------------------------------------------------------------


def exigencia_suelo(recinto, modelo=None):
    """(clase, motivo, hace falta mirar la entrada) del suelo horizontal de un recinto."""
    texto = PR.llano(f"{recinto['registro'].get('use') or ''} {recinto['nombre']}")
    if any(p in texto for p in DUCHAS_PISCINAS):
        return EXTERIOR[0], "ducha o piscina", False
    cierre = recinto["registro"].get("enclosure") or "interior"
    if cierre == "exterior_descubierto":
        return EXTERIOR[0], "zona exterior", False
    if cierre == "exterior_cubierto":
        return HUMEDA[0], "terraza cubierta; un porche abierto es zona exterior y pide clase 3", False
    if recinto["grupos"] & {"baño", "cocina", "lavadero"} or any(p in texto for p in HUMEDOS):
        return HUMEDA[0], "zona interior húmeda", False
    entrada = any(h["tipo"] != "window" and PR.en_fachada(modelo, h, signo) for h, signo in recinto["huecos"])
    return SECA[0], "zona interior seca", entrada


def suelos(modelo, unidades, uso_de_unidad, escaleras):
    """Fila de resbaladicidad. ``escaleras``: las de ``incendio_si._escaleras``."""
    comun = ("sua1_suelos", "DB-SUA", "SUA 1 · Resbaladicidad de los suelos", "DB-SUA 1, 1 y tabla 1.2")
    alcance = ("Solo en usos residencial público, sanitario, docente, comercial, administrativo y pública concurrencia; no en "
               "viviendas ni en sus zonas comunes. Pendientes menores del 6 %. Compara la clase declarada con CLASESSUA")
    dentro, estados, lineas, sin_uso = [], [], [], []
    for nombre, unidad in unidades.items():
        uso = uso_de_unidad.get(nombre)
        for r in unidad["recintos"]:
            etiqueta = (r["registro"].get("cte") or {}).get("SI", "")
            if "garaje" in r["grupos"] or (etiqueta == NULA and "baño" not in r["grupos"]):
                continue
            if uso is None:
                sin_uso.append(r["handle"])
            elif uso in USOS_SUELO:
                dentro.append(r)
    if sin_uso:
        estados.append("PENDIENTE")
        lineas.append(detalle(f"{_cuantos(len(sin_uso), 'recinto', 'recintos')} sin unidad de uso o sin clasificación SI: no se "
                              "sabe si se exige", "PENDIENTE", sin_uso))
    for r in dentro:
        pide, motivo, entrada = exigencia_suelo(r, modelo)
        clase = suelo_de(r["registro"])
        estado = "PENDIENTE" if clase is None else "CUMPLE" if clase >= pide else "INCUMPLE"
        texto = f"{r['nombre']}: {'sin declarar' if clase is None else f'clase {clase}'}; exige {pide}, {motivo}"
        if estado == "CUMPLE" and entrada and clase < HUMEDA[0]:
            estado = "REVISAR"
            texto += ". Junto a la entrada desde la calle hace falta clase 2, o un felpudo que seque el calzado"
        if estado == "CUMPLE" and "porche" in motivo and clase < EXTERIOR[0]:
            estado = "REVISAR"
        estados.append(estado)
        if estado != "CUMPLE":
            lineas.append(detalle(texto, estado, [r["handle"]]))
    ids = {r["id"] for r in dentro}
    for e in escaleras:
        datos = e["datos"]
        r = PR.recinto_en(modelo, e["abajo"], datos["base"] + 0.2, 1.0) or PR.recinto_en(
            modelo, e["arriba"], datos["base"] + datos["rise"] + 0.2, 1.0)
        if r is None or r["id"] not in ids:
            continue
        pide = (SECA if r["interior"] else EXTERIOR)[1]
        clase = suelo_de(datos)
        estado = "PENDIENTE" if clase is None else "CUMPLE" if clase >= pide else "INCUMPLE"
        estados.append(estado)
        if estado != "CUMPLE":
            lineas.append(detalle(f"Escalera: {'sin declarar' if clase is None else f'clase {clase}'}; exige {pide}", estado,
                                  [e["handle"]]))
    if not estados:
        return fila(*comun, "NO APLICA", alcance=alcance)
    return fila(*comun, peor(estados), valor=f"{estados.count('CUMPLE')} de {len(estados)} cumplen",
                limite="clase 1, 2 o 3 según la zona", detalle=lineas, alcance=alcance)


# --- vidrios --------------------------------------------------------------------------


def _es_de_vidrio(registro, clase):
    from .fijos import tiene

    if tiene(registro):
        return True                     # su vidrio fijo llega al suelo, junto a la puerta
    material = PR.llano(registro.get("leaf_material"))
    return bool(clase) or "vidrio" in material or "cristal" in material


def _junto_a_puerta(hueco, modelo):
    """La ventana tiene vidrio a menos de 30 cm de una puerta y por debajo de 1,50 m."""
    registro = hueco["registro"]
    a, b = float(registro["offset"]), float(registro["offset"]) + float(registro["width"])
    for otro in modelo["huecos"]:
        if otro is hueco or otro["muro"] != hueco["muro"] or otro["tipo"] == "gap":
            continue
        pieza = otro["registro"]
        puerta = otro["tipo"] == "door" or (pieza.get("operation") != "FIXED" and float(pieza.get("sill", 0.0)) <= 0.05)
        c, d = float(pieza["offset"]), float(pieza["offset"]) + float(pieza["width"])
        if puerta and max(c - b, a - d) <= JUNTO_PUERTA + TOL and hueco["base"] < otro["base"] + ALTO_PUERTA - TOL:
            return True
    return False


def desnivel(hueco, cota):
    """Diferencia de cota entre los suelos de los dos lados; el exterior sin recinto está a la cota de la calle."""
    suelos_ = [r["base"] if r is not None else cota for r in hueco["recintos"].values()]
    return abs(suelos_[0] - suelos_[1])


def vidrios(modelo, valores, cota, manejadores):
    """Fila de los vidrios en áreas con riesgo de impacto."""
    from .fuego import Declaradas

    comun = ("sua2_vidrios", "DB-SUA", "SUA 2 · Impacto con vidrios", "DB-SUA 2, 1.3 y tabla 1.1")
    alcance = ("Ventanas con vidrio a menos de 0,90 m del suelo o junto a una puerta, y puertas con hoja de vidrio o con clase "
               "declarada. El terreno se toma a la cota de la planta de acceso. Además, el vidrio de las puertas y de las "
               "mamparas de ducha debe ser laminado o templado y resistir sin rotura un impacto de nivel 3: no se comprueba")
    declaradas, estados, grupos, sueltos = Declaradas(valores, VIDRIO, leer_vidrio), [], {}, []
    for hueco in modelo["huecos"]:
        registro = hueco["registro"]
        if hueco["tipo"] == "gap" or hueco["ascensor"] or max(
                float(registro["width"]), float(registro["height"])) <= PIEZA_MINIMA + TOL:
            continue
        clase = declaradas.de(registro)[0]
        if hueco["tipo"] == "door" and not _es_de_vidrio(registro, clase):
            continue
        dentro = [r for r in hueco["recintos"].values() if r is not None]
        if not dentro:
            sueltos.append(manejadores.get(hueco["id"], hueco["id"]))
            continue
        # El lado desde el que el vidrio queda más bajo es el del suelo más alto.
        antepecho = hueco["base"] - max(r["base"] for r in dentro)
        if hueco["tipo"] == "window" and antepecho >= ANTEPECHO - TOL and not _junto_a_puerta(hueco, modelo):
            continue
        salto = desnivel(hueco, cota)
        estado = "PENDIENTE" if not clase else "CUMPLE" if cumple_vidrio(clase, salto) else "INCUMPLE"
        estados.append(estado)
        if estado != "CUMPLE":
            nombre = registro.get("type_name") or ("Puerta" if hueco["tipo"] == "door" else "Ventana")
            clave = (estado, f"{nombre}: {clase or 'sin declarar'}; exige {exigencia_vidrio(salto)}, "
                             f"desnivel de {_num(salto)} m")
            grupos.setdefault(clave, []).append(manejadores.get(hueco["id"], hueco["id"]))
    lineas = [detalle(texto + (f" ({len(h)} iguales)" if len(h) > 1 else ""), estado, h)
              for (estado, texto), h in sorted(grupos.items())]
    if sueltos:
        estados.append("PENDIENTE")
        lineas.append(detalle(f"{_cuantos(len(sueltos), 'carpintería', 'carpinterías')} sin recinto a ningún lado: no se sabe "
                              "la altura sobre el suelo", "PENDIENTE", sueltos))
    if not estados:
        return fila(*comun, "NO APLICA", valor="sin vidrios en áreas con riesgo" if modelo["huecos"] else "", alcance=alcance)
    return fila(*comun, peor(estados), valor=f"{estados.count('CUMPLE')} de {len(estados)} cumplen",
                limite="clase X(Y)Z según el desnivel", detalle=lineas, alcance=alcance)


# --- contrato -------------------------------------------------------------------------


def aplicar_al_contrato(registros, elementos, valores):
    """``ClaseVidrio`` en las carpinterías y ``ClaseResbaladicidad`` en recintos y escaleras."""
    from .fuego import Declaradas

    declaradas = Declaradas(valores, VIDRIO, leer_vidrio)
    for elemento in elementos:
        registro = registros.get(elemento.get("id"))
        if registro is None:
            continue
        if registro.get("kind") == "opening" and (clase := declaradas.de(registro)[0]):
            elemento.setdefault("psets", {}).setdefault("ARQ_IngeCAD", {})["ClaseVidrio"] = clase
        elif registro.get("kind") in ("space", "stair") and (clase := suelo_de(registro)) is not None:
            grupo = "ARQ_Recinto" if registro["kind"] == "space" else "ARQ_IngeCAD"
            elemento.setdefault("psets", {}).setdefault(grupo, {})["ClaseResbaladicidad"] = clase
    return elementos
