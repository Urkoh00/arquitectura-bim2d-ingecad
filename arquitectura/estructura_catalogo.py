# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: reúne las 29 secciones de R37 y calcula rectángulos con unidades explícitas.
import math

from . import profiles
from .geom.soldadura import TOLERANCIA


# Los valores tabulados proceden del encargo R37 del propietario (27-11-2026).
# Se conservan sus cifras; no se deducen inercias de la caja de un perfil abierto.
_MADERA = (
    ("C24", 60, 120, 72, 3.6, 864, 144),
    ("C24", 80, 140, 112, 5.6, 1829, 261.3),
    ("C24", 80, 160, 128, 6.4, 2731, 341.3),
    ("C24", 80, 180, 144, 7.2, 3888, 432),
    ("C24", 100, 200, 200, 10, 6667, 666.7),
    ("GL24h", 100, 240, 240, 11.5, 11520, 960),
    ("GL24h", 120, 240, 288, 13.8, 13824, 1152),
    ("GL24h", 140, 280, 392, 18.8, 25611, 1829.3),
    ("GL24h", 160, 320, 512, 24.6, 43691, 2730.7),
)
_ACERO = (
    ("IPE", 120, 13.2, 10.4, 318, 53),
    ("IPE", 140, 16.4, 12.9, 541, 77.3),
    ("IPE", 160, 20.1, 15.8, 869, 108.7),
    ("IPE", 180, 23.9, 18.8, 1317, 146.3),
    ("IPE", 200, 28.5, 22.4, 1943, 194.3),
    ("IPE", 220, 33.4, 26.2, 2772, 252),
    ("IPE", 240, 39.1, 30.7, 3892, 324.3),
    ("IPE", 270, 45.9, 36.1, 5790, 428.9),
    ("IPE", 300, 53.8, 42.2, 8356, 557.1),
    ("HEB", 140, 43, 33.7, 1509, 215.6),
    ("HEB", 160, 54.3, 42.6, 2492, 311.5),
    ("HEB", 180, 65.3, 51.2, 3831, 425.7),
    ("HEB", 200, 78.1, 61.3, 5696, 569.6),
    ("UPN", 120, 17, 13.4, 364, 60.7),
    ("UPN", 160, 24, 18.8, 925, 115.6),
    ("UPN", 200, 32.2, 25.3, 1910, 191),
)
_TUBULARES = (
    ("SHS-100x5", "SHS", 0.1, 0.1, 0.005, 18.7, 14.7, 279, 55.8),
    ("SHS-120x5", "SHS", 0.12, 0.12, 0.005, 22.7, 17.8, 496, 82.7),
    ("RHS-150x100x5", "RHS", 0.1, 0.15, 0.005, 23.7, 18.6, 740, 98.7),
    ("RHS-200x100x6", "RHS", 0.1, 0.2, 0.006, 33.9, 26.6, 1780, 178),
)
_MATERIALES = {
    "C24": {"material": "madera", "E": 11000.0, "fd": 14.77},
    "GL24h": {"material": "madera", "E": 11500.0, "fd": 15.36},
    "S275": {"material": "acero", "E": 210000.0, "fd": 261.90},
}


def numero(valor, nombre, minimo=0.0, admitir_minimo=False):
    """Rechaza también booleanos y NaN, que desactivan comparaciones de límites."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(nombre + ": se requiere un número finito")
    if not math.isfinite(valor):
        raise ValueError(nombre + ": se requiere un número finito")
    if valor < minimo or (valor == minimo and not admitir_minimo):
        raise ValueError(nombre + ": valor fuera de límites")
    return float(valor)


def _registro(codigo, clase, forma, ancho, canto, area, peso, inercia, modulo):
    return {
        "code": codigo,
        "clase": clase,
        "forma": forma,
        "b": ancho,
        "h": canto,
        "area": float(area),
        "peso": float(peso),
        "Iy": float(inercia),
        "Wy": float(modulo),
        **_MATERIALES[clase],
    }


def catalogo():
    """Devuelve registros independientes: m, cm², kg/m, cm⁴, cm³ y MPa."""
    resultado = []
    for clase, ancho, canto, area, peso, inercia, modulo in _MADERA:
        codigo = f"{clase} {ancho}x{canto}"
        resultado.append(
            _registro(
                codigo,
                clase,
                "rect",
                ancho / 1000,
                canto / 1000,
                area,
                peso,
                inercia,
                modulo,
            )
        )
    for familia, talla, area, peso, inercia, modulo in _ACERO:
        # R34 ya comparte estas dimensiones con las secciones de pilares.
        # Consultar la tabla evita crear un segundo catálogo dimensional.
        canto, ancho = getattr(profiles, familia)[talla][:2]
        resultado.append(
            _registro(
                f"{familia}-{talla}",
                "S275",
                familia,
                ancho / 1000,
                canto / 1000,
                area,
                peso,
                inercia,
                modulo,
            )
        )
    for codigo, forma, ancho, canto, espesor, area, peso, inercia, modulo in _TUBULARES:
        registro = _registro(
            codigo,
            "S275",
            forma,
            ancho,
            canto,
            area,
            peso,
            inercia,
            modulo,
        )
        registro["espesor"] = espesor
        # Criterio geométrico de R34b: conformado en frío idealizado.
        # Las propiedades resistentes siguen siendo las tabuladas en R37.
        registro["r_ext"] = 2 * espesor
        registro["r_int"] = espesor
        registro["criterio_radios"] = "r_ext=2t; r_int=t"
        resultado.append(registro)
    return resultado


def obtener(codigo):
    for perfil in catalogo():
        if perfil["code"] == codigo:
            return perfil
    raise ValueError("Perfil no incluido en el catálogo: " + str(codigo))


def rectangular(ancho, canto, clase, densidad):
    """Sección maciza a medida, sin atribuirle una designación normalizada."""
    ancho = numero(ancho, "Ancho", TOLERANCIA)
    canto = numero(canto, "Canto", TOLERANCIA)
    densidad = numero(densidad, "Densidad")
    if clase not in _MATERIALES:
        raise ValueError("Clase resistente desconocida")
    try:
        perfil = _registro(
            "a-medida",
            clase,
            "rect",
            ancho,
            canto,
            ancho * canto * 1e4,
            ancho * canto * densidad,
            ancho * canto**3 / 12 * 1e8,
            ancho * canto**2 / 6 * 1e6,
        )
    except OverflowError as error:
        raise ValueError("Sección fuera del intervalo numérico finito") from error
    validar(perfil)
    return perfil


def validar(perfil):
    if not isinstance(perfil, dict):
        raise ValueError("Se requiere un registro de sección")
    for clave in ("b", "h", "area", "peso", "Iy", "Wy", "E", "fd"):
        numero(perfil.get(clave), clave)
    if perfil.get("material") not in ("madera", "acero"):
        raise ValueError("Material resistente desconocido")
    if not isinstance(perfil.get("code"), str) or not perfil["code"]:
        raise ValueError("Falta la designación de la sección")
