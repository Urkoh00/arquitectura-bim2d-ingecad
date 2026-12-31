# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: demanda de agua caliente sanitaria (Anejos F y G) y contribución renovable mínima del DB-HE 4.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-HE 4, sin interfaz.

Las viviendas y sus dormitorios salen del modelo; lo demás se declara en
DATOSCTE, pestaña Agua caliente. Cada sistema aporta la parte de la demanda que
cubre por su fracción renovable, como en los comentarios del apartado 3.1.
"""
from __future__ import annotations

import math

from .cumplimiento import cantidad_comprobada as _cuantos, numero_comprobado as _num, detalle, fila, peor
from .incidencias_ejecucion import primero

LITROS = 28                                          # l/día·persona a 60 °C
#: tabla a-Anejo F: personas según los dormitorios; la columna «≥6» manda sobre la «6», que da una menos
PERSONAS = {1: 1.5, 2: 3, 3: 4, 4: 5, 5: 6, 6: 7}
#: tabla b-Anejo F: (viviendas hasta, factor de centralización)
CENTRALIZACION = ((3, 1), (10, 0.95), (20, 0.90), (50, 0.85), (75, 0.80), (100, 0.75), (math.inf, 0.70))
#: tabla c-Anejo F: l/día·persona a 60 °C
CRITERIOS = {"Hospitales y clínicas": 55, "Ambulatorio y centro de salud": 41, "Hotel de 5 estrellas": 69, "Hotel de 4 estrellas": 55,
             "Hotel de 3 estrellas": 41, "Hotel o hostal de 2 estrellas": 34, "Camping": 21, "Hostal o pensión de 1 estrella": 28,
             "Residencia": 41, "Centro penitenciario": 28, "Albergue": 24, "Vestuarios y duchas colectivas": 21, "Escuela sin ducha": 4,
             "Escuela con ducha": 21, "Cuarteles": 28, "Fábricas y talleres": 21, "Oficinas": 2, "Gimnasios": 21, "Restaurantes": 8,
             "Cafeterías": 1}
UMBRAL, GRANDE = 100, 5000                           # l/d: 1.1.a y 3.1.1
MINIMO, MINIMO_REDUCIDO = 70, 60                     # %
SCOP_MINIMO = {"electrica": 2.5, "termica": 1.15}    # 3.1.4
#: Anejo G, 2: °C por metro de altitud, de octubre a marzo y de abril a septiembre
GRADIENTE = (0.0066, 0.0033)
CALOR = 1.163                                        # Wh/(l·K), calor específico del agua
DIAS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
#: tabla a-Anejo G por provincia: (altitud de la capital, °C de enero a diciembre)
AGUA_FRIA = {
    'Albacete': (686, (7, 8, 9, 11, 14, 17, 19, 19, 17, 13, 9, 7)),
    'Alicante/Alacant': (8, (11, 12, 13, 14, 16, 18, 20, 20, 19, 16, 13, 12)),
    'Almería': (16, (12, 12, 13, 14, 16, 18, 20, 21, 19, 17, 14, 12)),
    'Araba/Álava': (540, (7, 7, 8, 10, 12, 14, 16, 16, 14, 12, 8, 7)),
    'Asturias': (232, (9, 9, 10, 10, 12, 14, 15, 16, 15, 13, 10, 9)),
    'Ávila': (1131, (6, 6, 7, 9, 11, 14, 17, 16, 14, 11, 8, 6)),
    'Badajoz': (186, (9, 10, 11, 13, 15, 18, 20, 20, 18, 15, 12, 9)),
    'Balears, Illes': (15, (11, 11, 12, 13, 15, 18, 20, 20, 19, 17, 14, 12)),
    'Barcelona': (12, (9, 10, 11, 12, 14, 17, 19, 19, 17, 15, 12, 10)),
    'Bizkaia': (6, (9, 10, 10, 11, 13, 15, 17, 17, 16, 14, 11, 10)),
    'Burgos': (929, (5, 6, 7, 9, 11, 13, 16, 16, 14, 11, 7, 6)),
    'Cáceres': (459, (9, 10, 11, 12, 14, 18, 21, 20, 19, 15, 11, 9)),
    'Cádiz': (14, (12, 12, 13, 14, 16, 18, 19, 20, 19, 17, 14, 12)),
    'Cantabria': (11, (10, 10, 11, 11, 13, 15, 16, 16, 16, 14, 12, 10)),
    'Castellón/Castelló': (27, (10, 11, 12, 13, 15, 18, 19, 20, 18, 16, 12, 11)),
    'Ceuta': (40, (11, 11, 12, 13, 14, 16, 18, 18, 17, 15, 13, 12)),
    'Ciudad Real': (628, (7, 8, 10, 11, 14, 17, 20, 20, 17, 13, 10, 7)),
    'Córdoba': (106, (10, 11, 12, 14, 16, 19, 21, 21, 19, 16, 12, 10)),
    'Coruña, A': (26, (10, 10, 11, 12, 13, 14, 16, 16, 15, 14, 12, 11)),
    'Cuenca': (999, (6, 7, 8, 10, 13, 16, 18, 18, 16, 12, 9, 7)),
    'Gipuzkoa': (12, (9, 9, 10, 11, 12, 14, 16, 16, 15, 14, 11, 9)),
    'Girona': (70, (8, 9, 10, 11, 14, 16, 19, 18, 17, 14, 10, 9)),
    'Granada': (683, (8, 9, 10, 12, 14, 17, 20, 19, 17, 14, 11, 8)),
    'Guadalajara': (685, (7, 8, 9, 11, 14, 17, 19, 19, 16, 13, 9, 7)),
    'Huelva': (30, (12, 12, 13, 14, 16, 18, 20, 20, 19, 17, 14, 12)),
    'Huesca': (488, (7, 8, 10, 11, 14, 16, 19, 18, 17, 13, 9, 7)),
    'Jaén': (568, (9, 10, 11, 13, 16, 19, 21, 21, 19, 15, 12, 9)),
    'León': (838, (6, 6, 8, 9, 12, 14, 16, 16, 15, 11, 8, 6)),
    'Lleida': (182, (7, 9, 10, 12, 15, 17, 20, 19, 17, 14, 10, 7)),
    'Lugo': (454, (7, 8, 9, 10, 11, 13, 15, 15, 14, 12, 9, 8)),
    'Madrid': (655, (8, 8, 10, 12, 14, 17, 20, 19, 17, 13, 10, 8)),
    'Málaga': (11, (12, 12, 13, 14, 16, 18, 20, 20, 19, 16, 14, 12)),
    'Melilla': (15, (12, 13, 13, 14, 16, 18, 20, 20, 19, 17, 14, 13)),
    'Murcia': (39, (11, 11, 12, 13, 15, 17, 19, 20, 18, 16, 13, 11)),
    'Navarra': (490, (7, 8, 9, 10, 12, 15, 17, 17, 16, 13, 9, 7)),
    'Ourense': (139, (8, 10, 11, 12, 14, 16, 18, 18, 17, 13, 11, 9)),
    'Palencia': (734, (6, 7, 8, 10, 12, 15, 17, 17, 15, 12, 9, 6)),
    'Palmas, Las': (13, (15, 15, 16, 16, 17, 18, 19, 19, 19, 18, 17, 16)),
    'Pontevedra': (27, (10, 11, 11, 13, 14, 16, 17, 17, 16, 14, 12, 10)),
    'Rioja, La': (385, (7, 8, 10, 11, 13, 16, 18, 18, 16, 13, 10, 8)),
    'Salamanca': (800, (6, 7, 8, 10, 12, 15, 17, 17, 15, 12, 8, 6)),
    'Santa Cruz de Tenerife': (5, (15, 15, 16, 16, 17, 18, 20, 20, 20, 18, 17, 16)),
    'Segovia': (1002, (6, 7, 8, 10, 12, 15, 18, 18, 15, 12, 8, 6)),
    'Sevilla': (11, (11, 11, 13, 14, 16, 19, 21, 21, 20, 16, 13, 11)),
    'Soria': (1063, (5, 6, 7, 9, 11, 14, 17, 16, 14, 11, 8, 6)),
    'Tarragona': (69, (10, 11, 12, 14, 16, 18, 20, 20, 19, 16, 12, 11)),
    'Teruel': (912, (6, 7, 8, 10, 12, 15, 18, 17, 15, 12, 8, 6)),
    'Toledo': (629, (8, 9, 11, 12, 15, 18, 21, 20, 18, 14, 11, 8)),
    'Valencia/València': (13, (10, 11, 12, 13, 15, 17, 19, 20, 18, 16, 13, 11)),
    'Valladolid': (698, (6, 8, 9, 10, 12, 15, 18, 18, 16, 12, 9, 7)),
    'Zamora': (649, (6, 8, 9, 10, 13, 16, 18, 18, 16, 12, 9, 7)),
    'Zaragoza': (199, (8, 9, 10, 12, 15, 17, 20, 19, 17, 14, 10, 8)),
}
NINGUNO = "ninguno"
CONSUMO = (("Sin declarar", ""), ("No consumen agua caliente", NINGUNO), *((c, c) for c in CRITERIOS))
BOMBA = (("Sin bomba de calor, o sin declarar", ""), ("Eléctrica", "electrica"), ("Accionada por calor", "termica"))
DEFECTOS = {"centralizada": "", "consumo": "", "personas": None, "perdidas": None, "bomba": "", "scop": None, "cubre_bomba": None,
            "solar": None, "fotovoltaica": None, "cubre_biomasa": None, "renovable_biomasa": None}


def personas(dormitorios):
    return PERSONAS[min(max(dormitorios, 1), max(PERSONAS))]


def centralizacion(viviendas):
    return primero((f for hasta, f in CENTRALIZACION if viviendas <= hasta), "el valor queda fuera de la tabla")


def demanda_viviendas(dormitorios, centralizada):
    """l/d a 60 °C, sin pérdidas, de las viviendas con esos dormitorios."""
    return LITROS * math.fsum(map(personas, dormitorios)) * (centralizacion(len(dormitorios)) if centralizada else 1.0)


def agua_fria(provincia, altitud):
    """°C de cada mes en la localidad (Anejo G)."""
    capital, meses = AGUA_FRIA[provincia]
    desnivel = altitud - capital
    return [t - GRADIENTE[1 if 3 <= i <= 8 else 0] * desnivel for i, t in enumerate(meses)]


def energia_mensual(litros, fria):
    """kWh de cada mes para calentar ``litros`` al día hasta 60 °C."""
    return [litros * d * CALOR * (60.0 - t) / 1000.0 for d, t in zip(DIAS, fria)]


def exigida(litros):
    return MINIMO_REDUCIDO if litros < GRANDE else MINIMO


def contribucion(datos):
    """(% renovable de la demanda, [textos], [lo que falta], % cubierto)."""
    textos, faltan, total, cubierto = [], [], 0.0, 0.0
    if datos["bomba"]:
        scop, cubre = datos["scop"], datos["cubre_bomba"]
        if scop is None or cubre is None:
            faltan.append("SCOPdhw de la bomba de calor y parte de la demanda que cubre")
        else:
            minimo = SCOP_MINIMO[datos["bomba"]]
            parte = cubre * (1.0 - 1.0 / scop) if scop >= minimo - 1e-9 else 0.0
            cubierto += cubre
            total += parte
            textos.append(f"Bomba de calor: cubre {_num(cubre, 0)} % con SCOPdhw {_num(scop)}; aporta {_num(parte, 1)} %"
                          + ("" if parte or not cubre else f", porque no llega a {_num(minimo)}"))
    for clave, nombre in (("solar", "Solar térmica"), ("fotovoltaica", "Fotovoltaica para el agua caliente")):
        if datos[clave]:
            cubierto += datos[clave]
            total += datos[clave]
            textos.append(f"{nombre}: {_num(datos[clave], 1)} %")
    if datos["cubre_biomasa"]:
        if datos["renovable_biomasa"] is None:
            faltan.append("parte renovable de la biomasa o de la red de distrito")
        else:
            parte = datos["cubre_biomasa"] * datos["renovable_biomasa"] / 100.0
            cubierto += datos["cubre_biomasa"]
            total += parte
            textos.append(f"Biomasa o red de distrito: cubre {_num(datos['cubre_biomasa'], 0)} %; aporta {_num(parte, 1)} %")
    return total, textos, faltan, cubierto


def filas(modelo, unidades, general, datos, residencial, *, datos_calculo=None):
    comun = ("he4", "DB-HE", "HE 4 · Energía renovable para el agua caliente", "DB-HE 4, 1 y 3.1; Anejos F y G")
    alcance = ("Demanda a 60 °C. El reparto entre sistemas y sus rendimientos salen de su cálculo mensual. No cubre las piscinas "
               "climatizadas ni el calor residual, y no comprueba que la bomba de calor prepare el agua a 45 °C o más")
    viviendas, sin_dormitorio, desglose = [], [], []
    for nombre, u in unidades.items():
        if u["tipo"] == "vivienda":
            n = sum(1 for r in u["recintos"] if r["interior"] and "dormitorio" in r["grupos"])
            viviendas.append(n)
            if not n:
                sin_dormitorio.append(nombre)
            if datos_calculo is not None:
                desglose.append({"nombre": nombre, "dormitorios": max(n, 1), "dormitorios_supuestos": not bool(n),
                                 "ocupacion_personas": personas(n), "litros_dia": demanda_viviendas([n], False)})
    otros = not viviendas and not residencial or any(u["tipo"] == "otro" for u in unidades.values())
    lineas, demanda, seguro = [], 0.0, True
    sueltos = [r for n, u in unidades.items() if not n for r in u["recintos"]]
    if residencial and sueltos:
        lineas.append(detalle(f"{_cuantos(len(sueltos), 'recinto', 'recintos')} sin unidad de uso: pueden faltar viviendas "
                              "(UNIDADUSO)", "PENDIENTE", [r["handle"] for r in sueltos]))
        seguro = False
    if viviendas:
        centralizada = datos["centralizada"] == "si"
        litros = demanda_viviendas(viviendas, centralizada)
        demanda += litros
        factor = f", factor {_num(centralizacion(len(viviendas)))}" if centralizada else ""
        lineas.append(detalle(f"{_cuantos(len(viviendas), 'vivienda', 'viviendas')} con {sum(viviendas)} dormitorios{factor}: "
                              f"{_num(litros, 0)} l/d", "CUMPLE"))
        if sin_dormitorio:
            lineas.append(detalle(f"Sin recintos de uso dormitorio, se cuenta uno: {', '.join(sin_dormitorio)}", "REVISAR"))
        if not datos["centralizada"] and len(viviendas) > CENTRALIZACION[0][0]:
            lineas.append(detalle("Declare en DATOSCTE si el agua caliente es centralizada: reduce la demanda", "PENDIENTE"))
    if otros or datos["consumo"] not in ("", NINGUNO):
        if not datos["consumo"] or (datos["consumo"] != NINGUNO and datos["personas"] is None):
            lineas.append(detalle("Declare en DATOSCTE el consumo de los usos que no son vivienda y sus personas", "PENDIENTE"))
            seguro = False
        elif datos["consumo"] != NINGUNO:
            litros = CRITERIOS[datos["consumo"]] * datos["personas"]
            demanda += litros
            lineas.append(detalle(f"{datos['consumo']}, {_num(datos['personas'], 0)} personas: {_num(litros, 0)} l/d", "CUMPLE"))
    perdidas = datos["perdidas"]
    total = demanda * (1.0 + (perdidas or 0.0) / 100.0)
    if datos_calculo is not None:
        motivos = []
        determinado = seguro and (bool(modelo["recintos"]) or datos["consumo"] == NINGUNO)
        if not determinado:
            motivos.append("Faltan recintos, unidades de uso o el consumo declarado para completar la demanda.")
        if viviendas and not datos["centralizada"] and len(viviendas) > CENTRALIZACION[0][0]:
            motivos.append("No se ha declarado si el agua caliente es centralizada; el cálculo existente no aplica reducción.")
        if sin_dormitorio:
            motivos.append("El cálculo cuenta un dormitorio supuesto en: " + ", ".join(sin_dormitorio) + ".")
        factor = centralizacion(len(viviendas)) if viviendas and datos["centralizada"] == "si" else 1.0
        for unidad in desglose:
            unidad["litros_dia"] *= factor
        ocupacion = math.fsum(personas(n) for n in viviendas)
        if datos["consumo"] not in ("", NINGUNO) and datos["personas"] is not None:
            ocupacion += datos["personas"]
        datos_calculo["demanda_acs"] = {
            "litros_dia_60C": demanda if determinado else None,
            "ocupacion_personas": ocupacion if determinado else None,
            "energia_mensual_kWh": None, "perdidas_mensual_kWh": None,
            "motivo_perdidas": ("Pérdidas sin declarar en DATOSCTE." if perdidas is None else
                                f"Solo se declara un {perdidas:g} % global; no un reparto mensual en kWh."),
            "perdidas_porcentaje": perdidas, "unidades": desglose, "origen": "calculo",
            "centralizada_declarada": datos["centralizada"] or None, "factor_centralizacion": factor,
            "motivo": " ".join(motivos) or None,
        }
    valor = f"{_num(total, 0)} l/d"
    if perdidas is None and demanda:
        valor += " sin pérdidas"
    if seguro and total <= UMBRAL and (perdidas is not None or not demanda):
        if datos_calculo is not None:
            _energia(total, general, datos_calculo=datos_calculo)
        return fila(*comun, "NO APLICA", valor=valor, limite="más de 100 l/d", detalle=lineas, alcance=alcance)
    if perdidas is None and demanda:
        lineas.append(detalle("Declare en DATOSCTE las pérdidas por distribución, acumulación y recirculación", "PENDIENTE"))
    lineas += _energia(total, general, datos_calculo=datos_calculo)
    aporta, textos, faltan, cubierto = contribucion(datos)
    lineas += [detalle(t, "CUMPLE") for t in textos] + [detalle("Declare en DATOSCTE: " + t, "PENDIENTE") for t in faltan]
    pide = exigida(total)
    if cubierto > 100.0 + 1e-6:
        lineas.append(detalle(f"Los sistemas suman {_num(cubierto, 0)} % de la demanda: no pueden pasar del 100 %", "REVISAR"))
    elif not textos and not faltan:
        lineas.append(detalle("Declare en DATOSCTE con qué se calienta el agua", "PENDIENTE"))
    elif not faltan:
        cumple = aporta >= pide - 1e-9
        lineas.append(detalle(f"Contribución renovable: {_num(aporta, 1)} %; mínima, {pide} %", "CUMPLE" if cumple else "INCUMPLE"))
    estado = peor([x["estado"] for x in lineas])
    if estado == "INCUMPLE" and general["he_global"].get("intervencion", "nueva") != "nueva":
        estado = "REVISAR"
        lineas.append(detalle("En un edificio existente solo se exige con reforma íntegra, cambio de uso o de la generación térmica, o "
                              "una ampliación de los supuestos del apartado 1.1.c", "REVISAR"))
    return fila(*comun, estado, valor=valor, limite=f"al menos {pide} % renovable", detalle=lineas, alcance=alcance)


def _energia(litros, general, *, datos_calculo=None):
    from .datos_partida import emplazamiento

    sitio = emplazamiento(general)
    exportar = datos_calculo.get("demanda_acs") if datos_calculo is not None else None
    if exportar is not None:
        exportar["motivo_energia"] = "No hay demanda completa o faltan provincia y altitud."
    if not litros:
        if exportar is not None and exportar["litros_dia_60C"] == 0:
            exportar["energia_mensual_kWh"] = [0.0] * 12
            exportar["motivo_energia"] = None
        return []
    if not sitio["provincia"] or sitio["altitud"] is None:
        return [detalle("Indique la provincia y la altitud (PROYECTOARQ) para la demanda mensual de energía", "PENDIENTE")]
    meses = energia_mensual(litros, agua_fria(sitio["provincia"], sitio["altitud"]))
    if exportar is not None and exportar["litros_dia_60C"] is not None:
        # Es la misma serie que se usa en el texto, sin analizar números redactados.
        exportar["energia_mensual_kWh"] = meses
        exportar["motivo_energia"] = None
    return [detalle(f"Demanda de energía: {_num(math.fsum(meses), 0)} kWh al año ("
                    + ", ".join(f"{m} {_num(v, 0)}" for m, v in zip(MESES, meses)) + ")", "CUMPLE")]
