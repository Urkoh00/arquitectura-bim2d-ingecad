# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: datos de iluminación de un recinto: lectura, validación y opciones. También los usa la extensión.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Campo ``iluminacion`` del recinto, sin dependencias: la extensión de IngeTrazo lo lee al rehacer un recinto."""
from __future__ import annotations

import math
import re

CAMPO = "iluminacion"
#: 3.3: sistemas de control y regulación
CONTROL = (("Sin declarar", ""), ("Manual y horario centralizado", "horario"), ("Manual y detección de presencia", "presencia"),
           ("Manual y pulsador temporizado", "pulsador"), ("Solo manual", "manual"))
NATURAL = (("Sin declarar", ""), ("Con regulación automática", "si"), ("Comprobado: no se exige", "exento"))
_POTENCIA = re.compile(r"(\d+(?:[.,]\d+)?)\s*(w)?\s*(/\s*m(?:2|²))?", re.I)


def leer_potencia(texto):
    """{"potencia": W} o, con «/m2», {"densidad": W/m²}; {} si está vacío."""
    limpio = str(texto or "").strip()
    if not limpio:
        return {}
    caso = _POTENCIA.fullmatch(limpio)
    if not caso:
        raise ValueError(f"Potencia «{limpio}» no válida: escriba 300, en vatios, o 6/m2")
    return {"densidad" if caso[3] else "potencia": float(caso[1].replace(",", "."))}


def mostrar_potencia(datos):
    if datos.get("potencia") is not None:
        return _corto(datos["potencia"])
    return _corto(datos["densidad"]) + "/m2" if datos.get("densidad") is not None else ""


def _corto(valor):
    return f"{valor:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def validar(datos):
    """Los datos sin lo que está vacío; ValueError si alguno no vale."""
    if not isinstance(datos, dict) or set(datos) - {"potencia", "densidad", "lux", "control", "natural"}:
        raise ValueError("Iluminación: datos no reconocidos")
    salida = {k: v for k, v in datos.items() if v not in (None, "")}
    for clave in ("potencia", "densidad", "lux"):
        v = salida.get(clave, 1.0)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 or (clave == "lux" and not v):
            raise ValueError(f"Iluminación: {clave} no válida")
    if "potencia" in salida and "densidad" in salida:
        raise ValueError("Iluminación: potencia total o por m², no las dos")
    for clave, lista in (("control", CONTROL), ("natural", NATURAL)):
        if clave in salida and salida[clave] not in [v for _t, v in lista]:
            raise ValueError(f"Iluminación: {clave} no válido")
    return salida


def problemas(registro):
    """Para la validación de fuentes."""
    try:
        validar(registro.get(CAMPO) or {})
    except ValueError as error:
        return [str(error)]
    return []


def datos_de(registro):
    try:
        return validar(registro.get(CAMPO) or {})
    except ValueError:
        return {}


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
mostrar_numero = _corto
