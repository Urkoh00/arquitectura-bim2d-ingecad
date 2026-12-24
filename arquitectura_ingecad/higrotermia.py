# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprobación higrotérmica CTE DB-HE 1 — U frente a U_lim por zona
# climática de invierno y condensaciones por el método de Glaser (EN ISO 13788) —
# sobre la biblioteca térmica (λ y μ por material). Transversal a muros y
# cubiertas. El clima exterior y el factor de temperatura superficial son los del
# DA DB-HE/2; el perfil de temperaturas y presiones conserva el umbral de +0,5 Pa.
# Si algún mes condensa dentro del cerramiento, decide el balance anual mes a mes:
# el agua de un año tiene que poder evaporarse en ese mismo año (DB-HE 1, 3.3).
from __future__ import annotations

import math

from . import biblioteca_termica as _bt

#: Zonas climáticas de invierno del CTE DB-HE 1.
ZONAS = ("alfa", "A", "B", "C", "D", "E")

#: Transmitancia térmica límite U_lim (W/m²K), CTE DB-HE 1, Tabla 3.1.1.a, por
#: zona (α, A, B, C, D, E). «fachada» y «suelo» comparten fila en la tabla.
U_LIM = {
    "hueco": (3.20, 2.70, 2.30, 2.10, 1.80, 1.80),
    "puerta_opaca": (5.70,) * 6,
    "fachada": (0.80, 0.70, 0.56, 0.49, 0.41, 0.37),
    "suelo": (0.80, 0.70, 0.56, 0.49, 0.41, 0.37),
    "cubierta": (0.55, 0.50, 0.44, 0.40, 0.35, 0.33),
    "terreno": (0.90, 0.80, 0.75, 0.70, 0.65, 0.59),
    # medianerías y particiones interiores de la envolvente térmica (UMD)
    "medianera": (0.90, 0.80, 0.75, 0.70, 0.65, 0.59),
}

#: Posición de flujo para las resistencias superficiales de la biblioteca.
POSICION = {
    "fachada": "vertical",
    "suelo": "descendente",
    "cubierta": "ascendente",
    "terreno": "vertical",
    "medianera": "vertical",
}

#: Factor de temperatura superficial interior mínimo (DA DB-HE/2, tabla 1) con
#: clase de higrometría 3 o inferior: viviendas, oficinas y locales sin gran
#: producción de humedad.
FRSI_MIN = {"alfa": 0.42, "A": 0.50, "B": 0.52, "C": 0.56, "D": 0.61, "E": 0.64}
#: λ (W/mK) por debajo de la cual una capa se trata como aislante térmico.
LAMBDA_AISLANTE = 0.06
#: Condiciones interiores de cálculo con esa clase de higrometría.
TI_DEF, HRI_DEF = 20.0, 55.0


def p_sat(t: float) -> float:
    """Presión de saturación del vapor de agua (Pa) por Magnus-Tetens."""
    t = float(t)
    if t >= 0.0:
        return 610.5 * math.exp(17.269 * t / (237.3 + t))
    return 610.5 * math.exp(21.875 * t / (265.5 + t))


def u_lim(elemento: str, zona: str) -> float:
    """Transmitancia límite para un tipo de elemento y una zona climática."""
    if elemento not in U_LIM:
        raise ValueError("Elemento sin fila en la tabla de transmitancias")
    if zona not in ZONAS:
        raise ValueError("Zona de invierno no válida: alfa, A, B, C, D o E")
    return U_LIM[elemento][ZONAS.index(zona)]


def _mu(bib: dict, material: str) -> float:
    """Factor de resistencia a la difusión del vapor μ del material (1 si no consta)."""
    m = bib["materiales"].get(material, {})
    valor = m.get("difusion_vapor")
    return float(valor) if valor else 1.0


#: Permeabilidad al vapor del aire, kg/(m·s·Pa) (EN ISO 13788).
DELTA_AIRE = 2.0e-10
#: Agua (kg/m²) por debajo de la cual una intercara se considera seca.
AGUA_MINIMA = 1e-7
#: Espesor de aire equivalente mínimo entre dos intercaras (m); evita dividir por cero.
SD_MINIMO = 1e-4


def _presiones(sd, psat, p_i, p_e, mojadas):
    """Intercaras en las que la presión de vapor es la de saturación.

    ``sd`` y ``psat`` van de la superficie interior a la exterior, con las dos
    superficies en los extremos. Las ``mojadas`` (con agua acumulada) lo están
    siempre. Entre ellas, la presión real es la cuerda tensa que va de un punto
    al siguiente sin superar la saturación: la envolvente convexa inferior.
    Devuelve {índice: presión} de los puntos fijos, extremos incluidos."""
    ultimo = len(sd) - 1
    valor = {0: p_i, ultimo: p_e, **{k: psat[k] for k in range(1, ultimo)}}
    cadena = [0]

    def sobra(a, k, b):
        """El punto ``k`` no baja (0,5 Pa) de la recta entre ``a`` y ``b``."""
        recta = valor[a] + (valor[b] - valor[a]) * (sd[k] - sd[a]) / (sd[b] - sd[a])
        return recta <= valor[k] + 0.5

    for b in range(1, ultimo + 1):
        while len(cadena) > 1 and cadena[-1] not in mojadas and sobra(cadena[-2], cadena[-1], b):
            cadena.pop()
        cadena.append(b)
    return {k: valor[k] for k in cadena}


def balance_anual(bib, capas, elemento, clima, t_i=TI_DEF, hr_i=HRI_DEF) -> dict:
    """Agua condensada y evaporada mes a mes en las intercaras (EN ISO 13788).

    ``capas`` de exterior a interior, como ``comprobar``; ``clima``: los doce
    meses de ``clima_mensual``. Parte del primer mes que condensa después de
    uno seco y recorre doce. Devuelve ``condensa`` (algún mes), ``evapora``
    (todo el agua se va dentro del año), ``maximo`` (kg/m²), ``resto`` (kg/m²
    que quedan) y ``meses``: [{mes, acumulada, intercaras}]."""
    from .clima_mensual import DIAS, MESES

    rsi, rse = _bt.RESISTENCIAS_SUPERFICIALES[POSICION.get(elemento, "vertical")]
    dentro = [(m, float(e)) for m, e in capas][::-1]
    resistencias = [_bt.resistencia_capa(bib, m, e) for m, e in dentro]
    total = rsi + rse + math.fsum(resistencias)
    sd, r = [0.0], [rsi]
    for (material, espesor), resistencia in zip(dentro, resistencias):
        sd.append(sd[-1] + max(SD_MINIMO, _mu(bib, material) * espesor))
        r.append(r[-1] + resistencia)
    p_i = hr_i / 100.0 * p_sat(t_i)
    interiores = range(1, len(sd) - 1)

    def mes(indice, agua):
        """Agua al acabar el mes; el tramo se parte cuando una intercara se seca."""
        t_e, hr_e = clima[indice]
        psat = [p_sat(t_i - (x / total) * (t_i - t_e)) for x in r]
        p_e = hr_e / 100.0 * p_sat(t_e)
        quedan = DIAS[indice] * 86400.0
        agua = dict(agua)
        while quedan > 1.0:
            fijos = _presiones(sd, psat, p_i, p_e, agua)
            orden = sorted(fijos)
            ritmo = {}
            for a, k, b in zip(orden, orden[1:], orden[2:]):
                entra = (fijos[a] - fijos[k]) / (sd[k] - sd[a])
                sale = (fijos[k] - fijos[b]) / (sd[b] - sd[k])
                ritmo[k] = DELTA_AIRE * (entra - sale)
            tramo = min([quedan] + [agua.get(k, 0.0) / -g for k, g in ritmo.items()
                                    if g < 0 and agua.get(k, 0.0) > AGUA_MINIMA])
            agua = {k: agua.get(k, 0.0) + ritmo[k] * tramo for k in ritmo}
            agua = {k: v for k, v in agua.items() if v > AGUA_MINIMA}
            quedan -= tramo
        return agua

    secos = [not mes(i, {}) for i in range(12)]
    nombres = {k: f"Tras {dentro[k - 1][0]}" for k in interiores}
    if all(secos):
        return {"condensa": False, "evapora": True, "maximo": 0.0, "resto": 0.0, "meses": [],
                "donde": [], "materiales": set()}
    inicio = next((i for i in range(12) if not secos[i] and secos[i - 1]), 0)
    agua, recorrido, usadas = {}, [], set()
    for paso in range(12):
        indice = (inicio + paso) % 12
        agua = mes(indice, agua)
        usadas |= set(agua)
        recorrido.append({"mes": MESES[indice], "acumulada": math.fsum(agua.values()),
                          "intercaras": {nombres[k]: v for k, v in sorted(agua.items())}})
    return {"condensa": True, "evapora": any(f["acumulada"] <= AGUA_MINIMA for f in recorrido),
            "maximo": max(f["acumulada"] for f in recorrido), "resto": recorrido[-1]["acumulada"],
            "meses": recorrido, "donde": [nombres[k] for k in sorted(usadas)],
            "materiales": {dentro[j][0] for k in usadas for j in (k - 1, k)}}


def comprobar(bib, capas, elemento="fachada", zona="C",
              t_i=None, hr_i=None, t_e=None, hr_e=None, clima=None) -> dict:
    """Comprueba U frente a U_lim y las condensaciones de una composición.

    ``capas`` es ``[(material, espesor_m), …]`` de **exterior a interior**, como
    en la biblioteca térmica. Devuelve U, U_lim y, por intercara (de interior a
    exterior), la temperatura, la presión de vapor y la de saturación, marcando
    la condensación intersticial con el criterio +0,5 Pa.

    ``clima``: el de ``clima_mensual.anual``; con sus doce meses se añade el
    ``balance`` anual. Sin él (ni ``t_e`` y ``hr_e``) se
    calcula la U, pero no las condensaciones: ``condensacion`` queda en ``None``.
    """
    posicion = POSICION.get(elemento, "vertical")
    rsi, rse = _bt.RESISTENCIAS_SUPERFICIALES[posicion]
    if elemento == "medianera":
        rse = rsi                             # aire interior a los dos lados
    if zona not in ZONAS:
        raise ValueError("Zona de invierno no válida: alfa, A, B, C, D o E")
    t_i = TI_DEF if t_i is None else float(t_i)
    hr_i = HRI_DEF if hr_i is None else float(hr_i)
    if clima is not None:
        t_e = clima["t"] if t_e is None else t_e
        hr_e = clima["hr"] if hr_e is None else hr_e

    capas = [(m, float(e)) for m, e in capas]
    r_capas = [_bt.resistencia_capa(bib, m, e) for m, e in capas]
    sd_capas = [_mu(bib, m) * e for m, e in capas]
    r_tot = rsi + rse + math.fsum(r_capas)
    sd_tot = max(1e-6, math.fsum(sd_capas))
    u = 1.0 / r_tot
    ulim = u_lim(elemento, zona)
    frsi = 1.0 - 0.25 * u
    comun = {
        "elemento": elemento, "zona": zona, "U": u, "U_lim": ulim, "cumple_U": u <= ulim,
        "fRsi": frsi, "fRsi_min": FRSI_MIN[zona], "cumple_fRsi": frsi >= FRSI_MIN[zona],
        "t_i": t_i, "hr_i": hr_i, "sd_total": sd_tot,
        "clima": clima["texto"] if clima is not None else "",
    }
    if t_e is None or hr_e is None:
        return {**comun, "t_e": None, "hr_e": None, "p_i": None, "p_e": None,
                "condensacion": None, "en_aislante": False, "donde": [], "intercaras": [], "balance": None}
    t_e, hr_e = float(t_e), float(hr_e)

    p_i = (max(1.0, min(100.0, hr_i)) / 100.0) * p_sat(t_i)
    p_e = (max(1.0, min(100.0, hr_e)) / 100.0) * p_sat(t_e)

    # La superficie interior se juzga con fRsi, que equivale a un 80 % de humedad en ella.
    t_si = t_i - (rsi / r_tot) * (t_i - t_e)
    intercaras = [("Sup. interior", t_si, p_sat(t_si), p_i, p_i > p_sat(t_si) + 0.5)]
    donde = []
    caras_con_agua = []

    # Recorrido de interior a exterior: la biblioteca guarda de exterior a
    # interior, así que se invierte.
    r_cum, sd_cum = rsi, 0.0
    ultima = len(capas) - 1
    for indice, ((mat, _e), r_k, sd_k) in enumerate(zip(capas[::-1], r_capas[::-1], sd_capas[::-1])):
        r_cum += r_k
        sd_cum += sd_k
        t_k = t_i - (r_cum / r_tot) * (t_i - t_e)
        p_k = p_i - (sd_cum / sd_tot) * (p_i - p_e)
        psat_k = p_sat(t_k)
        cond = p_k > psat_k + 0.5
        if cond and indice < ultima:          # la última es la superficie exterior
            donde.append(f"Tras {mat}")
            caras_con_agua.append(indice)
        intercaras.append((f"Tras {mat}", t_k, psat_k, p_k, cond))

    orden = capas[::-1]
    mojadas = {orden[j][0] for i in caras_con_agua for j in (i, i + 1)}
    balance = None
    if clima is not None and clima.get("meses"):
        balance = balance_anual(bib, capas, elemento, clima["meses"], t_i, hr_i)
        mojadas |= balance["materiales"]
    return {
        **comun,
        "t_e": t_e,
        "hr_e": hr_e,
        "p_i": p_i,
        "p_e": p_e,
        "condensacion": bool(donde),
        "en_aislante": any(0 < (bib["materiales"][m].get("conductividad") or 1.0) <= LAMBDA_AISLANTE
                           for m in mojadas),
        "donde": donde,
        "intercaras": intercaras,
        "balance": balance,
    }


def estado_condensaciones(res: dict) -> tuple:
    """(estado, motivo) de un resultado de ``comprobar``, con los estados del panel."""
    if res["elemento"] == "terreno":
        return "NO APLICA", "en contacto con el terreno: exento de esta comprobación"
    if res["condensacion"] is None:
        return "PENDIENTE", "indique la provincia del proyecto (PROYECTOARQ) para conocer su clima"
    motivos, estado = [], "CUMPLE"
    if not res["cumple_fRsi"]:
        estado = "REVISAR"
        motivos.append(f"riesgo de mohos en la superficie interior: fRsi {res['fRsi']:.2f}, "
                       f"mínimo {res['fRsi_min']:.2f}".replace(".", ","))
    balance = res["balance"]
    if balance is None:
        if res["condensacion"]:
            estado = "REVISAR"
            motivos.append("condensa con ese clima (" + ", ".join(res["donde"]) + "): falta el balance anual")
    elif balance["condensa"]:
        gramos = f"{1000.0 * balance['maximo']:.0f} g/m²"
        donde = ", ".join(balance["donde"])
        if not balance["evapora"]:
            estado = "INCUMPLE"
            motivos.append(f"el agua condensada no se evapora en un año ({donde}): quedan "
                           f"{1000.0 * balance['resto']:.0f} g/m²")
        elif res["en_aislante"]:
            estado = "REVISAR"
            motivos.append(f"el agua alcanza el aislante ({donde}; máximo {gramos}): se evapora en el año, "
                           "pero hay que justificarlo")
        else:
            motivos.append(f"condensa en invierno ({donde}; máximo {gramos}) y se evapora en el año")
    return estado, "; ".join(motivos)


#: Zona climática de invierno del proyecto (por sesión; se fija con BIBLIOTECAHE zona).
_ZONA_PROYECTO = "C"

#: Categoría de muro → tipo de elemento de envolvente para el U_lim. Las que no
#: aparecen (partición, medianera, defensa) no son envolvente térmica.
ELEMENTO_POR_CATEGORIA = {"fachada": "fachada", "sotano": "terreno"}


def zona_proyecto() -> str:
    return _ZONA_PROYECTO


def set_zona_proyecto(zona) -> str:
    global _ZONA_PROYECTO
    z = str(zona).strip()
    z = "alfa" if z.casefold() == "alfa" else z.upper()
    if z not in ZONAS:
        raise ValueError("zona no válida; use alfa, A, B, C, D o E")
    _ZONA_PROYECTO = z
    return _ZONA_PROYECTO


def comprobar_tipo(tipo: dict, bib: dict, zona=None, clima=None) -> dict:
    """Comprobación DB-HE 1 de un tipo de muro ``{wall_category, layers:[[esp,mat]], …}``.

    Resuelve λ y μ de los materiales en la biblioteca térmica. La U se calcula
    siempre (no depende del orden); las condensaciones solo se dan por fiables si
    el tipo declara sus capas de exterior a interior. Devuelve ``ok=False`` con un
    motivo cuando no es envolvente, no tiene capas o falta algún material.
    """
    categoria = tipo.get("wall_category", "fachada")
    elemento = ELEMENTO_POR_CATEGORIA.get(categoria)
    if elemento is None:
        return {"ok": False, "motivo": "no es elemento de envolvente térmica (sin U_lim)"}
    capas_raw = tipo.get("layers") or []
    if not capas_raw:
        return {"ok": False, "motivo": "el tipo no tiene capas definidas"}
    resueltas, motivo = _bt.resolver_capas(bib, capas_raw)
    if motivo:
        return {"ok": False, "motivo": motivo}
    capas = [(m, float(e)) for e, m in resueltas]
    # zona is None -> compatibilidad: variable de proceso. zona '' -> no fijada
    # en el dibujo: NO se inventa C, se avisa (la zona debe viajar con el DXF).
    z = zona_proyecto() if zona is None else zona
    if not z:
        return {"ok": False, "motivo": "zona climática no fijada en el dibujo; "
                "fíjela con PARAMETROSARQ o «BIBLIOTECAHE zona»"}
    res = comprobar(bib, capas, elemento=elemento, zona=z, clima=clima)
    res["ok"] = True
    res["orden_fiable"] = tipo.get("orden_capas") == "exterior-interior"
    return res


def resumen(res: dict) -> str:
    """Una línea legible para la ficha/echo: U, U_lim, cumplimiento y condensación."""
    estado = "CUMPLE" if res["cumple_U"] else "NO CUMPLE"
    txt = (f"Zona {res['zona']}: U = {res['U']:.3f} W/m²K "
           f"(límite {res['U_lim']:.2f}, {estado})")
    return txt + "; " + _texto_condensaciones(res)


def _texto_condensaciones(res: dict) -> str:
    estado, motivo = estado_condensaciones(res)
    return {"CUMPLE": motivo or "sin condensaciones en todo el año", "NO APLICA": "condensaciones: no aplica",
            "PENDIENTE": "condensaciones sin evaluar, " + motivo}.get(estado, estado.lower() + ": " + motivo)


def resumen_tipo(res: dict) -> str:
    """Línea breve para la ficha de un tipo de muro (resultado de comprobar_tipo)."""
    if not res.get("ok"):
        return "DB-HE 1: " + res.get("motivo", "no comprobable")
    estado = "CUMPLE" if res["cumple_U"] else "NO CUMPLE"
    txt = (f"DB-HE 1 (zona {res['zona']}): U = {res['U']:.3f} W/m²K "
           f"(límite {res['U_lim']:.2f}) → {estado}")
    if res.get("orden_fiable"):
        txt += "; " + _texto_condensaciones(res)
    else:
        txt += "; condensaciones no evaluadas (orden de capas sin confirmar)"
    return txt

biblioteca_termica = _bt
