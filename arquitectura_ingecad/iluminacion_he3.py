# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: iluminación del DB-HE 3: datos de cada recinto, VEEI, potencia instalada, control y luz natural.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-HE 3, sin interfaz.

El uso es la etiqueta HE 3 del recinto (``cte_usos``); la superficie y las
ventanas salen del modelo. La potencia, la iluminancia y el control los declara
ILUMINACIONARQ y van en el campo ``iluminacion`` del recinto.
"""
from __future__ import annotations

import math
import re

from . import planta_recintos as PR
from .cumplimiento import _cuantos, _num, detalle, fila, peor

CAMPO = "iluminacion"
COMUNES_VIVIENDA, APARCAMIENTO, INTENSO = "Zonas comunes", "Aparcamientos", "Locales con nivel de iluminación superior a 600 lux"
COMUNES_OTROS = "Zonas comunes en edificios no residenciales"
#: tabla 3.1-HE3: VEEI límite (W/m² por cada 100 lux) de cada etiqueta HE 3 de ``cte_usos``
VEEI = {
    "Administrativo en general": 3.0, "Andenes de estaciones de transporte": 3.0, "Pabellones de exposición o ferias": 3.0,
    "Salas de diagnóstico": 3.5, "Aulas y laboratorios": 3.5, "Habitaciones de hospital": 4.0, "Otros recintos interiores": 4.0,
    COMUNES_VIVIENDA: 4.0, "Almacenes, archivos, salas técnicas y cocinas": 4.0, APARCAMIENTO: 4.0, "Espacios deportivos": 4.0,
    "Estaciones de transporte": 5.0, "Supermercados, hipermercados y grandes almacenes": 5.0,
    "Bibliotecas, museos y galerías de arte": 5.0, COMUNES_OTROS: 6.0, "Centros comerciales": 6.0,
    "Hostelería y restauración": 8.0, "Religioso en general": 8.0,
    "Salones de actos, auditorios, salas de usos múltiples y convenciones, de ocio o espectáculo, de reuniones y de "
    "conferencias": 8.0,
    "Tiendas y pequeño comercio": 8.0, "Habitaciones de hoteles, hostales…": 10.0, INTENSO: 2.5}
LUX_ALTO = 600
#: tabla 3.2-HE3: potencia máxima por superficie iluminada, W/m²
POTENCIA = {"Aparcamiento": 5, "Otros usos, hasta 600 lux": 10, "Otros usos, más de 600 lux": 25}
#: 3.3: sistemas de control y regulación
CONTROL = (("Sin declarar", ""), ("Manual y horario centralizado", "horario"), ("Manual y detección de presencia", "presencia"),
           ("Manual y pulsador temporizado", "pulsador"), ("Solo manual", "manual"))
NATURAL = (("Sin declarar", ""), ("Con regulación automática", "si"), ("Comprobado: no se exige", "exento"))
#: 3.4: valor que debe superar T·Aw/A, y usos excluidos de la luz natural (3.4.2)
LUZ_NATURAL = 0.11
SIN_LUZ_NATURAL = (COMUNES_VIVIENDA, "Habitaciones de hospital", "Habitaciones de hoteles, hostales…", "Tiendas y pequeño comercio")
ESPORADICO = {COMUNES_VIVIENDA, COMUNES_OTROS, APARCAMIENTO}
GRUPOS_ESPORADICO = {"baño", "paso", "escalera", "acceso", "garaje"}
_POTENCIA = re.compile(r"(\d+(?:[.,]\d+)?)\s*(w)?\s*(/\s*m(?:2|²))?", re.I)


def leer_potencia(texto):
    """{"potencia": W} o, con «/m2», {"densidad": W/m²}; {} si está vacío."""
    limpio = str(texto or "").strip()
    if not limpio:
        return {}
    caso = _POTENCIA.fullmatch(limpio)
    if not caso:
        raise ValueError(f"Potencia «{limpio}» no válida: escriba 300, en vatios, o 6/m2")
    return {"densidad" if caso[3] else "potencia": float(caso[1].replace(",", "."))}


def mostrar_potencia(datos):
    if datos.get("potencia") is not None:
        return _corto(datos["potencia"])
    return _corto(datos["densidad"]) + "/m2" if datos.get("densidad") is not None else ""


def _corto(valor):
    return f"{valor:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def validar(datos):
    """Los datos sin lo que está vacío; ValueError si alguno no vale."""
    if not isinstance(datos, dict) or set(datos) - {"potencia", "densidad", "lux", "control", "natural"}:
        raise ValueError("Iluminación: datos no reconocidos")
    salida = {k: v for k, v in datos.items() if v not in (None, "")}
    for clave in ("potencia", "densidad", "lux"):
        v = salida.get(clave, 1.0)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 or (clave == "lux" and not v):
            raise ValueError(f"Iluminación: {clave} no válida")
    if "potencia" in salida and "densidad" in salida:
        raise ValueError("Iluminación: potencia total o por m², no las dos")
    for clave, lista in (("control", CONTROL), ("natural", NATURAL)):
        if clave in salida and salida[clave] not in [v for _t, v in lista]:
            raise ValueError(f"Iluminación: {clave} no válido")
    return salida


def problemas(registro):
    """Para la validación de fuentes."""
    try:
        validar(registro.get(CAMPO) or {})
    except ValueError as error:
        return [str(error)]
    return []


def datos_de(registro):
    try:
        return validar(registro.get(CAMPO) or {})
    except ValueError:
        return {}


def vatios(datos, area):
    if "potencia" in datos:
        return datos["potencia"]
    return datos["densidad"] * area if "densidad" in datos else None


def veei(potencia, area, lux):
    """W/m² por cada 100 lux."""
    return potencia * 100.0 / (area * lux)


def limite(uso, lux):
    return VEEI[INTENSO] if lux > LUX_ALTO else VEEI[uso]


def grupo_potencia(uso, lux):
    aparcamiento, normal, alto = POTENCIA
    return aparcamiento if uso == APARCAMIENTO else alto if lux > LUX_ALTO else normal


def uso_de(recinto, tipo, hay_viviendas):
    """Etiqueta HE 3 del recinto; sin ella, solo lo que no admite duda: el garaje y las zonas comunes de viviendas."""
    etiqueta = (recinto["registro"].get("cte") or {}).get("HE3")
    if etiqueta:
        return etiqueta
    if "garaje" in recinto["grupos"]:
        return APARCAMIENTO
    return COMUNES_VIVIENDA if tipo == "comun" and hay_viviendas else None


def zonas(modelo, unidades, residencial):
    """(recintos con HE 3: [{'r', 'uso', 'datos', 'area', 'w'}], recintos de los que no se sabe si son vivienda)."""
    hay_viviendas = residencial or any(u["tipo"] == "vivienda" for u in unidades.values())
    dentro, dudosos = [], []
    for unidad in unidades.values():
        if unidad["tipo"] == "vivienda":
            continue                                             # 1.2.a: excluidas
        for r in unidad["recintos"]:
            if not r["interior"]:
                continue
            uso = uso_de(r, unidad["tipo"], hay_viviendas)
            if not unidad["tipo"] and hay_viviendas and uso is None:
                dudosos.append(r)
                continue
            datos, area = datos_de(r["registro"]), r["util"]["area"]
            dentro.append({"r": r, "uso": uso, "datos": datos, "area": area, "w": vatios(datos, area)})
    return dentro, dudosos


def _ratio_natural(r):
    """Aw/A con todo el hueco como vidrio y la fachada de los muros con ventana: el mayor valor posible; 0 sin ventanas."""
    cristal, muros = 0.0, set()
    for hueco, signo in r["huecos"]:
        fraccion = 1.0 if hueco["tipo"] == "window" else float(hueco["registro"].get("he_fraccion_vidrio") or 0.0)
        if hueco["tipo"] == "gap" or not fraccion or not PR.al_exterior(hueco, signo):
            continue
        cristal += fraccion * float(hueco["registro"]["width"]) * float(hueco["registro"]["height"])
        muros.add((hueco["muro"], signo))
    return cristal, muros


def _fachada(modelo, r, muros):
    """m² de las caras interiores de esos muros que dan al recinto."""
    lazos, largo = [r["sala"]["outer"], *r["sala"]["holes"]], 0.0
    for ident, signo in muros:
        muro = modelo["red"].specs[ident]
        cara = muro.hi if signo > 0 else muro.lo
        for lazo in lazos:
            for a, b in zip(lazo, lazo[1:] + lazo[:1]):
                if all(abs(muro.local(p)[1] - cara) <= 1e-4 for p in (a, b)):
                    largo += math.dist(a, b)
    return largo * float(r["registro"]["height"])


def _pendientes(lista, texto):
    return detalle(f"{_cuantos(len(lista), 'recinto', 'recintos')} {texto}: "
                   + ", ".join(dict.fromkeys(z["r"]["nombre"] for z in lista)), "PENDIENTE", [z["r"]["handle"] for z in lista])


def _ambito(estado, lineas, existente):
    if existente and estado == "INCUMPLE":
        lineas.append(detalle("En un edificio existente solo se exige a la parte renovada o ampliada, o a todo si se cambia de uso "
                              "o se renueva más del 25 % con más de 1000 m² (1.3)", "REVISAR"))
        return "REVISAR"
    return estado


def filas(modelo, unidades, general, residencial):
    dentro, dudosos = zonas(modelo, unidades, residencial)
    textos = (("he3_veei", "DB-HE", "HE 3 · Eficiencia de la iluminación (VEEI)", "DB-HE 3, 3.1 y tabla 3.1"),
              ("he3_potencia", "DB-HE", "HE 3 · Potencia de iluminación instalada", "DB-HE 3, 3.2 y tabla 3.2"),
              ("he3_control", "DB-HE", "HE 3 · Control y luz natural", "DB-HE 3, 3.3 y 3.4"))
    if not dentro and not dudosos:
        return [fila("he3_veei", "DB-HE", "HE 3 · Instalaciones de iluminación", "DB-HE 3, 1.2", "NO APLICA",
                     alcance="Las instalaciones interiores de las viviendas están excluidas, y no hay otros recintos interiores")]
    existente = general["he_global"].get("intervencion", "nueva") != "nueva"
    comunes = []
    if dudosos:
        comunes.append(detalle(f"{_cuantos(len(dudosos), 'recinto', 'recintos')} sin unidad de uso: no se sabe si son de vivienda "
                               "(UNIDADUSO)", "PENDIENTE", [r["handle"] for r in dudosos]))
    salida = []
    for texto, calculo in zip(textos, (_veei, _potencia, _control)):
        lineas, valor, limite_, alcance = calculo(modelo, dentro)
        lineas = [*comunes, *lineas]
        estado = _ambito(peor([x["estado"] for x in lineas]), lineas, existente)
        salida.append(fila(*texto, estado, valor=valor, limite=limite_, detalle=lineas, alcance=alcance))
    return salida


def _veei(_modelo, dentro):
    lineas = []
    sin_uso = [z for z in dentro if z["uso"] is None]
    sin_datos = [z for z in dentro if z["uso"] and (z["w"] is None or not z["datos"].get("lux"))]
    if sin_uso:
        lineas.append(_pendientes(sin_uso, "sin uso HE 3 (ILUMINACIONARQ o la ficha del recinto)"))
    if sin_datos:
        lineas.append(_pendientes(sin_datos, "sin potencia o sin iluminancia (ILUMINACIONARQ)"))
    for z in dentro:
        if z in sin_uso or z in sin_datos or z["area"] <= 0:
            continue
        lux = z["datos"]["lux"]
        valor, tope = veei(z["w"], z["area"], lux), limite(z["uso"], lux)
        lineas.append(detalle(f"{z['r']['nombre']}: {_num(z['w'], 0)} W, {_num(z['area'])} m², {_num(lux, 0)} lux; VEEI {_num(valor)}, "
                              f"máximo {_num(tope, 1)}", "CUMPLE" if valor <= tope + 1e-9 else "INCUMPLE", [z["r"]["handle"]]))
    return (lineas, _cuantos(len(dentro), "recinto", "recintos"), "de 2,5 a 10 según el uso",
            "VEEI = potencia × 100 / (superficie útil × iluminancia media mantenida). La potencia incluye los equipos auxiliares. La "
            "iluminancia sale de su cálculo luminotécnico: el plugin no la calcula. Excluye el alumbrado de emergencia")


def _potencia(_modelo, dentro):
    lineas, grupos = [], {}
    faltan = [z for z in dentro if z["uso"] is None or z["w"] is None or not z["datos"].get("lux")]
    for z in dentro:
        if z not in faltan:
            grupos.setdefault(grupo_potencia(z["uso"], z["datos"]["lux"]), []).append(z)
    if faltan:
        lineas.append(_pendientes(faltan, "sin uso, potencia o iluminancia"))
    for nombre, zonas_ in grupos.items():
        w, area = math.fsum(z["w"] for z in zonas_), math.fsum(z["area"] for z in zonas_)
        if area <= 0:
            continue
        lineas.append(detalle(f"{nombre}: {_num(w, 0)} W en {_num(area)} m², {_num(w / area)} W/m²; máximo {POTENCIA[nombre]}",
                              "CUMPLE" if w / area <= POTENCIA[nombre] + 1e-9 else "INCUMPLE", [z["r"]["handle"] for z in zonas_]))
    total = math.fsum(z["w"] or 0.0 for z in dentro)
    return lineas, f"{_num(total, 0)} W declarados", "5, 10 o 25 W/m²", "Suma los recintos de cada fila de la tabla 3.2"


def _control(modelo, dentro):
    lineas = []
    sin = [z for z in dentro if not z["datos"].get("control")]
    if sin:
        lineas.append(_pendientes(sin, "sin sistema de control (ILUMINACIONARQ)"))
    for z in dentro:
        r, control = z["r"], z["datos"].get("control")
        esporadico = z["uso"] in ESPORADICO or r["grupos"] & GRUPOS_ESPORADICO
        if control == "manual":
            lineas.append(detalle(f"{r['nombre']}: falta el encendido por horario centralizado"
                                  + (", la detección de presencia o el pulsador temporizado" if esporadico else ""),
                                  "INCUMPLE", [r["handle"]]))
        elif control in ("presencia", "pulsador") and not esporadico:
            lineas.append(detalle(f"{r['nombre']}: la presencia o el pulsador solo sustituyen al horario en zonas de uso esporádico",
                                  "REVISAR", [r["handle"]]))
        elif control:
            lineas.append(detalle(f"{r['nombre']}: {dict((v, t) for t, v in CONTROL)[control].lower()}", "CUMPLE", [r["handle"]]))
        linea = _natural(modelo, z)
        if linea:
            lineas.append(linea)
    return (lineas, _cuantos(len(dentro), "recinto", "recintos"), "manual y horario; luz natural si T·Aw/A > 0,11",
            "La luz natural se exige a menos de 5 m de una ventana si además el obstáculo de enfrente deja θ > 65°, o si el patio es "
            "bastante ancho. El modelo no tiene esos obstáculos ni la transmisión luminosa T. No mira los lucernarios")


def _natural(modelo, z):
    """Línea de la luz natural de un recinto, o None si no puede exigirse."""
    r, uso, declarado = z["r"], z["uso"], z["datos"].get("natural")
    if uso in SIN_LUZ_NATURAL:
        return None
    cristal, muros = _ratio_natural(r)
    if not cristal:
        return None
    fachada = _fachada(modelo, r, muros)
    if fachada > 0 and cristal / fachada <= LUZ_NATURAL:
        return None                                              # ni con T = 1 y todo el hueco de vidrio
    if declarado:
        return detalle(f"{r['nombre']}, luz natural: " + ("con regulación automática" if declarado == "si" else
                                                          "declarada no exigible"), "CUMPLE", [r["handle"]])
    cuanto = f" si T pasa de {_num(LUZ_NATURAL * fachada / cristal)} y θ, de 65°" if fachada > 0 else ""
    return detalle(f"{r['nombre']}, luz natural: puede hacer falta regulación automática{cuanto}. Declárelo con ILUMINACIONARQ",
                   "REVISAR", [r["handle"]])
