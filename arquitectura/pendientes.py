# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: entrada inequívoca de pendientes y presentación con unidad explícita.
import math
import re

_PATRON = re.compile(
    r"([+]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d+)?)\s*(%|°|m/m)?"
)


def leer(texto):
    """Devuelve m/m. Un texto sin sufijo siempre significa porcentaje."""
    coincidencia = _PATRON.fullmatch(str(texto).strip())
    if coincidencia is None:
        raise ValueError("Pendiente: use 32%, 18° o 0,32 m/m; sin sufijo se interpreta %")
    valor = float(coincidencia[1].replace(",", "."))
    if not math.isfinite(valor):
        raise ValueError("La pendiente debe ser finita")
    unidad = coincidencia[2] or "%"
    if unidad == "°":
        if valor >= 90:
            raise ValueError("El ángulo de cubierta debe ser inferior a 90°")
        return math.tan(math.radians(valor))
    return valor if unidad == "m/m" else valor / 100


def valor_modelo(valor):
    """Los números del modelo ya están en m/m; solo los textos son entrada humana."""
    if isinstance(valor, str):
        return leer(valor)
    if type(valor) not in (int, float) or not math.isfinite(valor) or valor < 0:
        raise ValueError("La pendiente debe ser no negativa y finita")
    return valor


def mostrar(valor, unidad="%"):
    valor = valor_modelo(valor)
    if unidad in ("°", "grados"):
        return f"{math.degrees(math.atan(valor)):.10g}°"
    if unidad == "m/m":
        return f"{valor:.10g} m/m"
    return f"{valor * 100:.10g}%"
