# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: dotación de instalaciones contra incendios que exige la tabla 1.1 del DB-SI 4, por uso.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-SI 4 sin interfaz.

``usos`` reparte la superficie construida, la ocupación y las alturas entre los
usos de la tabla; ``dotacion`` dice qué instalaciones exige cada uno y ``filas``
lo compara con lo declarado en DATOSCTE. El aparcamiento se evalúa aparte del
resto del edificio. No diseña las instalaciones (RD 513/2017).
"""
from __future__ import annotations

import math

from .cumplimiento import numero_comprobado as _num, detalle, fila, peor
from .planta_recintos import llano

#: rótulos de la tabla, que son también el comienzo de las etiquetas SI de los recintos
VIVIENDA, ADMINISTRATIVO, HOTEL, HOSPITAL, DOCENTE, COMERCIAL, PUBLICO, GARAJE = USOS = (
    "Residencial vivienda", "Administrativo", "Residencial público", "Hospitalario", "Docente", "Comercial",
    "Pública concurrencia", "Aparcamiento")
DECLARABLES = (
    ("extintores", "Extintores portátiles"), ("bie", "Bocas de incendio equipadas"), ("columna_seca", "Columna seca"),
    ("alarma", "Sistema de alarma"), ("deteccion", "Sistema de detección"),
    ("extincion", "Instalación automática de extinción"), ("ascensor_emergencia", "Ascensor de emergencia"))
DEFECTOS = {**{clave: "" for clave, _t in DECLARABLES}, "hidrantes": None, "cocina": None, "robotizado": False}

# Tabla 1.1: superficies construidas (m²) y alturas de evacuación (m) que se superan para exigir cada instalación.
BIE = {ADMINISTRATIVO: 2000, HOTEL: 1000, DOCENTE: 2000, COMERCIAL: 500, PUBLICO: 500, GARAJE: 500}
COLUMNA = {VIVIENDA: 24, ADMINISTRATIVO: 24, HOTEL: 24, HOSPITAL: 15, DOCENTE: 24, COMERCIAL: 24, PUBLICO: 24}
ALARMA = {ADMINISTRATIVO: 1000, HOTEL: 500, DOCENTE: 1000, COMERCIAL: 1000}
DETECCION = {ADMINISTRATIVO: 2000, HOTEL: 500, DOCENTE: 2000, COMERCIAL: 2000, PUBLICO: 1000, GARAJE: 500}
DETECCION_TODO = {ADMINISTRATIVO: 5000, DOCENTE: 5000}
HIDRANTE = {VIVIENDA: 5000, ADMINISTRATIVO: 5000, HOTEL: 2000, HOSPITAL: 2000, DOCENTE: 5000, COMERCIAL: 1000, GARAJE: 1000}
HIDRANTE_PUBLICO = (500, 5000)          # cines, teatros, auditorios y discotecas; recintos deportivos
HIDRANTE_MAS = 10000
VIVIENDA_DETECCION = 50.0               # altura de evacuación
ALOJADOS, ALARMA_PUBLICO = 50, 500      # personas
PLANTAS_COLUMNA = (3, 4)                # aparcamiento: bajo rasante, sobre rasante
EMERGENCIA, EMERGENCIA_HOSPITAL = 28.0, 15.0
HIDRANTE_ALTURA = (28.0, 6.0)           # descendente, ascendente
DENSIDAD_HIDRANTE, HIDRANTE_DENSIDAD = 0.2, 2000
EXTINCION_ALTURA, EXTINCION_HOTEL, EXTINCION_VENTAS = 80.0, (28.0, 5000), 1500
COCINA = {HOTEL: 20.0, HOSPITAL: 20.0}
COCINA_RESTO = 50.0


def hidrantes(superficie):
    """Uno hasta 10 000 m² y uno más por cada 10 000 m² adicionales o fracción."""
    return 1 + max(0, math.ceil((superficie - HIDRANTE_MAS) / HIDRANTE_MAS))


def dotacion(uso, *, superficie, descendente=0.0, ascendente=0.0, personas=0.0, alojados=0.0, ventas=0.0,
             bajo=0, sobre=0, riesgo_alto=False, cocina=None, hay_cocina=False, robotizado=False, recorrido=True):
    """{instalación: (True | None, motivo, cantidad)} que pide la tabla 1.1; None: depende de un dato que falta."""
    s, alto, salida = superficie, max(descendente, ascendente), {}

    def pide(clave, motivo, cantidad=1, seguro=True):
        previo = salida.get(clave)
        if previo is None or (seguro and previo[0] is None) or (seguro and cantidad > previo[2]):
            salida[clave] = (True if seguro else None, motivo, cantidad)

    def supera(clave, tabla, valor, unidad):
        limite = tabla.get(uso)
        if limite is not None and valor > limite:
            pide(clave, f"{_num(valor, 0)} {unidad}, más de {limite}")

    if recorrido:
        pide("extintores", "21A-113B cada 15 m de recorrido y en los locales de riesgo especial")
    if riesgo_alto:
        pide("bie", "local de riesgo especial alto, si el riesgo es por combustibles sólidos", seguro=False)
    if uso == HOSPITAL:
        for clave in ("bie", "alarma", "deteccion"):
            pide(clave, "en todo caso")
    if not (uso == GARAJE and robotizado):
        supera("bie", BIE, s, "m²")
        # En administrativo y docente, hasta 5000 m² solo hacen falta detectores en las zonas de riesgo alto.
        if riesgo_alto or s > DETECCION_TODO.get(uso, 0):
            supera("deteccion", DETECCION, s, "m²")
    supera("alarma", ALARMA, s, "m²")
    supera("columna_seca", COLUMNA, alto, "m de altura de evacuación")
    if uso == HOTEL and alojados > ALOJADOS:
        pide("bie", f"{math.ceil(alojados)} personas alojadas, más de {ALOJADOS}")
    if uso == VIVIENDA and alto > VIVIENDA_DETECCION:
        for clave in ("alarma", "deteccion"):
            pide(clave, f"{_num(alto)} m de altura de evacuación, más de 50")
    if uso == PUBLICO and personas > ALARMA_PUBLICO:
        pide("alarma", f"{math.ceil(personas)} personas, más de {ALARMA_PUBLICO}; con megafonía")
    if uso == GARAJE:
        if bajo > PLANTAS_COLUMNA[0] or sobre > PLANTAS_COLUMNA[1]:
            pide("columna_seca", f"aparcamiento con {bajo} plantas bajo rasante y {sobre} sobre rasante")
        if robotizado:
            pide("extincion", "aparcamiento robotizado")
            pide("alarma", "aparcamiento robotizado: pulsadores de alarma")
    if descendente > EMERGENCIA or ascendente > EMERGENCIA:
        pide("ascensor_emergencia", f"plantas a más de {EMERGENCIA:.0f} m de altura de evacuación")
    elif uso == HOSPITAL and alto > EMERGENCIA_HOSPITAL:
        pide("ascensor_emergencia", "hospitalización o tratamiento intensivo a más de 15 m", seguro=False)
    if alto > EXTINCION_ALTURA or (uso == HOTEL and (alto > EXTINCION_HOTEL[0] or s > EXTINCION_HOTEL[1])):
        pide("extincion", f"{_num(alto)} m de altura de evacuación y {_num(s, 0)} m²")
    if uso == COMERCIAL and ventas > EXTINCION_VENTAS:
        pide("extincion", f"{_num(ventas, 0)} m² de ventas, si la carga de fuego supera 500 MJ/m²", seguro=False)
    limite = COCINA.get(uso, COCINA_RESTO)
    if cocina is not None and cocina > limite:
        pide("extincion", f"cocina de {_num(cocina, 0)} kW, más de {limite:.0f}")
    elif cocina is None and hay_cocina and uso not in (VIVIENDA, GARAJE):
        pide("extincion", f"si la cocina supera {limite:.0f} kW (declare la potencia)", seguro=False)

    if descendente > HIDRANTE_ALTURA[0] or ascendente > HIDRANTE_ALTURA[1]:
        pide("hidrantes", "altura de evacuación descendente de más de 28 m o ascendente de más de 6 m", hidrantes(s))
    if s >= HIDRANTE_DENSIDAD and personas / s > DENSIDAD_HIDRANTE:
        pide("hidrantes", "más de una persona cada 5 m² y al menos 2000 m²", hidrantes(s))
    if uso in HIDRANTE and s >= HIDRANTE[uso]:
        pide("hidrantes", f"{_num(s, 0)} m², desde {HIDRANTE[uso]}", hidrantes(s))
    if uso == PUBLICO and s >= HIDRANTE_PUBLICO[0]:
        que = "cines, teatros, auditorios y discotecas" + (" o recintos deportivos" if s >= HIDRANTE_PUBLICO[1] else "")
        pide("hidrantes", f"{_num(s, 0)} m²: solo en {que}", hidrantes(s), seguro=False)
    return salida


def uso_de(etiqueta):
    """Uso de la tabla al que pertenece una etiqueta SI o un uso DB-SI escrito por el usuario."""
    texto = llano(etiqueta)
    return next((u for u in USOS if texto.startswith(llano(u))), None)


def uso_por_unidad(unidades, uso_proyecto=""):
    """({unidad: uso o None}, uso principal o None). Las zonas comunes llevan el principal del edificio."""
    general, salida = uso_de(uso_proyecto), {}
    for nombre, unidad in unidades.items():
        areas = {}
        for r in unidad["recintos"]:
            uso = uso_de((r["registro"].get("cte") or {}).get("SI", ""))
            if uso and uso != GARAJE and r["interior"]:
                areas[uso] = areas.get(uso, 0.0) + r["sala"]["area"]
        if unidad["tipo"] == "otro":
            # El uso del proyecto suple al del local, salvo en edificios de viviendas: un local no es una vivienda.
            salida[nombre] = max(areas, key=areas.get) if areas else None if general == VIVIENDA else general
        elif unidad["tipo"] == "vivienda":
            salida[nombre] = VIVIENDA
    hay_vivienda = VIVIENDA in salida.values()
    principal = VIVIENDA if hay_vivienda else next((u for u in salida.values() if u), general)
    salida.update({n: principal if u["tipo"] == "comun" else None for n, u in unidades.items() if n not in salida})
    return salida, principal


def usos(modelo, unidades, zona, cota, uso_proyecto=""):
    """({uso: medidas}, [recintos sin uso]) del edificio, con el aparcamiento aparte."""
    from .incendio_si import alturas_evacuacion, ocupacion

    por_planta, reparto, faltan = [], {}, []
    interiores = [r for r in modelo["recintos"] if r["interior"]]
    for planta in modelo["construida"]:
        dentro = [r for r in interiores if 0 <= r["base"] - planta["base"] <= 0.30]
        suma = sum(r["sala"]["area"] for r in dentro)
        por_planta.append((planta["base"], planta["construida"] / suma if suma else 1.0))
    de_unidad, _principal = uso_por_unidad(unidades, uso_proyecto)
    for nombre, unidad in unidades.items():
        for r in unidad["recintos"]:
            if not r["interior"]:
                continue
            z = zona[r["id"]]
            uso = GARAJE if z.clase == "aparcamiento" else de_unidad[nombre]
            if uso is None:
                faltan.append(r)
                continue
            m = reparto.setdefault(uso, {"superficie": 0.0, "personas": 0.0, "alojados": 0.0, "ventas": 0.0,
                                         "bases": set(), "riesgo_alto": False, "hay_cocina": False})
            factor = next((f for b, f in por_planta if 0 <= r["base"] - b <= 0.30), 1.0)
            area, etiqueta = r["sala"]["area"] * factor, (r["registro"].get("cte") or {}).get("SI", "")
            m["superficie"] += area
            personas = ocupacion(r, unidad["tipo"]) or 0.0
            m["personas"] += personas
            m["alojados"] += personas if "alojamiento" in etiqueta else 0.0
            m["ventas"] += area if etiqueta.startswith("Comercial (Áreas de venta") else 0.0
            m["bases"].add(r["base"])
            m["riesgo_alto"] = m["riesgo_alto"] or z.riesgo == "alto"
            m["hay_cocina"] = m["hay_cocina"] or (unidad["tipo"] == "otro" and "cocina" in r["grupos"])
    niveles = []
    for base in sorted(r["base"] for r in interiores):
        if not niveles or base - niveles[-1] > 0.30:
            niveles.append(base)
    for m in reparto.values():
        bases = m.pop("bases")
        m["descendente"], m["ascendente"] = alturas_evacuacion(bases, cota)
        m["bajo"] = sum(1 for n in niveles if min(bases) - 0.01 <= n < cota - 1.0)
        m["sobre"] = sum(1 for n in niveles if cota - 1.0 <= n <= max(bases) + 0.01)
    return reparto, faltan


def filas(modelo, unidades, zona, cota, datos, uso_proyecto=""):
    """Una fila por instalación que pide algún uso; las demás no salen."""
    reparto, faltan = usos(modelo, unidades, zona, cota, uso_proyecto)
    salida, pedidas = [], {}
    # El origen de evacuación de una vivienda es su puerta: sin zonas comunes solo quedan los locales de riesgo especial.
    recorrido = any(u["tipo"] != "vivienda" for u in unidades.values()) or any(z.riesgo for z in zona.values())
    for uso, m in reparto.items():
        exige = dotacion(uso, **m, cocina=datos["cocina"], robotizado=datos["robotizado"],
                         recorrido=recorrido or uso != VIVIENDA)
        for clave, (seguro, motivo, cantidad) in exige.items():
            pedidas.setdefault(clave, []).append((uso, seguro, motivo, cantidad))
    if faltan:
        salida.append(fila("si4_usos", "DB-SI", "SI 4 · Uso de cada establecimiento", "DB-SI 4, tabla 1.1", "PENDIENTE",
                           detalle=[detalle(f"{r['nombre']}: sin clasificación SI (ficha del recinto)", "PENDIENTE",
                                            [r["handle"]]) for r in faltan],
                           alcance="La dotación depende del uso; estos recintos no entran en las filas siguientes"))
    resumen = "; ".join(f"{u} {_num(m['superficie'], 0)} m²" for u, m in reparto.items())
    for clave, titulo in (*DECLARABLES, ("hidrantes", "Hidrantes exteriores")):
        casos = pedidas.get(clave)
        if not casos:
            continue
        necesarios, declarado = max(c[3] for c in casos), datos[clave]
        lineas, estados = [], []
        for uso, seguro, motivo, cantidad in casos:
            if clave == "hidrantes":
                estado = "PENDIENTE" if declarado is None else "CUMPLE" if declarado >= cantidad else "INCUMPLE"
            else:
                estado = {"": "PENDIENTE", "si": "CUMPLE", "no": "INCUMPLE"}[declarado]
            if not seguro and estado != "CUMPLE":
                estado = "REVISAR"
            estados.append(estado)
            lineas.append(detalle(f"{uso}: {motivo}", estado))
        salida.append(fila(f"si4_{clave}", "DB-SI", f"SI 4 · {titulo}", "DB-SI 4, tabla 1.1", peor(estados),
                           valor=(f"declarados: {_num(declarado, 0)}" if clave == "hidrantes" and declarado is not None else
                                  {"si": "prevista", "no": "no prevista"}.get(declarado, "sin declarar")),
                           limite=f"al menos {necesarios}" if clave == "hidrantes" else
                           "exigida" if any(c[1] for c in casos) else "depende de un dato que falta", detalle=lineas,
                           alcance=f"Superficie construida por usos: {resumen}. Comprueba que está prevista (DATOSCTE), "
                                   "no su diseño ni su alcance"))
    if not pedidas and reparto:
        salida.append(fila("si4", "DB-SI", "SI 4 · Instalaciones de protección", "DB-SI 4, tabla 1.1", "NO APLICA",
                           alcance=f"La tabla no exige ninguna con estos datos: {resumen}"))
    return salida
