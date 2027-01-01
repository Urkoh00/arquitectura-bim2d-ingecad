# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: intervención de los bomberos (DB-SI 5): entorno declarado y huecos de acceso leídos del modelo.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-SI 5 sin interfaz.

El entorno (viales y espacio de maniobra) no está en el modelo: se declara en
DATOSCTE y se compara con 1.1 y 1.2. Los huecos de acceso por fachada (2.1) se
leen de la fachada en la que está la puerta del edificio.
"""
from __future__ import annotations

import math

from . import planta_recintos as PR
from .cumplimiento import cantidad_comprobada as _cuantos, numero_comprobado as _num, detalle, fila, peor
from .incidencias_ejecucion import primero

ALTURA = 9.0                                        # 1.2.1: altura de evacuación descendente
SEPARACION = ((15.0, 23.0), (20.0, 18.0), (math.inf, 10.0))          # 1.2.1.c
COLUMNA = 18.0                                      # 1.2.4
FONDO_DE_SACO = 20.0                                # 1.2.5
#: (clave, título, 'min'|'max', límite, unidad); sin límite, depende del edificio
MEDIDAS = (
    ("vial_ancho", "Vial de aproximación: anchura libre, en m", "min", 3.5, "m"),
    ("vial_galibo", "Vial de aproximación: gálibo, en m", "min", 4.5, "m"),
    ("vial_carga", "Vial de aproximación: capacidad portante, en kN/m²", "min", 20.0, "kN/m²"),
    ("maniobra_ancho", "Espacio de maniobra: anchura libre, en m", "min", 5.0, "m"),
    ("maniobra_separacion", "Espacio de maniobra: separación del vehículo a la fachada, en m", "max", None, "m"),
    ("maniobra_acceso", "Espacio de maniobra: distancia hasta los accesos, en m", "max", 30.0, "m"),
    ("maniobra_pendiente", "Espacio de maniobra: pendiente, en %", "max", 10.0, "%"),
    ("maniobra_punzonamiento", "Espacio de maniobra: punzonamiento sobre 20 cm de diámetro, en kN", "min", 100.0, "kN"),
    ("columna_bomba", "Columna seca: distancia del equipo de bombeo a la conexión, en m", "max", COLUMNA, "m"),
)
CONDICIONES = (
    ("maniobra_libre", "Espacio de maniobra sin obstáculos en la altura del edificio"),
    ("curvas", "Curvas del vial con radios de 5,30 y 12,50 m y 7,20 m libres, o sin curvas"),
    ("sin_salida", "El acceso es una vía sin salida de más de 20 m"),
    ("sin_salida_maniobra", "Vía sin salida con espacio para la maniobra de los vehículos"),
    ("forestal", "Zona edificada limítrofe o interior a un área forestal"),
)
DEFECTOS = {**{m[0]: None for m in MEDIDAS}, **{c[0]: "" for c in CONDICIONES}}
ALFEIZAR, HUECO, ENTRE_EJES = 1.20, (0.80, 1.20), 25.0                # 2.1
PLANO = 3.0                                         # retranqueo con el que dos paños son la misma fachada
TOL = 1e-6


def separacion(altura):
    return primero((valor for hasta, valor in SEPARACION if altura <= hasta + TOL), "el valor queda fuera de la tabla")


def entorno(altura, datos, columna_seca):
    """[(estado, frase)] del vial y del espacio de maniobra, con altura de evacuación de más de 9 m."""
    salida = []
    for clave, titulo, sentido, limite, unidad in MEDIDAS:
        if clave == "columna_bomba" and not columna_seca:
            continue
        limite, valor = separacion(altura) if limite is None else limite, datos[clave]
        nombre, signo = titulo.rsplit(", en ", 1)[0].replace(":", ","), "mínimo" if sentido == "min" else "máximo"
        if valor is None:
            salida.append(("PENDIENTE", f"{nombre}: sin declarar, {signo} {_num(limite, 1)} {unidad}"))
            continue
        # La bomba, «a menos de 18 m».
        bien = valor + TOL >= limite if sentido == "min" else (
            valor < limite if clave == "columna_bomba" else valor <= limite + TOL)
        salida.append(("CUMPLE" if bien else "INCUMPLE",
                       f"{nombre}: {_num(valor, 1)} {unidad}, {signo} {_num(limite, 1)}"))
    estado = {"": "PENDIENTE", "si": "CUMPLE", "no": "INCUMPLE"}
    for clave, titulo in CONDICIONES[:2]:
        salida.append((estado[datos[clave]], titulo))
    if datos["sin_salida"] == "":
        salida.append(("PENDIENTE", CONDICIONES[2][1] + ": sin declarar"))
    elif datos["sin_salida"] == "si":
        salida.append((estado[datos["sin_salida_maniobra"]], CONDICIONES[3][1]))
    return salida


def _accesos(modelo, unidades, cota):
    """Puertas del edificio a la calle en la planta de acceso, con la normal de su fachada."""
    hay_comunes = any(u["tipo"] == "comun" for u in unidades.values())
    salida = []
    for unidad in unidades.values():
        if hay_comunes and unidad["tipo"] != "comun":
            continue
        for r in unidad["recintos"]:
            if not r["interior"] or abs(r["base"] - cota) > 1.0 or r["grupos"] & {"garaje", "trastero"}:
                continue
            salida += [_vano(modelo, h, signo) for h, signo in r["huecos"]
                       if h["tipo"] != "window" and PR.en_fachada(modelo, h, signo)]
    return salida


def _vano(modelo, hueco, signo):
    """Centro del hueco en la cara exterior y normal hacia fuera."""
    fuera, dentro = hueco["caras"][-signo], hueco["caras"][signo]
    largo = math.dist(fuera, dentro)
    return {"hueco": hueco, "centro": fuera, "normal": ((fuera[0] - dentro[0]) / largo, (fuera[1] - dentro[1]) / largo)}


def _misma_fachada(acceso, vano):
    n, m = acceso["normal"], vano["normal"]
    fuera = (vano["centro"][0] - acceso["centro"][0]) * n[0] + (vano["centro"][1] - acceso["centro"][1]) * n[1]
    return n[0] * m[0] + n[1] * m[1] > math.cos(math.radians(10)) and abs(fuera) <= PLANO


def _valido(hueco, recinto):
    registro = hueco["registro"]
    return (hueco["base"] - recinto["base"] <= ALFEIZAR + TOL and float(registro["width"]) + TOL >= HUECO[0]
            and float(registro["height"]) + TOL >= HUECO[1])


def huecos(modelo, unidades, cota, manejadores):
    """[(estado, frase, manejadores)] de los huecos de acceso de cada planta en la fachada del acceso."""
    accesos = _accesos(modelo, unidades, cota)
    if not accesos:
        return [("PENDIENTE", "No hay puerta del edificio a la calle en el modelo: no se sabe cuál es la fachada", [])]
    plantas = {}
    for r in modelo["recintos"]:
        if r["interior"] and r["base"] > cota + 1.0:
            clave = next((b for b in plantas if abs(b - r["base"]) <= 0.30), r["base"])
            plantas.setdefault(clave, []).append(r)
    salida = []
    for base, recintos in sorted(plantas.items()):
        todos = [(_vano(modelo, h, signo), r) for r in recintos for h, signo in r["huecos"] if PR.en_fachada(modelo, h, signo)]
        mejor = None
        for acceso in accesos:
            n = acceso["normal"]
            ejes = sorted((v["centro"][1] * n[0] - v["centro"][0] * n[1], v["hueco"]["id"]) for v, r in todos
                          if _misma_fachada(acceso, v) and _valido(v["hueco"], r))
            salto = max((b[0] - a[0] for a, b in zip(ejes, ejes[1:])), default=0.0)
            caso = (not ejes, salto, ejes)
            mejor = caso if mejor is None or caso[:2] < mejor[:2] else mejor
        vacia, salto, ejes = mejor
        ids = [manejadores.get(i, i) for _s, i in ejes]
        if vacia:
            salida.append(("INCUMPLE", f"Planta a {_num(base)} m: ningún hueco de 0,80 × 1,20 m con alféizar de 1,20 m o "
                                       "menos en la fachada del acceso", []))
        elif salto > ENTRE_EJES + TOL:
            salida.append(("INCUMPLE", f"Planta a {_num(base)} m: {_num(salto)} m entre ejes de huecos consecutivos, máximo 25",
                           ids))
        else:
            salida.append(("CUMPLE", f"Planta a {_num(base)} m: {_cuantos(len(ejes), 'hueco', 'huecos')} de acceso", ids))
    return salida


def filas(modelo, unidades, altura, cota, datos, columna_seca, manejadores):
    """Entorno y huecos de acceso; con 9 m o menos de altura de evacuación no se exigen."""
    uno = ("si5_entorno", "DB-SI", "SI 5 · Aproximación y espacio de maniobra", "DB-SI 5, 1.1 y 1.2")
    dos = ("si5_huecos", "DB-SI", "SI 5 · Accesibilidad por fachada", "DB-SI 5, 2.1")
    bosque = [("REVISAR", "Área forestal: franja de 25 m sin vegetación, camino perimetral de 5 m y dos accesos, o uno con "
                          "fondo de saco de 12,50 m de radio (1.2.6)")] if datos["forestal"] == "si" else []
    valor = f"altura de evacuación {_num(altura)} m"
    nota = "" if datos["forestal"] else " Si el edificio está junto a un área forestal, declárelo en DATOSCTE (1.2.6)."
    if altura <= ALTURA + TOL:
        return [fila(*uno, "REVISAR" if bosque else "NO APLICA", valor=valor, limite="más de 9,00 m",
                     detalle=[detalle(t, e) for e, t in bosque],
                     alcance="Solo se exige con más de 9 m de altura de evacuación descendente." + nota),
                fila(*dos, "NO APLICA", valor=valor, limite="más de 9,00 m",
                     alcance="Solo en las fachadas con espacio de maniobra exigido")]
    casos, vanos = entorno(altura, datos, columna_seca) + bosque, huecos(modelo, unidades, cota, manejadores)
    return [fila(*uno, peor([e for e, _t in casos]), valor=valor, limite=f"a {separacion(altura):.0f} m de la fachada",
                 detalle=[detalle(t, e) for e, t in casos],
                 alcance="Compara lo declarado en DATOSCTE; el entorno no está en el modelo." + nota),
            fila(*dos, peor([e for e, _t, _h in vanos]), valor=valor, limite="0,80 × 1,20 m; alféizar 1,20 m; ejes a 25 m",
                 detalle=[detalle(t, e, h) for e, t, h in vanos],
                 alcance="Huecos de la fachada en la que está la puerta del edificio, con las medidas del vano de obra. No "
                         "comprueba rejas, celosías ni otros obstáculos")]
