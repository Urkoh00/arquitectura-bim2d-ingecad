# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: filas de habitabilidad del panel (Decreto 10/2019 de Extremadura).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Condiciones mínimas de habitabilidad por recinto, sin interfaz.

Son autonómicas: las reglas van en ``NORMAS``, con sus provincias, su fuente
y sus umbrales. Añadir otra comunidad es añadir una entrada, no otro código.
Sin provincia en PROYECTOARQ no se supone ninguna norma.
"""
from __future__ import annotations

from . import cubiertas_huecos_recintos, fijos
from . import planta_recintos as PR
from .cumplimiento import numero_comprobado as _num, detalle, fila, peor
from .geom import circulo

NORMAS = {
    "extremadura_2019": {
        "nombre": "Decreto 10/2019 de Extremadura",
        "provincias": ("Badajoz", "Cáceres"),
        "util_minima": 25.0, "altura": 2.50, "altura_baja": 2.20, "bajos": {"baño", "acceso", "paso"},
        "circulo": 1.20, "iluminacion": 1 / 10, "ventilacion": 1 / 20,
        "pasillo": 1.00, "estrechamiento": 0.90, "largo_estrechamiento": 0.50,
    },
}
RESIDENCIAL = ("ViviendaUnifamiliar", "BloqueDeViviendaCompleto", "ViviendaIndividualEnBloque")
#: espacios de relación, comida, cocina, descanso y acceso; el baño va aparte (basta uno)
CON_CIRCULO = {"estar", "cocina", "dormitorio", "acceso"}
CON_LUZ = {"estar", "cocina", "dormitorio", "despacho"}


def norma(general):
    from .datos_partida import emplazamiento

    provincia = emplazamiento(general)["provincia"]
    return provincia, next((n for n in NORMAS.values() if provincia in n["provincias"]), None)


def practicable(registro):
    """m² que abre una ventana o puerta exterior; una corredera de dos hojas abre la mitad."""
    if registro.get("operation") == "FIXED":
        return 0.0
    from .fijos import modulo

    registro = modulo(registro)                     # los fijos iluminan, pero no ventilan
    area = float(registro["width"]) * float(registro["height"])
    if registro.get("operation") == "SLIDING" and int(registro.get("leaves") or 1) >= 2:
        return area / 2
    return area


def luz_y_aire(recinto):
    """(m² de huecos que iluminan, m² practicables) al exterior."""
    luz = aire = 0.0
    for hueco, signo in recinto["huecos"]:
        if not PR.al_exterior(hueco, signo):
            continue
        registro = hueco["registro"]
        area = float(registro["width"]) * float(registro["height"])
        if hueco["tipo"] == "window":
            luz += area
        elif hueco["tipo"] == "door":
            hoja = fijos.modulo(registro)
            luz += (float(hoja["width"]) * float(hoja["height"]) * float(registro.get("he_fraccion_vidrio") or 0.0)
                    + fijos.area_vidrio(registro))
        else:
            continue
        aire += practicable(registro)
    for pieza, parte in recinto.get("cubierta", ()):
        de_luz, de_aire = cubiertas_huecos_recintos.luz_y_aire(pieza)
        luz += de_luz * parte
        aire += de_aire * parte
    return luz, aire


def circulo_libre(recinto, diametro):
    """(diámetro máximo, separación a la puerta de un círculo de ``diametro``), fuera de los barridos."""
    sala, ocupado = recinto["sala"], PR.obstaculos(recinto)
    mayor, _centro = circulo.mayor(sala["outer"], sala["holes"], ocupado)
    if mayor + 1e-3 < diametro:
        return mayor, None
    puertas = [hueco["caras"][signo] for hueco, signo in recinto["huecos"] if hueco["tipo"] != "window"]
    cerca = [c for p in puertas
             if (c := circulo.mas_cercano(sala["outer"], sala["holes"], ocupado, diametro, p)) is not None]
    return mayor, min((c[0] for c in cerca), default=None)


def filas(modelo, general, tipo_edificio):
    provincia, n = norma(general)
    if tipo_edificio not in RESIDENCIAL:
        return [fila("hab", "Habitabilidad", "Habitabilidad", "norma autonómica", "NO APLICA",
                     alcance="Solo se exige en viviendas")]
    if not provincia:
        return [fila("hab", "Habitabilidad", "Habitabilidad", "norma autonómica", "PENDIENTE",
                     detalle=[detalle("Indique la provincia del proyecto (PROYECTOARQ)", "PENDIENTE")],
                     alcance="Las condiciones de habitabilidad dependen de la comunidad autónoma")]
    if n is None:
        return [fila("hab", "Habitabilidad", "Habitabilidad", "norma autonómica", "NO COMPROBADO",
                     alcance=f"El plugin solo conoce el Decreto 10/2019 de Extremadura; aplique el de {provincia}")]
    viviendas = {k: u for k, u in PR.unidades(modelo, tipo_edificio).items() if u["tipo"] == "vivienda"}
    sin_asignar = [r for r in modelo["recintos"] if not r["unidad"]] if not viviendas else []
    if sin_asignar:
        return [fila("hab", "Habitabilidad", "Habitabilidad", n["nombre"], "PENDIENTE",
                     detalle=[detalle("Asigne los recintos a sus viviendas (UNIDADUSO)", "PENDIENTE")],
                     alcance=n["nombre"])]
    return [_util(viviendas, n), _altura(viviendas, n), _circulo(viviendas, n), _luz(viviendas, n),
            _pasillos(viviendas, n)]


def _recintos(viviendas, interiores=True):
    return [(k, r) for k, u in viviendas.items() for r in u["recintos"] if r["interior"] or not interiores]


def _util(viviendas, n):
    lineas, estados, menor = [], [], None
    for nombre, unidad in viviendas.items():
        dentro = [r for r in unidad["recintos"] if r["interior"] and not r["grupos"] & {"garaje"}]
        area = sum(r["util"]["area"] for r in dentro if float(r["registro"]["height"]) >= 1.5)
        menor = area if menor is None else min(menor, area)
        estado = "CUMPLE" if area + 1e-6 >= n["util_minima"] else "INCUMPLE"
        estados.append(estado)
        lineas.append(detalle(f"{nombre}: {_num(area)} m² útiles", estado))
    return fila("hab_util", "Habitabilidad", "Superficie útil mínima", "Anexo I, 2.1.B", peor(estados),
                valor=_num(menor, unidad="m²"), limite=_num(n["util_minima"], unidad="m²"), detalle=lineas,
                alcance=f"{n['nombre']}. Sin garaje; con la escalera interior descontada")


def _altura(viviendas, n):
    lineas, estados = [], []
    for nombre, r in _recintos(viviendas):
        if r["grupos"] & {"garaje", "trastero", "escalera"}:
            continue
        minima = n["altura_baja"] if r["grupos"] and r["grupos"] <= n["bajos"] else n["altura"]
        alto = float(r["registro"]["height"])
        if alto + 1e-6 >= minima:
            estado = "CUMPLE"
        elif alto + 1e-6 >= n["altura_baja"]:
            estado = "REVISAR"
        else:
            estado = "INCUMPLE"
        estados.append(estado)
        if estado != "CUMPLE":
            lineas.append(detalle(f"{nombre}, {r['nombre']}: {_num(alto)} m libres, mínimo {_num(minima)}"
                                  + (" (2,20 m solo en el 40 % de la estancia)" if estado == "REVISAR" else ""),
                                  estado, [r["handle"]]))
    return fila("hab_altura", "Habitabilidad", "Altura libre", "Anexo I, 2.1.B", peor(estados),
                limite=f"{_num(n['altura'])} m; {_num(n['altura_baja'])} m en baños, vestíbulos y pasillos",
                detalle=lineas, alcance=f"{n['nombre']}. Cada recinto tiene una sola altura en el modelo")


def _circulo(viviendas, n):
    lineas, estados, menor = [], [], None
    d = n["circulo"]
    for nombre, unidad in viviendas.items():
        banos = []
        for r in unidad["recintos"]:
            if not r["interior"] or not r["grupos"] & (CON_CIRCULO | {"baño"}):
                continue
            mayor, separacion = circulo_libre(r, d)
            cabe = mayor + 1e-3 >= d
            texto = f"{nombre}, {r['nombre']}: círculo libre de Ø {_num(mayor)} m"
            if cabe and separacion is not None:
                texto += f"; el de {_num(d)} m queda a {_num(separacion)} m de la puerta"
            if r["grupos"] & {"baño"}:
                banos.append((cabe, texto, r["handle"]))
                continue
            menor = mayor if menor is None else min(menor, mayor)
            estados.append("CUMPLE" if cabe else "INCUMPLE")
            lineas.append(detalle(texto, estados[-1], [r["handle"]]))
        if banos:                                        # basta con que quepa en uno
            alguno = any(cabe for cabe, _t, _h in banos)
            estados.append("CUMPLE" if alguno else "INCUMPLE")
            lineas += [detalle(t, "CUMPLE" if cabe or alguno else "INCUMPLE", [h]) for cabe, t, h in banos]
    return fila("hab_circulo", "Habitabilidad", "Círculo libre junto a la puerta", "Anexo I, 2.1.A", peor(estados),
                valor=f"Ø {_num(menor)} m" if menor is not None else "", limite=f"Ø {_num(d)} m", detalle=lineas,
                alcance=f"{n['nombre']}. Fuera del barrido de las puertas, de los pilares y de los muebles "
                        "dibujados; en los baños basta uno. La cercanía a la puerta la valora usted")


def _luz(viviendas, n):
    lineas, estados = [], []
    for nombre, r in _recintos(viviendas):
        if not r["grupos"] & CON_LUZ:
            continue
        area = r["util"]["area"]
        luz, aire = luz_y_aire(r)
        faltas = []
        if luz + 1e-6 < n["iluminacion"] * area:
            faltas.append(f"iluminación {_num(luz)} m² de {_num(n['iluminacion'] * area)}")
        if aire + 1e-6 < n["ventilacion"] * area:
            faltas.append(f"ventilación {_num(aire)} m² de {_num(n['ventilacion'] * area)}")
        estados.append("INCUMPLE" if faltas else "CUMPLE")
        if faltas:
            lineas.append(detalle(f"{nombre}, {r['nombre']}: " + "; ".join(faltas), "INCUMPLE", [r["handle"]]))
    return fila("hab_luz", "Habitabilidad", "Iluminación y ventilación natural", "Anexo I, 2.3", peor(estados),
                valor=f"{len(estados)} estancias" if estados else "", limite="1/10 y 1/20 de la superficie útil",
                detalle=lineas,
                alcance=f"{n['nombre']}. Superficie del hueco; en puertas, su fracción de vidrio. Una corredera "
                        "de dos hojas abre la mitad. Las ventanas de tejado y de buhardilla cuentan para el "
                        "recinto que tienen debajo, si no hay un forjado entre los dos")


def _pasillos(viviendas, n):
    lineas, estados, menor = [], [], None
    for nombre, r in _recintos(viviendas):
        if not r["grupos"] & {"paso"}:
            continue
        medida, junto = PR.anchura_de_paso(r)
        if medida is None:
            estados.append("REVISAR")
            lineas.append(detalle(f"{nombre}, {r['nombre']}: sin caras paralelas que medir", "REVISAR", [r["handle"]]))
            continue
        ancho, largo = medida
        menor = ancho if menor is None else min(menor, ancho)
        estado = "CUMPLE"
        if ancho + 1e-3 < n["pasillo"]:
            corto = ancho + 1e-3 >= n["estrechamiento"] and largo <= n["largo_estrechamiento"] + 1e-3
            estado = "REVISAR" if corto else "INCUMPLE"
            lineas.append(detalle(f"{nombre}, {r['nombre']}: {_num(ancho)} m en {_num(largo)} m"
                                  + (": estrechamiento puntual, compruebe que dista 0,65 m de las puertas"
                                     if corto else ""), estado, [r["handle"]]))
        elif junto and junto[0] + 1e-3 < n["pasillo"]:
            estado = "REVISAR"
            lineas.append(detalle(f"{nombre}, {r['nombre']}: {_num(junto[0])} m junto a la escalera; compruebe si es "
                                  "zona de paso", estado, [r["handle"]]))
        estados.append(estado)
    return fila("hab_pasillos", "Habitabilidad", "Anchura de pasillos", "Anexo I, 2.1.B", peor(estados),
                valor=_num(menor, unidad="m") if menor is not None else "", limite="1,00 m; 0,90 m en 0,50 m", detalle=lineas,
                alcance=f"{n['nombre']}. Recintos de uso pasillo o distribuidor")
