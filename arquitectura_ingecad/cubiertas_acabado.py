# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: pavimento elevado sobre plots de la cubierta plana transitable, horizontal sobre su formación de pendientes.
"""Acabado horizontal transitable sobre plots (pavimento flotante) de una cubierta plana.

Sobre la formación de pendientes y su impermeabilización, unos soportes regulables (plots)
sostienen un pavimento horizontal: el agua sigue corriendo por debajo hacia las cazoletas.
Se describe con ``modelo["raised_finish"]``::

    {"thickness": 0.03, "gap": 0.03, "module": 0.60, "material": "Baldosa sobre plots"}

- ``thickness``: espesor de la baldosa;
- ``gap``: altura mínima del plot, en el punto más alto de la cubierta bajo el pavimento;
- ``module``: lado de la baldosa, para estimar el número de plots.

El pavimento ocupa la cubierta por dentro del peto, si lo hay. Su cara superior es
horizontal, a ``gap + thickness`` sobre lo más alto de la cubierta que cubre; los plots
crecen hacia las cazoletas."""
import math

from .geom import dominio_cubierta as D
from .geom.soldadura import TOLERANCIA

ACABADO = {"thickness": 0.03, "gap": 0.03, "module": 0.60, "material": "Baldosa sobre plots"}
#: DB SUA 1, apartado 3.2.1: altura de la protección, 0,90 m; 1,10 m si el desnivel pasa de 6 m.
PROTECCION = 0.90
PROTECCION_ALTA = 1.10
DESNIVEL_ALTO = 6.0


def tiene(modelo):
    return bool(modelo.get("raised_finish"))


def validar(modelo):
    acabado = modelo["raised_finish"]
    if modelo["mode"] != "flat":
        raise ValueError("El pavimento sobre plots es propio de la cubierta plana")
    for clave, minimo, maximo, texto in (("thickness", 1e-3, 0.2, "espesor de la baldosa"),
                                         ("gap", 0.0, 1.0, "altura mínima del plot"),
                                         ("module", 0.2, 1.5, "módulo de la baldosa")):
        valor = acabado[clave]
        if type(valor) not in (int, float) or not math.isfinite(valor) or not minimo <= valor <= maximo:
            raise ValueError(f"El {texto} debe estar entre {minimo:g} y {maximo:g} m".replace(".", ","))
    if not isinstance(acabado["material"], str) or not acabado["material"].strip():
        raise ValueError("El pavimento sobre plots necesita material")


def huella(modelo):
    """Trozos convexos (locales) que ocupa el pavimento: la cubierta, menos el peto."""
    from . import cubiertas as C

    exterior, patios = C.dominio_resuelto(modelo)
    piezas = D.celdas(exterior, patios)
    if modelo.get("parapet"):
        for trozo in C.franja_peto(modelo)[0]:
            piezas = [p for p in map(D.limpiar, D.restar(piezas, trozo))
                      if len(p) >= 3 and D.area(p) > TOLERANCIA ** 2]
    return piezas


def _alturas(modelo, piezas):
    """Cotas locales de la cara superior de la cubierta en los puntos que deciden su
    máximo y su mínimo bajo el pavimento: los vértices de los trozos y de los paños
    que caen dentro. Siendo la cubierta plana por trozos, el extremo está en uno de ellos."""
    from . import cubiertas as C

    facetas = modelo["solution"]["facets"]
    puntos = [p for pieza in piezas for p in pieza]
    puntos += [p for f in facetas for p in f["outer"] if any(D.contiene(p, pieza) for pieza in piezas)]
    alturas = []
    for p in puntos:
        valores = [C.cota(f["plane"], p) for f in facetas if D.contiene(p, f["outer"])]
        if valores:
            alturas.append(max(valores))
    return alturas


def medidas(modelo):
    """Cotas locales y cantidades del pavimento elevado."""
    acabado = modelo["raised_finish"]
    piezas = huella(modelo)
    if not piezas:
        raise ValueError("No queda superficie para el pavimento dentro del peto")
    alturas = _alturas(modelo, piezas)
    alto, bajo = max(alturas), min(alturas)
    superior = alto + acabado["gap"] + acabado["thickness"]
    area = math.fsum(D.area(p) for p in piezas)
    return {
        "piezas": piezas,
        "cota_superior": superior,
        "cota_inferior": superior - acabado["thickness"],
        "plot_minimo": acabado["gap"],
        "plot_maximo": superior - acabado["thickness"] - bajo,
        "area": area,
        # Estimación: uno por baldosa, más los de la última fila y columna.
        "plots": math.ceil(area / acabado["module"] ** 2 + 2 * math.sqrt(area) / acabado["module"] + 1),
    }


def avisos(modelo, elevacion=0.0):
    """La altura del peto sobre el pavimento, frente al DB SUA 1 (3.2.1)."""
    if not tiene(modelo) or not modelo.get("parapet"):
        return []
    from . import cubiertas as C

    medida = medidas(modelo)
    _c, _e, _i, coronacion, _f = C.celdas_peto(modelo)
    libre = coronacion - medida["cota_superior"]
    desnivel = elevacion + modelo["base_offset"] + medida["cota_superior"]
    exigida = PROTECCION_ALTA if desnivel > DESNIVEL_ALTO else PROTECCION
    resultado = []
    if "edges" in modelo["parapet"]:
        resultado.append("el pavimento elevado llega a lados sin peto: necesitan otra protección (DEFENSA)")
    if libre >= exigida - 1e-9:
        return resultado
    return resultado + [f"el peto queda a {libre:.2f} m sobre el pavimento elevado; con {desnivel:.2f} m de desnivel, "
            f"el DB SUA 1 pide {exigida:.2f} m de protección".replace(".", ",")]
