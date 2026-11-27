# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprobación higrotérmica CTE DB-HE 1 — U frente a U_lim por zona
# climática de invierno y condensaciones por el método de Glaser (EN ISO 13788) —
# sobre la biblioteca térmica (λ y μ por material). Transversal a muros y
# cubiertas. Porta el criterio ya auditado del programa de cubiertas del
# propietario (p_sat Magnus-Tetens, perfiles T/p, umbral +0,5 Pa). Sin round()
# para identificar nada; comparaciones numéricas directas.
from __future__ import annotations

import math

from . import biblioteca_termica as _bt

#: Zonas climáticas de invierno del CTE DB-HE 1.
ZONAS = ("alfa", "A", "B", "C", "D", "E")

#: Transmitancia térmica límite U_lim (W/m²K), CTE DB-HE 1, Tabla 3.1.1.a, por
#: zona (α, A, B, C, D, E). «fachada» y «suelo» comparten fila en la tabla.
U_LIM = {
    "fachada": (0.80, 0.70, 0.56, 0.49, 0.41, 0.37),
    "suelo": (0.80, 0.70, 0.56, 0.49, 0.41, 0.37),
    "cubierta": (0.55, 0.50, 0.44, 0.40, 0.35, 0.33),
    "terreno": (0.90, 0.80, 0.75, 0.70, 0.65, 0.59),
}

#: Posición de flujo para las resistencias superficiales de la biblioteca.
POSICION = {
    "fachada": "vertical",
    "suelo": "descendente",
    "cubierta": "ascendente",
    "terreno": "vertical",
}

#: Condiciones exteriores de invierno de referencia (Te °C, HRe %) por zona.
CLIMA_EXT = {
    "alfa": (11.0, 75.0),
    "A": (7.5, 80.0),
    "B": (5.5, 80.0),
    "C": (3.0, 85.0),
    "D": (0.5, 85.0),
    "E": (-2.0, 85.0),
}
#: Condiciones interiores por defecto.
TI_DEF, HRI_DEF = 20.0, 55.0


def p_sat(t: float) -> float:
    """Presión de saturación del vapor de agua (Pa) por Magnus-Tetens."""
    t = float(t)
    if t >= 0.0:
        return 610.5 * math.exp(17.269 * t / (237.3 + t))
    return 610.5 * math.exp(21.875 * t / (265.5 + t))


def u_lim(elemento: str, zona: str) -> float:
    """Transmitancia límite para un tipo de elemento y una zona climática."""
    fila = U_LIM.get(elemento, U_LIM["fachada"])
    try:
        return fila[ZONAS.index(zona)]
    except ValueError:
        return fila[ZONAS.index("C")]


def _mu(bib: dict, material: str) -> float:
    """Factor de resistencia a la difusión del vapor μ del material (1 si no consta)."""
    m = bib["materiales"].get(material, {})
    valor = m.get("difusion_vapor")
    return float(valor) if valor else 1.0


def comprobar(bib, capas, elemento="fachada", zona="C",
              t_i=None, hr_i=None, t_e=None, hr_e=None) -> dict:
    """Comprueba U frente a U_lim y las condensaciones de una composición.

    ``capas`` es ``[(material, espesor_m), …]`` de **exterior a interior**, como
    en la biblioteca térmica. Devuelve U, U_lim y, por intercara (de interior a
    exterior), la temperatura, la presión de vapor y la de saturación, marcando
    la condensación (superficial o intersticial) con el criterio +0,5 Pa.
    """
    posicion = POSICION.get(elemento, "vertical")
    rsi, rse = _bt.RESISTENCIAS_SUPERFICIALES[posicion]
    if zona not in ZONAS:
        zona = "C"
    clima = CLIMA_EXT[zona]
    t_i = TI_DEF if t_i is None else float(t_i)
    hr_i = HRI_DEF if hr_i is None else float(hr_i)
    t_e = clima[0] if t_e is None else float(t_e)
    hr_e = clima[1] if hr_e is None else float(hr_e)

    capas = [(m, float(e)) for m, e in capas]
    r_capas = [_bt.resistencia_capa(bib, m, e) for m, e in capas]
    sd_capas = [_mu(bib, m) * e for m, e in capas]
    r_tot = rsi + rse + math.fsum(r_capas)
    sd_tot = max(1e-6, math.fsum(sd_capas))
    u = 1.0 / r_tot
    ulim = u_lim(elemento, zona)

    p_i = (max(1.0, min(100.0, hr_i)) / 100.0) * p_sat(t_i)
    p_e = (max(1.0, min(100.0, hr_e)) / 100.0) * p_sat(t_e)

    # Temperatura superficial interior y condensación superficial.
    t_si = t_i - (rsi / r_tot) * (t_i - t_e)
    cond_sup = p_i > p_sat(t_si) + 0.5
    intercaras = [("Sup. interior", t_si, p_sat(t_si), p_i, cond_sup)]
    hay_cond = cond_sup
    donde = ["Superficie interior"] if cond_sup else []

    # Recorrido de interior a exterior: la biblioteca guarda de exterior a
    # interior, así que se invierte.
    r_cum, sd_cum = rsi, 0.0
    for (mat, _e), r_k, sd_k in zip(capas[::-1], r_capas[::-1], sd_capas[::-1]):
        r_cum += r_k
        sd_cum += sd_k
        t_k = t_i - (r_cum / r_tot) * (t_i - t_e)
        p_k = p_i - (sd_cum / sd_tot) * (p_i - p_e)
        psat_k = p_sat(t_k)
        cond = p_k > psat_k + 0.5
        if cond:
            hay_cond = True
            donde.append(f"Tras {mat}")
        intercaras.append((f"Tras {mat}", t_k, psat_k, p_k, cond))

    return {
        "elemento": elemento,
        "zona": zona,
        "U": u,
        "U_lim": ulim,
        "cumple_U": u <= ulim,
        "t_i": t_i,
        "hr_i": hr_i,
        "t_e": t_e,
        "hr_e": hr_e,
        "sd_total": sd_tot,
        "p_i": p_i,
        "p_e": p_e,
        "condensacion": hay_cond,
        "donde": donde,
        "intercaras": intercaras,
    }


def resumen(res: dict) -> str:
    """Una línea legible para la ficha/echo: U, U_lim, cumplimiento y condensación."""
    estado = "CUMPLE" if res["cumple_U"] else "NO CUMPLE"
    txt = (f"Zona {res['zona']}: U = {res['U']:.3f} W/m²K "
           f"(límite {res['U_lim']:.2f}, {estado})")
    if res["condensacion"]:
        txt += "; condensación en " + ", ".join(res["donde"])
    else:
        txt += "; sin condensaciones"
    return txt
