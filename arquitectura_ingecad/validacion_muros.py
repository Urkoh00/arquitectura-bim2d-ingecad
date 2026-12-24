# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: validacion muros; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

import math


MAX_PARALELOS = 50


def validar_muros_paralelos(valores):
    """Valores de la ficha de muros paralelos comprobados (sin Qt: también -ORDEN).

    ``distancia`` ≥ 0 m entre la línea base y el primer muro (y entre muros
    consecutivos, de cara a cara); ``numero`` de muros (1 a MAX_PARALELOS);
    ``thickness``, ``height`` positivos y ``base`` finita, en metros."""
    import math

    out = dict(valores)
    for clave in ("distancia", "thickness", "height", "base"):
        out[clave] = float(out[clave])
        if not math.isfinite(out[clave]):
            raise ValueError("Valor no finito: " + clave)
    if out["distancia"] < 0:
        raise ValueError("La distancia no puede ser negativa")
    if out["thickness"] <= 0 or out["height"] <= 0:
        raise ValueError("Espesor y altura deben ser positivos")
    out["numero"] = int(out.get("numero", 1))
    if not 1 <= out["numero"] <= MAX_PARALELOS:
        raise ValueError(f"Número de muros entre 1 y {MAX_PARALELOS}")
    return out


MAX_THICKNESS = 1.5
MIN_THICKNESS = 0.02


def read_thickness(text):
    """A typed wall thickness in metres, with how it was read.

    IngeCAD reads «x,y» as a point and takes decimals with a dot; Spanish
    users write «0,25» for a quarter of a metre. So a comma is a decimal
    comma only when the result is a plausible thickness, and a point
    otherwise («3,4» goes to IngeCAD as the point 3,4). A bare number
    above 1,5 is read in cm up to 100 and in mm up to 1500, and the
    reading is reported: «25» was a 25 m wall before v1.28.

    Returns (value, note), or None when the text is not a thickness and
    should be left to IngeCAD (a point). ValueError: a number out of range."""
    t = str(text).strip()
    import re
    if re.fullmatch(r"\d+,\d+", t):
        v = float(t.replace(",", "."))
        if MIN_THICKNESS <= v <= MAX_THICKNESS:
            return v, ""
        return None                      # «3,4»: a point
    if not re.fullmatch(r"\d+(\.\d*)?|\.\d+", t):
        return None
    v = float(t)
    if MIN_THICKNESS <= v <= MAX_THICKNESS:
        return v, ""
    if MAX_THICKNESS < v <= 100:
        cm = v / 100.0
        if cm >= MIN_THICKNESS:
            return cm, f"{_fmt_num(v)} se toma en centímetros: {_fmt_num(cm)} m"
    if 100 < v <= 1500:
        return v / 1000.0, f"{_fmt_num(v)} se toma en milímetros: {_fmt_num(v / 1000.0)} m"
    raise ValueError(f"espesor fuera de rango ({_fmt_num(v)}): escriba metros (0,25), "
                     f"centímetros (25) o milímetros (250); máximo {_fmt_num(MAX_THICKNESS)} m")


def texto_numero(v):
    """Texto numero; comparte la implementación usada por las órdenes."""
    return f"{float(v):g}".replace(".", ",")

# Alias interno conservado para los módulos que aún usan este nombre.
_fmt_num = texto_numero


def es_valor_de_cota(txt):
    """Es valor de cota; comparte la implementación usada por las órdenes."""
    t = str(txt).strip().lower().lstrip("<").rstrip("°º").replace(" ", "")
    for unit in ("cm", "m"):
        if t.endswith(unit):
            t = t[:-len(unit)]
            break
    try:
        return math.isfinite(float(t.replace(",", ".")))
    except ValueError:
        return False

# Alias interno conservado para los módulos que aún usan este nombre.
_is_tab_value = es_valor_de_cota


def es_texto_espesor(txt):
    """Es texto espesor; comparte la implementación usada por las órdenes."""
    t = str(txt).strip().replace(",", ".")
    if not t or ("." not in t and not t.startswith("0")):
        return False          # «2» is a list number, «0,24» / «0.24» a thickness
    try:
        v = float(t)
        return math.isfinite(v) and 0 < v < 3
    except ValueError:
        return False

# Alias interno conservado para los módulos que aún usan este nombre.
_is_thickness = es_texto_espesor


def es_numero_positivo(txt):
    """Es numero positivo; comparte la implementación usada por las órdenes."""
    try:
        v = float(str(txt).replace(",", "."))
        return math.isfinite(v) and v > 0
    except ValueError:
        return False

# Alias interno conservado para los módulos que aún usan este nombre.
_is_number_text = es_numero_positivo
