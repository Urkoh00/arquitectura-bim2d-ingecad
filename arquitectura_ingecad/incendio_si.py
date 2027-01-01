# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sectores, separaciones, ocupación y evacuación que se pueden leer del modelo (DB-SI).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-SI 1 y DB-SI 3 con los datos del modelo, y reunión de las demás secciones, sin interfaz.

Comprueba superficies, ocupación, recorridos, anchuras, tipo de escalera y
puertas de ascensor. La resistencia al fuego de muros, puertas, forjados y
pilares está en ``incendio_zonas``; las fachadas, en ``incendio_fachadas``; la
dotación, en ``incendio_instalaciones``, y los bomberos, en ``incendio_bomberos``.

El recorrido se mide desde la puerta de cada vivienda, que es el origen de
evacuación, por dentro de las zonas comunes. Es el camino más corto: el
Anejo A lo mide sobre el eje de los pasillos, algo más largo.
"""
from __future__ import annotations

import math

from . import escaleras as E
from . import planta_recintos as PR
from .cumplimiento import numero_comprobado as _num, detalle, fila, peor
from .indice_orden import entidades as entidades_de_orden

SECTOR = 2500.0
#: m² por persona (tabla 2.1) de cada etiqueta SI del recinto; None = ocupación nula
DENSIDAD = {
    "Cualquiera (Zonas de ocupación ocasional)": None, "Cualquiera (Aseos de planta)": 3,
    "Residencial vivienda (Plantas de vivienda)": 20, "Residencial público (Zonas de alojamiento)": 20,
    "Residencial público (Salones de uso múltiple)": 1,
    "Residencial público (Uso público: sótano, planta baja y entreplanta)": 2,
    "Aparcamiento (Actividad sujeta a horarios)": 15, "Aparcamiento (En otros casos)": 40,
    "Administrativo (Plantas o zonas de oficinas)": 10,
    "Administrativo (Vestíbulos generales y zonas de uso público)": 2,
    "Docente (Conjunto de la planta o del edificio)": 10, "Docente (Locales diferentes de aulas)": 5,
    "Docente (Aulas)": 1.5, "Docente (Aulas de escuelas infantiles)": 2,
    "Docente (Aulas de enseñanza primaria)": 1.5, "Docente (Aulas de enseñanza secundaria)": 1.5,
    "Docente (Salas de lectura de bibliotecas)": 2, "Hospitalario (Salas de espera)": 2,
    "Hospitalario (Zonas de hospitalización)": 15,
    "Hospitalario (Servicios ambulatorios y de diagnóstico)": 10,
    "Hospitalario (Tratamiento a pacientes internados)": 20,
    "Comercial (Áreas de ventas: sótano, planta baja y entreplanta)": 2,
    "Comercial (Áreas de venta: otras plantas)": 3,
    "Comercial (Centros comerciales: plantas con acceso exterior)": 3,
    "Comercial (Centros comerciales: otras plantas)": 5, "Comercial (Áreas con poco público)": 5,
    "Pública concurrencia (Zonas de espectadores, sin asientos definidos)": 0.5,
    "Pública concurrencia (Zonas de espectadores de pie)": 0.25,
    "Pública concurrencia (Zonas de público en discotecas)": 0.5,
    "Pública concurrencia (Zonas de público de pie, en bares, cafetería, etc.)": 1,
    "Pública concurrencia (Zonas de público en gimnasio con aparatos)": 5,
    "Pública concurrencia (Zonas de público en gimnasio sin aparatos)": 1.5,
    "Pública concurrencia (Piscinas, zonas de baño)": 2,
    "Pública concurrencia (Piscinas descubiertas, zonas de estancia)": 4,
    "Pública concurrencia (Piscinas públicas, vestuarios)": 3,
    "Pública concurrencia (Salones de uso múltiple)": 1,
    "Pública concurrencia (Restaurantes de «comida rápida»)": 1.2,
    "Pública concurrencia (Bares, cafeterías, restaurantes, etc.)": 1.5,
    "Pública concurrencia (Salas de espera, salas de lectura, etc.)": 2,
    "Pública concurrencia (Uso público: sótano, planta baja y entreplanta)": 2,
    "Pública concurrencia (Vestíbulos, vestuarios, etc.)": 2,
    "Pública concurrencia (Zonas de público en terminales de transporte)": 10,
    "Pública concurrencia (Zonas de servicio de bares, restaurantes, cafeterías, etc.)": 10,
    "Archivos, almacenes": 40,
}
RECORRIDO, RECORRIDO_DOS, RECORRIDO_EXTERIOR = 25.0, 35.0, 50.0
TOL_NIVEL = 0.30


def ocupacion(recinto, tipo_unidad):
    """Personas del recinto, o None si falta su clasificación SI."""
    etiqueta = (recinto["registro"].get("cte") or {}).get("SI", "")
    if etiqueta:
        if etiqueta not in DENSIDAD:
            return None                                  # por asientos u otra regla: lo decide el técnico
        densidad = DENSIDAD[etiqueta]
    elif tipo_unidad == "comun" or recinto["grupos"] & {"escalera"}:
        densidad = None
    elif recinto["grupos"] & {"garaje", "trastero"}:
        densidad = 40
    elif tipo_unidad == "vivienda":
        densidad = 20
    else:
        return None
    return recinto["util"]["area"] / densidad if densidad else 0.0


def separaciones(modelo, unidades):
    """{(unidad A, unidad B): {muro: longitud}} de los muros que separan unidades distintas."""
    de = {r["id"]: nombre for nombre, u in unidades.items() for r in u["recintos"]}
    salida = {}
    for (a, b), muros in PR.contactos(modelo).items():
        if de[a] == de[b]:
            continue
        tramo = salida.setdefault(tuple(sorted((de[a], de[b]))), {})
        for ident, largo in muros.items():
            tramo[ident] = tramo.get(ident, 0.0) + largo
    return salida


def escaleras_del_modelo(dibujo):
    """Escaleras del modelo; comparte la implementación usada por las órdenes."""
    from .architectural import metadata

    salida = []
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") == E.KIND:
            try:
                datos = E.leer(entidad)
            except ValueError:
                continue                                  # la fila de escaleras ya lo señala
            tramo = E.disposicion(datos)["tramos"][-1]
            salida.append({"datos": datos, "handle": entidad.dxf.handle,
                           "abajo": E.a_planta(datos, E.disposicion(datos)["tramos"][0]["eje"][0]),
                           "arriba": E.a_planta(datos, tramo["eje"][-1])})
    return salida

# Alias interno conservado para los módulos que aún usan este nombre.
_escaleras = escaleras_del_modelo


def recorridos(modelo, unidades, escaleras, cota_salida):
    """[(vivienda, planta, metros o None, salidas, puerta)] hasta la salida de planta más próxima."""
    from .geom.pasos import Plano

    de = {r["id"]: (nombre, u["tipo"]) for nombre, u in unidades.items() for r in u["recintos"]}
    comunes = [r for r in modelo["recintos"] if de[r["id"]][1] == "comun" and r["interior"]]
    salida = []
    bases = []
    for r in sorted(comunes, key=lambda r: r["base"]):
        if not bases or r["base"] - bases[-1] > TOL_NIVEL:
            bases.append(r["base"])
    for base in bases:
        zona = [r for r in comunes if abs(r["base"] - base) <= TOL_NIVEL]
        indice = {r["id"]: i for i, r in enumerate(zona)}
        pasos, salidas, origenes, hechos = [], [], [], set()
        for r in zona:
            for hueco, signo in r["huecos"]:
                if hueco["tipo"] == "window":
                    continue
                vecino, aqui = PR.otro(hueco, signo), hueco["caras"][signo]
                if vecino is None or not vecino["interior"]:
                    if PR.al_exterior(hueco, signo) and abs(base - cota_salida) <= 1.0:
                        salidas.append((indice[r["id"]], aqui, "exterior"))
                elif vecino["id"] in indice:
                    if hueco["id"] not in hechos:
                        hechos.add(hueco["id"])
                        pasos.append((indice[r["id"]], aqui, indice[vecino["id"]], hueco["caras"][-signo]))
                elif de[vecino["id"]][1] == "vivienda":
                    origenes.append((de[vecino["id"]][0], indice[r["id"]], aqui, hueco["id"]))
        for escalera in escaleras:
            datos = escalera["datos"]
            for cota, punto in ((datos["base"], escalera["abajo"]), (datos["base"] + datos["rise"], escalera["arriba"])):
                baja = cota > cota_salida + 1.0 and punto is escalera["arriba"]
                sube = cota < cota_salida - 1.0 and punto is escalera["abajo"]
                if abs(cota - base) <= TOL_NIVEL and (baja or sube):
                    r = PR.recinto_en(modelo, punto, base + 0.2, 1.0)
                    if r is not None and r["id"] in indice:
                        salidas.append((indice[r["id"]], punto, "escalera"))
        if not origenes:
            continue
        plano = Plano([(r["sala"]["outer"], r["sala"]["holes"] + r["sin_suelo"]) for r in zona], pasos)
        for nombre, i, punto, puerta in origenes:
            hasta = plano.distancias(i, punto)
            distancias = [d for k, p, _c in salidas if (d := hasta(k, p)) is not None]
            salida.append({"vivienda": nombre, "base": base, "metros": min(distancias, default=None),
                           "salidas": len(distancias), "al_exterior": any(c == "exterior" for _k, _p, c in salidas),
                           "puerta": puerta})
    return salida


def alturas_evacuacion(bases, cota):
    """Alturas que comparten SI 3 e instalaciones; conserva las fórmulas existentes."""
    bases = list(bases)
    return max(0.0, max(bases, default=cota) - cota), max(0.0, cota - min(bases, default=cota))


def filas(dibujo, modelo, tipo_edificio, manejadores, *, datos_calculo=None):
    from .levels import load, nivel_de_referencia

    unidades = PR.unidades(modelo, tipo_edificio)
    cota = float(nivel_de_referencia(load(dibujo)["levels"])["elevation"])
    sin_asignar = unidades.get("", {}).get("recintos", [])
    if not modelo["recintos"]:
        return [fila("si", "DB-SI", "SI · Seguridad en caso de incendio", "DB-SI 1 y 3", "NO APLICA",
                     alcance="No hay recintos en el modelo")]
    if sin_asignar:
        return [fila("si", "DB-SI", "SI · Seguridad en caso de incendio", "DB-SI 1 y 3", "PENDIENTE",
                     detalle=[detalle(f"{len(sin_asignar)} recintos sin unidad de uso: asígnelos con UNIDADUSO",
                                      "PENDIENTE", [r["handle"] for r in sin_asignar])],
                     alcance="Hace falta saber qué es vivienda, zona común u otro uso")]
    habitadas = [r["base"] for r in modelo["recintos"] if r["interior"]]
    altura, ascendente = alturas_evacuacion(habitadas, cota)
    if datos_calculo is not None:
        datos_calculo["altura_evacuacion"] = {
            "descendente_m": altura, "ascendente_m": ascendente, "por_planta": None,
            "motivo_por_planta": "Las comprobaciones no generan una tabla de alturas por planta.",
            "cota_salida_m": cota, "origen": "calculo", "motivo": None,
        }
    from . import (
        datos_cte,
        fuego,
        incendio_bomberos,
        incendio_fachadas,
        incendio_instalaciones,
    )
    from . import incendio_zonas as Z
    from .parameters_arq import load_defaults

    valores = load_defaults(dibujo)
    declaradas, datos = fuego.Declaradas(valores), datos_cte.config(valores["general"])
    con_escalera = {r["id"] for e in _escaleras(dibujo) if _comun(modelo, unidades, e)
                    for punto, base in ((e["abajo"], e["datos"]["base"]), (e["arriba"], e["datos"]["base"] + e["datos"]["rise"]))
                    if (r := PR.recinto_en(modelo, punto, base + 0.2, 1.0)) is not None}
    zona = Z.zonas(modelo, unidades, altura, cota, con_escalera)
    instalaciones = incendio_instalaciones.filas(modelo, unidades, zona, cota, datos["instalaciones"],
                                                 valores["usos"].get("uso_dbsi", ""))
    # La distancia de la bomba solo cuenta si el edificio tiene columna seca, porque se exige o porque se declara.
    columna = datos["instalaciones"]["columna_seca"] == "si" or any(f["clave"] == "si4_columna_seca" for f in instalaciones)
    return [_sector(modelo),
            *Z.filas(modelo, unidades, altura, cota, tipo_edificio, manejadores, declaradas, con_escalera),
            *_ascensores(modelo, zona, declaradas),
            *incendio_fachadas.filas(modelo, zona, declaradas, valores, datos["fachadas"], cota, manejadores),
            *_evacuacion(dibujo, modelo, unidades, altura, cota),
            *instalaciones,
            *incendio_bomberos.filas(modelo, unidades, altura, cota, datos["bomberos"], columna, manejadores)]


def _ascensores(modelo, zona, declaradas):
    """Puertas E 30 o vestíbulo en los ascensores que comunican sectores (DB-SI 1, 1.4)."""
    from . import ascensores as AS
    from . import fuego

    lineas, estados = [], []
    for ascensor in modelo["ascensores"]:
        datos, llegadas = ascensor["datos"], []
        for cota in ascensor["paradas"]:
            for _cara, delante in AS.embarques_planta(datos):
                r = PR.recinto_en(modelo, delante, cota + 0.2, 1.0)
                if r is not None and r["id"] in zona:
                    llegadas.append((cota, r, zona[r["id"]]))
        # La escalera protegida es una parte compartimentada del mismo sector, no otro sector.
        sectores = {z[:2] if z.clase in ("aparcamiento", "riesgo", "otro") else "principal" for _c, _r, z in llegadas}
        if len(sectores) < 2:
            continue
        for cota, r, z in llegadas:
            if z.clase in ("aparcamiento", "riesgo"):
                estados.append("INCUMPLE")
                lineas.append(detalle(f"{datos['name']}, parada a {_num(cota)} m: abre a {r['nombre']}; necesita "
                                      "vestíbulo de independencia", "INCUMPLE", [ascensor["handle"]]))
        clase = declaradas.de(datos)[0]
        estado = "PENDIENTE" if not clase else "CUMPLE" if fuego.cumple(clase, "E", 30) else "INCUMPLE"
        estados.append(estado)
        lineas.append(detalle(f"{datos['name']}: puertas {clase or 'sin declarar (FUEGOARQ)'}; exige E 30 o vestíbulo de "
                              "independencia en cada acceso", estado, [ascensor["handle"]]))
    if not modelo["ascensores"]:
        return []
    return [fila("si1_ascensor", "DB-SI", "SI 1 · Ascensores entre sectores", "DB-SI 1, 1.4",
                 peor(estados) if estados else "NO APLICA", limite="E 30", detalle=lineas,
                 alcance="Solo los que comunican sectores distintos. Sus muros se comprueban como separación si tienen "
                         "recinto a los dos lados")]


def _sector(modelo):
    total = sum(p["construida"] for p in modelo["construida"])
    return fila("si1_sector", "DB-SI", "SI 1 · Superficie del sector de incendio", "DB-SI 1, tabla 1.1",
                "CUMPLE" if total <= SECTOR else "REVISAR", valor=_num(total, unidad="m² construidos"),
                limite=_num(SECTOR, 0, "m²"),
                detalle=[detalle("El edificio supera un sector: compruebe cómo se divide", "REVISAR")]
                if total > SECTOR else [],
                alcance="Todo el edificio como un solo sector; con extinción automática el límite se duplica. Los "
                        "garajes integrados son siempre un sector aparte, salvo en viviendas unifamiliares")


def _evacuacion(dibujo, modelo, unidades, altura, cota):
    personas, faltan = {}, []
    for unidad in unidades.values():
        for r in unidad["recintos"]:
            if not r["interior"]:
                continue
            p = ocupacion(r, unidad["tipo"])
            if p is None:
                faltan.append(detalle(f"{r['nombre']}: sin clasificación SI (ficha del recinto)", "PENDIENTE",
                                      [r["handle"]]))
                continue
            clave = next((b for b in personas if abs(b - r["base"]) <= TOL_NIVEL), r["base"])
            personas[clave] = personas.get(clave, 0.0) + p
    total = math.ceil(sum(personas.values()) - 1e-9)
    arriba = math.ceil(sum(p for b, p in personas.items() if b > cota + 1.0) - 1e-9)
    comunes = any(u["tipo"] == "comun" for u in unidades.values())
    viviendas = [n for n, u in unidades.items() if u["tipo"] == "vivienda"]
    salida = [fila("si3_ocupacion", "DB-SI", "SI 3 · Ocupación", "DB-SI 3, tabla 2.1",
                   "PENDIENTE" if faltan else "CUMPLE", valor=f"{total} personas", detalle=faltan,
                   alcance="Dato de partida para las salidas; por plantas: " + ", ".join(
                       f"{_num(b)} m, {math.ceil(p - 1e-9)}" for b, p in sorted(personas.items())))]
    if viviendas and not comunes and len(viviendas) == len(unidades) == 1:
        salida.append(fila("si3_recorridos", "DB-SI", "SI 3 · Salidas y recorridos", "DB-SI 3, tabla 3.1", "NO APLICA",
                           alcance="El origen de evacuación es la puerta de la vivienda: dentro no hay recorrido"))
        return salida
    escaleras = [e for e in _escaleras(dibujo) if _comun(modelo, unidades, e)]
    lineas, estados, peor_metros = [], [], None
    for r in recorridos(modelo, unidades, escaleras, cota):
        planta = f"planta a {_num(r['base'])} m"
        if r["metros"] is None:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{r['vivienda']}, {planta}: no llega a ninguna salida por las zonas comunes", "PENDIENTE"))
            continue
        en_planta = next((p for b, p in personas.items() if abs(b - r["base"]) <= TOL_NIVEL), 0.0)
        limite = RECORRIDO_DOS if r["salidas"] > 1 else (
            RECORRIDO_EXTERIOR if r["al_exterior"] and en_planta <= 25 else RECORRIDO)
        estado = "CUMPLE" if r["metros"] <= limite else "INCUMPLE"
        estados.append(estado)
        if peor_metros is None or r["metros"] / limite > peor_metros[0] / peor_metros[1]:
            peor_metros = (r["metros"], limite)
        lineas.append(detalle(f"{r['vivienda']}, {planta}: {_num(r['metros'], 1)} m, máximo {limite:.0f} m", estado))
    salida.append(fila("si3_recorridos", "DB-SI", "SI 3 · Salidas y recorridos", "DB-SI 3, tabla 3.1",
                       peor(estados) if estados else "PENDIENTE",
                       valor=_num(peor_metros[0], 1, "m") if peor_metros else "",
                       limite=_num(peor_metros[1], 0, "m") if peor_metros else "",
                       detalle=lineas or [detalle("No hay puertas de vivienda a una zona común del modelo", "PENDIENTE")],
                       alcance="Desde la puerta de cada vivienda hasta la escalera o la calle, por el camino más corto"))
    salida.append(_anchuras(escaleras, modelo, unidades, altura, arriba, total, len(viviendas)))
    return salida


def _comun(modelo, unidades, escalera):
    tipos = {r["id"]: u["tipo"] for u in unidades.values() for r in u["recintos"]}
    r = PR.recinto_en(modelo, escalera["abajo"], escalera["datos"]["base"] + 0.2, 1.0) or PR.recinto_en(
        modelo, escalera["arriba"], escalera["datos"]["base"] + escalera["datos"]["rise"] + 0.2, 1.0)
    return r is not None and tipos[r["id"]] == "comun"


def _anchuras(escaleras, modelo, unidades, altura, arriba, total, viviendas):
    from . import openings as OP

    lineas, estados = [], []

    def anota(texto, estado, handles=()):
        estados.append(estado)
        if estado != "CUMPLE":
            lineas.append(detalle(texto, estado, handles))

    proteccion = "no protegida" if altura <= 14 else "protegida" if altura <= 28 else "especialmente protegida"
    for e in escaleras:
        ancho, exige = e["datos"]["width"], max(1.0, arriba / 160)
        anota(f"Escalera: {_num(ancho)} m, mínimo {_num(exige)}", "CUMPLE" if ancho + 1e-6 >= exige else "INCUMPLE",
              [e["handle"]])
        if altura > 14:
            anota(f"Escalera: con {_num(altura)} m de altura de evacuación debe ser {proteccion}", "REVISAR", [e["handle"]])
    if altura > 28 or (viviendas and total > 500):
        anota("Una sola salida no basta: más de 28 m de altura de evacuación o de 500 personas", "REVISAR")
    vistos = set()
    for unidad in unidades.values():
        if unidad["tipo"] != "comun":
            continue
        for r in unidad["recintos"]:
            for hueco, _signo in r["huecos"]:
                if hueco["tipo"] != "door" or hueco["id"] in vistos:
                    continue
                vistos.add(hueco["id"])
                libre = OP.clear_width(hueco["registro"])[0]
                anota(f"{r['nombre']}: puerta de {_num(libre)} m de paso, mínimo 0,80",
                      "CUMPLE" if libre + 1e-6 >= max(0.80, total / 200) else "INCUMPLE", [hueco["id"]])
    return fila("si3_anchuras", "DB-SI", "SI 3 · Escaleras y puertas de evacuación", "DB-SI 3, tablas 4.1 y 5.1",
                peor(estados), valor=f"altura de evacuación {_num(altura)} m; escalera {proteccion}",
                limite="puertas 0,80 m; escaleras 1,00 m", detalle=lineas,
                alcance="Escaleras y puertas de las zonas comunes, con la ocupación de todo el edificio")
