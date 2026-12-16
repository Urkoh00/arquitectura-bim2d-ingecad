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
from .cumplimiento import _num, detalle, fila, peor
from .geom import circulo, pasos

GIRO, GIRO_PUERTA, GIRO_TERRAZA = 1.50, 1.20, 1.20
PASILLO, PASILLO_VIVIENDA = 1.20, 1.10
ESTRECHO, LARGO_ESTRECHO = 1.00, 0.50
LARGO_CON_GIRO = 10.0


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
    salida.append(_plantas(unidades))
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


def _plantas(unidades):
    """Ascensor o rampa: más de dos plantas que salvar o más de doce viviendas fuera de la planta de acceso."""
    bases = {k: min(r["base"] for r in u["recintos"]) for k, u in unidades.items() if u["tipo"] == "vivienda"}
    if len(bases) < 2 or not any(u["tipo"] == "comun" for u in unidades.values()):
        return fila("sua9_plantas", "DB-SUA", "SUA 9 · Comunicación entre plantas", "DB-SUA 9, 1.1.2", "NO APLICA",
                    alcance="Solo en edificios con viviendas y zonas comunes")
    acceso = min(r["base"] for u in unidades.values() if u["tipo"] == "comun" for r in u["recintos"])
    niveles = []
    for base in sorted(bases.values()):
        if base > acceso + 0.5 and (not niveles or base - niveles[-1] > 0.5):
            niveles.append(base)
    fuera = sum(1 for b in bases.values() if b > acceso + 0.5)
    exige = len(niveles) > 2 or fuera > 12
    return fila("sua9_plantas", "DB-SUA", "SUA 9 · Comunicación entre plantas", "DB-SUA 9, 1.1.2",
                "REVISAR" if exige else "CUMPLE", valor=f"viviendas sobre el acceso: {fuera}, en {len(niveles)} plantas",
                limite="2 plantas y 12 viviendas sin ascensor",
                detalle=[detalle("Necesita ascensor accesible o rampa accesible", "REVISAR")] if exige else [],
                alcance="El modelo no contiene ascensores. Si no hace falta, el proyecto debe prever dónde instalarlo")
