# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: potencia mínima de generación eléctrica renovable del DB-HE 5.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-HE 5, sin interfaz. La superficie construida sale del modelo; lo demás, de DATOSCTE, pestaña Fotovoltaica."""
from __future__ import annotations

import math

from .cumplimiento import numero_comprobado as _num, detalle, fila, peor
from .indice_orden import entidades as entidades_de_orden

UMBRAL = 1000.0                                      # m² construidos
F_VIVIENDA, F_OTROS = 0.005, 0.010                   # kW/m²
CUBIERTA = (0.1, 0.5)                                # P2 = 0,1·(0,5·Sc − Soc)
DEFECTOS = {"potencia": None, "cubierta": None, "captadores": None, "imposible": ""}


def minima(factor, construida, cubierta, captadores=0.0):
    """Pmin en kW: la menor de P1 y P2, nunca negativa."""
    return max(0.0, min(factor * construida, CUBIERTA[0] * (CUBIERTA[1] * cubierta - captadores)))


def _cubiertas(dibujo):
    """m² en planta de las cubiertas del modelo que se pueden medir."""
    from .architectural import metadata
    from .cubiertas_cad import leer
    from .geom import polygon as P

    total = 0.0
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") != "roof":
            continue
        try:
            solucion = leer(entidad)["solution"]
        except (ValueError, KeyError):
            continue
        total += math.fsum(abs(P.area(f["outer"])) for f in solucion["facets"])
    return total


def filas(dibujo, modelo, unidades, general, datos, residencial):
    comun = ("he5", "DB-HE", "HE 5 · Generación eléctrica renovable", "DB-HE 5, 1 y 3")
    alcance = ("Superficie construida con el aparcamiento interior y sin las zonas exteriores comunes. Si hay varios edificios en la "
               "parcela, la norma suma los de todos. No comprueba la producción")
    construida = math.fsum(p["construida"] for p in modelo["construida"])
    valor = f"{_num(construida, 0)} m² construidos"
    if construida <= UMBRAL:
        return fila(*comun, "NO APLICA", valor=valor, limite="más de 1000 m² construidos", alcance=alcance)
    tipos = {u["tipo"] for n, u in unidades.items()}
    # Con viviendas y otros usos, o con recintos sin asignar, el factor queda entre los dos: se miran los extremos.
    solo_vivienda = residencial and not tipos & {"otro", ""}
    sin_vivienda = not residencial and "vivienda" not in tipos
    factores = (F_VIVIENDA,) * 2 if solo_vivienda else (F_OTROS,) * 2 if sin_vivienda else (F_VIVIENDA, F_OTROS)
    lineas, potencia, cubierta = [], datos["potencia"], datos["cubierta"]
    if len(set(factores)) > 1:
        lineas.append(detalle("Hay viviendas y otros usos, o recintos sin unidad: el factor va de 0,005 a 0,010 kW/m²", "CUMPLE"))
    altos = [minima(f, construida, math.inf if cubierta is None else cubierta, datos["captadores"] or 0.0) for f in factores]
    limite = f"{_num(altos[0])} kW" + (f" a {_num(altos[1])} kW" if altos[1] - altos[0] > 5e-3 else "")
    if cubierta is None:
        medida = _cubiertas(dibujo)
        limite += " o menos, según la cubierta"
        pista = f". Las del modelo miden {_num(medida, 0)} m² en planta" if medida else ""
    if not altos[1]:
        lineas.append(detalle("Con esa cubierta no se exige potencia", "CUMPLE"))
    elif potencia is None:
        lineas.append(detalle("Declare en DATOSCTE la potencia prevista" + ("" if cubierta is not None else
                              " y los m² de cubierta no transitable" + pista), "PENDIENTE"))
    elif potencia >= altos[1] - 1e-9:
        lineas.append(detalle(f"Potencia prevista: {_num(potencia)} kW", "CUMPLE"))
    elif cubierta is None:
        lineas.append(detalle(f"Potencia prevista: {_num(potencia)} kW. Declare los m² de cubierta no transitable, que pueden "
                              "reducir la mínima" + pista, "PENDIENTE"))
    elif datos["imposible"] == "si":
        lineas.append(detalle(f"Potencia prevista: {_num(potencia)} kW. Justifique por qué no se alcanza la mínima, con sus alternativas, "
                              "y que es la mayor posible (3.2)", "REVISAR"))
    elif potencia >= altos[0] - 1e-9:
        lineas.append(detalle(f"Potencia prevista: {_num(potencia)} kW. Depende de cómo se reparta la superficie entre los usos", "REVISAR"))
    else:
        lineas.append(detalle(f"Potencia prevista: {_num(potencia)} kW", "INCUMPLE"))
    estado = peor([x["estado"] for x in lineas])
    if estado == "INCUMPLE" and general["he_global"].get("intervencion", "nueva") != "nueva":
        estado = "REVISAR"
        lineas.append(detalle("En un edificio existente solo se exige con reforma íntegra, cambio de uso característico o más de "
                              "1000 m² ampliados; en la ampliación se cuenta solo lo ampliado", "REVISAR"))
    return fila(*comun, estado, valor=valor, limite=limite, detalle=lineas, alcance=alcance)
