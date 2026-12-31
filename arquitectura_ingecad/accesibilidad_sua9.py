# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: itinerario accesible de las zonas comunes y viviendas accesibles (DB-SUA 9 y Anejo A).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-SUA 9: lo que la geometría del modelo permite comprobar, sin interfaz.

Dentro de las viviendas solo se exige en las que deban ser accesibles: se
marcan con UNIDADUSO. En las zonas comunes se comprueba el itinerario:
puertas, pasillos y espacios para giro. Los pavimentos, las pendientes, los
mecanismos y las fuerzas de apertura no están en el modelo.
"""
from __future__ import annotations

from . import openings as OP
from . import planta_recintos as PR
from .cumplimiento import numero_comprobado as _num, detalle, fila, peor
from .geom import circulo, pasos

GIRO, GIRO_PUERTA, GIRO_TERRAZA = 1.50, 1.20, 1.20
PASILLO, PASILLO_VIVIENDA = 1.20, 1.10
ESTRECHO, LARGO_ESTRECHO = 1.00, 0.50
LARGO_CON_GIRO = 10.0
#: sin ascensor: plantas que se pueden salvar, viviendas y m² útiles de otros usos fuera del acceso (1.1.2)
PLANTAS, VIVIENDAS, OTROS_M2 = 2, 12, 200.0
OTROS_AMPLIA = 1000.0
#: m entre la puerta del ascensor y el círculo de giro: el grueso del muro y de las puertas de planta
ANTE_ASCENSOR = 0.50


def _cabe(recinto, diametro, muebles=True, barridos=True):
    ocupado = PR.obstaculos(recinto, barridos=barridos, muebles=muebles)
    mayor, _c = circulo.mayor(recinto["sala"]["outer"], recinto["sala"]["holes"], ocupado)
    return mayor


def _puertas(recintos, anota, abatir_fuera=False):
    vistos = set()
    for r in recintos:
        for hueco, signo in r["huecos"]:
            if hueco["tipo"] != "door":
                continue
            registro = hueco["registro"]
            if hueco["id"] not in vistos:
                vistos.add(hueco["id"])
                marco, abierta = OP.clear_width(registro)
                anota(f"{r['nombre']}: puerta con {_num(marco)} m libres en el marco y {_num(abierta)} m abierta; "
                      "mínimo 0,80 y 0,78", "CUMPLE" if OP.sua_accessible(registro) else "INCUMPLE", [hueco["id"]])
            # Ø 1,20 m libre del barrido, en las dos caras de la puerta
            cerca = circulo.mas_cercano(r["sala"]["outer"], r["sala"]["holes"], PR.obstaculos(r, muebles=True),
                                        GIRO_PUERTA, hueco["caras"][signo])
            if cerca is None or cerca[0] > GIRO_PUERTA:
                anota(f"{r['nombre']}: junto a la puerta no cabe un círculo libre de Ø {_num(GIRO_PUERTA)} m",
                      "INCUMPLE", [hueco["id"]])
            else:
                anota("", "CUMPLE")


def _pasillo(r, minimo, anota):
    medida, junto = PR.anchura_de_paso(r)
    if medida is None:
        anota(f"{r['nombre']}: sin caras paralelas que medir", "REVISAR", [r["handle"]])
        return 0.0
    ancho, largo = medida
    estado = "CUMPLE"
    if ancho + 1e-3 < minimo:
        estado = "REVISAR" if ancho + 1e-3 >= ESTRECHO and largo <= LARGO_ESTRECHO + 1e-3 else "INCUMPLE"
    anota(f"{r['nombre']}: {_num(ancho)} m de anchura en {_num(largo)} m; mínimo {_num(minimo)}"
          + (" (estrechamiento puntual: compruebe que dista 0,65 m de huecos y giros)" if estado == "REVISAR" else ""),
          estado, [r["handle"]])
    if estado == "CUMPLE" and junto and junto[0] + 1e-3 < minimo:
        anota(f"{r['nombre']}: {_num(junto[0])} m junto a la escalera; compruebe si es zona de paso", "REVISAR",
              [r["handle"]])
    return max(l for _a, l in pasos.anchuras(r["sala"]["outer"], r["sala"]["holes"]))


def _recoger():
    lineas, estados = [], []

    def anota(texto, estado, handles=()):
        estados.append(estado)
        if estado != "CUMPLE":
            lineas.append(detalle(texto, estado, handles))
    return lineas, estados, anota


def filas(modelo, tipo_edificio, manejadores):
    unidades = PR.unidades(modelo, tipo_edificio)
    articulo = "DB-SUA 9 y Anejo A"
    limites = "puertas 0,80 m; pasillos 1,20 o 1,10 m; giro Ø 1,50 m"
    alcance = ("Puertas, anchura de pasillos y espacios para giro. No comprueba pendientes, pavimentos, mecanismos "
               "ni la posición de los tiradores")
    if unidades.get("", {}).get("recintos"):
        return [fila("sua9", "DB-SUA", "SUA 9 · Accesibilidad", articulo, "PENDIENTE",
                     detalle=[detalle("Asigne las unidades de uso (UNIDADUSO)", "PENDIENTE")], alcance=alcance)]
    residencial = all(u["tipo"] in ("vivienda", "comun") for u in unidades.values())
    comunes = [r for u in unidades.values() if u["tipo"] in ("comun", "otro") for r in u["recintos"] if r["interior"]]
    salida = []
    lineas, estados, anota = _recoger()
    for r in comunes:
        if r["grupos"] & {"garaje", "trastero", "escalera"}:
            continue
        largo = 0.0
        if r["grupos"] & {"paso"}:
            largo = _pasillo(r, PASILLO_VIVIENDA if residencial else PASILLO, anota)
        if r["grupos"] & {"acceso"} or largo > LARGO_CON_GIRO:
            mayor = _cabe(r, GIRO)
            anota(f"{r['nombre']}: círculo libre de Ø {_num(mayor)} m, mínimo {_num(GIRO)}",
                  "CUMPLE" if mayor + 1e-3 >= GIRO else "INCUMPLE", [r["handle"]])
    if comunes:
        _puertas([r for r in comunes if not r["grupos"] & {"garaje", "trastero"}], anota)
    salida.append(fila("sua9_itinerario", "DB-SUA", "SUA 9 · Itinerario accesible en zonas comunes", articulo,
                       peor(estados), valor=f"{len(comunes)} recintos" if comunes else "", limite=limites,
                       detalle=_con_handles(lineas, manejadores), alcance=alcance))
    salida.append(_plantas(modelo, unidades))
    accesibles = {k: u for k, u in unidades.items() if u["tipo"] == "vivienda" and u["accesible"]}
    if not accesibles:
        salida.append(fila("sua9_vivienda", "DB-SUA", "SUA 9 · Viviendas accesibles", articulo, "NO APLICA",
                           alcance="Dentro de la vivienda solo se exige en las que deban ser accesibles; márquelas "
                                   "con UNIDADUSO si la reserva le obliga"))
        return salida
    lineas, estados, anota = _recoger()
    for nombre, unidad in accesibles.items():
        banos = []
        dentro = [r for r in unidad["recintos"]]
        for r in dentro:
            if r["grupos"] & {"paso"}:
                _pasillo(r, PASILLO_VIVIENDA, anota)
            pide = GIRO if r["interior"] else GIRO_TERRAZA
            if r["grupos"] & {"acceso", "estar", "dormitorio", "cocina", "baño"} or not r["interior"]:
                # en el vestíbulo el giro puede invadirlo el barrido de las puertas
                mayor = _cabe(r, pide, barridos=not r["grupos"] & {"acceso"})
                cabe = mayor + 1e-3 >= pide
                texto = f"{nombre}, {r['nombre']}: círculo libre de Ø {_num(mayor)} m, mínimo {_num(pide)}"
                if "baño" in r["grupos"]:
                    banos.append((cabe, texto, r["handle"]))
                else:
                    anota(texto, "CUMPLE" if cabe else "INCUMPLE", [r["handle"]])
        if banos and not any(c for c, _t, _h in banos):
            for _c, texto, handle in banos:
                anota(texto, "INCUMPLE", [handle])
        elif banos:
            anota("", "CUMPLE")
        _puertas([r for r in dentro if r["interior"] and not r["grupos"] & {"garaje", "trastero"}], anota)
    salida.append(fila("sua9_vivienda", "DB-SUA", "SUA 9 · Viviendas accesibles", articulo, peor(estados),
                       valor=f"{len(accesibles)} viviendas", limite="giro Ø 1,50 m; pasillos 1,10 m; puertas 0,80 m",
                       detalle=_con_handles(lineas, manejadores),
                       alcance="Giro en vestíbulo, estancias, cocina y un baño, con los muebles dibujados. La cama, la "
                               "encimera y los aparatos se revisan aparte (baño accesible de BLOQUE)"))
    return salida


def _con_handles(lineas, manejadores):
    for linea in lineas:
        linea["handles"] = [manejadores.get(h, h) for h in linea["handles"]]
    return lineas


def _plantas(modelo, unidades):
    """Ascensor accesible: cuándo hace falta (1.1.2) y si alguno del modelo lo resuelve."""
    articulo = "DB-SUA 9, 1.1.2 y Anejo A"
    viviendas = {k: u for k, u in unidades.items() if u["tipo"] == "vivienda"}
    otros = [r for u in unidades.values() if u["tipo"] == "otro" for r in u["recintos"] if r["interior"]]
    comun = dict(clave="sua9_plantas", documento="DB-SUA", exigencia="SUA 9 · Comunicación entre plantas", articulo=articulo)
    if not any(u["tipo"] == "comun" for u in unidades.values()) or (len(viviendas) < 2 and not otros):
        return fila(estado="NO APLICA", alcance="Solo en edificios con zonas comunes", **comun)
    acceso = PR.cota_de_acceso(modelo, [r for u in unidades.values() if u["tipo"] == "comun" for r in u["recintos"]])
    accesos = {k: min(r["base"] for r in u["recintos"] if r["interior"]) for k, u in viviendas.items()
               if any(r["interior"] for r in u["recintos"])}

    def plantas(cotas):
        salida = []
        for cota in sorted(c for c in cotas if c > acceso + 0.5):
            if not salida or cota - salida[-1] > 0.5:
                salida.append(cota)
        return salida

    pisos, pisos_otros = plantas(accesos.values()), plantas(r["base"] for r in otros)
    fuera = sum(1 for c in accesos.values() if c > acceso + 0.5)
    utiles = sum(r["util"]["area"] for r in otros if r["base"] > acceso + 0.5)
    adaptadas = [accesos[k] for k, u in viviendas.items() if u["accesible"] and accesos.get(k, acceso) > acceso + 0.5]
    motivos = [texto for cumple, texto in (
        (len(pisos) > PLANTAS, f"hay que salvar {len(pisos)} plantas"),
        (fuera > VIVIENDAS, f"hay {fuera} viviendas fuera de la planta de acceso"),
        (len(pisos_otros) > PLANTAS, f"hay que salvar {len(pisos_otros)} plantas de otros usos"),
        (utiles > OTROS_M2, f"hay {_num(utiles, 0)} m² útiles de otros usos fuera de la planta de acceso"),
        (bool(adaptadas), "hay viviendas accesibles fuera de la planta de acceso")) if cumple]
    destinos = sorted({*pisos, *pisos_otros})
    amplia = any(u["accesible"] for u in viviendas.values()) or utiles > OTROS_AMPLIA
    lineas, resueltos = [], False
    for ascensor in modelo["ascensores"]:
        propias, bien = _ascensor(modelo, unidades, ascensor, [acceso, *destinos], amplia)
        lineas += propias
        resueltos = resueltos or bien
    if motivos and not resueltos:
        lineas.insert(0, detalle(f"Necesita ascensor accesible: {'; '.join(motivos)}" + (
            "" if modelo["ascensores"] else ". No hay ninguno en el modelo (ASCENSORARQ)"), "INCUMPLE"))
    # Si la norma no lo exige, un ascensor que no es accesible se señala, pero no incumple.
    estado = "CUMPLE" if resueltos or not motivos else "INCUMPLE"
    if not motivos and lineas and not resueltos:
        estado, lineas = "REVISAR", [{**linea, "estado": "REVISAR"} for linea in lineas]
    return fila(estado=estado, valor=f"plantas sobre el acceso: {len(destinos)}; viviendas: {fuera}; "
                                     f"ascensores: {len(modelo['ascensores'])}",
                limite="2 plantas, 12 viviendas o 200 m² de otros usos sin ascensor", detalle=lineas,
                alcance="Cabina, paso, paradas y giro ante la puerta. La norma también admite una rampa accesible "
                        "(RAMPAARQ, que comprueba SUA 1, 4.3), pero aquí solo se busca el ascensor. Botonera y señalización no se comprueban. Si no hace falta ascensor, el "
                        "proyecto debe prever dónde instalarlo", **comun)


def _ascensor(modelo, unidades, ascensor, cotas, amplia):
    """(líneas con lo que falla, sirve) de un ascensor para comunicar ``cotas``."""
    from . import ascensores as AS

    datos, lineas = ascensor["datos"], []
    tipos = {r["id"]: u["tipo"] for u in unidades.values() for r in u["recintos"]}

    def falla(texto):
        lineas.append(detalle(f"{datos['name']}: {texto}", "INCUMPLE", [ascensor["handle"]]))

    for criterio, valor, limite, estado in AS.comprobaciones(datos, amplia):
        if estado != "CUMPLE":
            falla(f"{criterio.lower()} {valor} (límite {limite})")
    for cota in cotas:
        if not any(abs(p - cota) <= 0.30 for p in ascensor["paradas"]):
            falla(f"no para en la planta a {_num(cota)} m")
            continue
        recintos = [(cara, r) for cara, delante in AS.embarques_planta(datos)
                    if (r := PR.recinto_en(modelo, delante, cota + 0.2, 1.0)) is not None and tipos.get(r["id"]) == "comun"]
        if not recintos:
            falla(f"en la planta a {_num(cota)} m no abre a una zona común")
            continue
        giros = [circulo.mas_cercano(r["sala"]["outer"], r["sala"]["holes"], PR.obstaculos(r), GIRO, cara)
                 for cara, r in recintos]
        if not any(g is not None and g[0] <= ANTE_ASCENSOR for g in giros):
            falla(f"en la planta a {_num(cota)} m no cabe el giro de Ø {_num(GIRO)} m ante la puerta")
    return lineas, not lineas
