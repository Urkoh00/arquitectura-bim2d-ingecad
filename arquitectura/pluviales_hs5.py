# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: dimensiona pluviales con las tablas públicas 4.6, 4.7 y 4.8 del DB-HS 5.
# Transcripción contrastada con el documento oficial, no una aproximación.
# Procedencia y alcance normativo: docs/PLUVIALES_R35.md.
import math

FUENTE = "https://www.codigotecnico.org/pdf/Documentos/HS/DBHS.pdf"
PREAJUSTES = {"A": 60.0, "B": 85.0, "C": 100.0, "D": 130.0, "E": 160.0}
PENDIENTES = (0.5, 1.0, 2.0, 4.0)
CANALONES = (
    (100, (35, 45, 65, 95)),
    (125, (60, 80, 115, 165)),
    (150, (90, 125, 175, 255)),
    (200, (185, 260, 370, 520)),
    (250, (335, 475, 670, 930)),
)
BAJANTES = (
    (50, 65),
    (63, 113),
    (75, 177),
    (90, 318),
    (110, 580),
    (125, 805),
    (160, 1544),
    (200, 2700),
)


class CapacidadFueraDeTabla(ValueError):
    """Los datos son válidos, pero no existe una dimensión tabulada suficiente."""


def positivo(valor, nombre):
    if type(valor) not in (int, float) or not math.isfinite(valor) or valor <= 0:
        raise ValueError(nombre + " debe ser positivo y finito")
    return float(valor)


def superficie_corregida(area, intensidad):
    if type(area) not in (int, float) or not math.isfinite(area) or area < 0:
        raise ValueError("La superficie servida debe ser finita y no negativa")
    return area * positivo(intensidad, "Intensidad") / 100.0


def columna_pendiente(pendiente):
    positivo(pendiente, "Pendiente del canalón")
    if pendiente < PENDIENTES[0]:
        raise ValueError("Tabla 4.7: pendiente mínima tabulada 0,5 %")
    # Sin interpolación ni extrapolación: la columna inferior es conservadora.
    return max(i for i, valor in enumerate(PENDIENTES) if valor <= pendiente)


def canalon(area, intensidad, pendiente, seccion="semicircular"):
    corregida = superficie_corregida(area, intensidad)
    columna = columna_pendiente(pendiente)
    if seccion not in ("semicircular", "rectangular"):
        raise ValueError("Sección de canalón desconocida")
    for diametro, capacidades in CANALONES:
        if corregida <= capacidades[columna]:
            semicirculo = math.pi * (diametro / 1000.0) ** 2 / 8.0
            area_paso = semicirculo * (1.1 if seccion == "rectangular" else 1.0)
            return {
                "diametro_mm": diametro,
                "seccion": seccion,
                "area_corregida": corregida,
                "columna_pct": PENDIENTES[columna],
                "capacidad_m2": capacidades[columna],
                "area_paso_m2": area_paso,
                "ancho_m": diametro / 1000.0,
                "calado_m": area_paso / (diametro / 1000.0)
                if seccion == "rectangular"
                else diametro / 2000.0,
            }
    raise CapacidadFueraDeTabla("Tabla 4.7 superada: subdivida la superficie entre más bajantes")


def bajante(area, intensidad):
    corregida = superficie_corregida(area, intensidad)
    for diametro, capacidad in BAJANTES:
        if corregida <= capacidad:
            return diametro
    raise CapacidadFueraDeTabla("Tabla 4.8 superada: se necesitan más bajantes")


def minimo_sumideros(area):
    positivo(area, "Superficie de cubierta")
    if area < 100:
        return 2
    if area < 200:
        return 3
    if area < 500:
        return 4
    # En 500 m² la tabla no expresa igualdad: ambos criterios dan cuatro.
    return math.ceil(area / 150.0)


def proponer_reparto(area, intensidad, pendiente, seccion="semicircular"):
    """Número mínimo, DN tabulado por bajante y superficie real de cada parte.

    Cada recogida debe caber tanto en el canalón como en la bajante. La tabla
    de canalones suele limitar antes; dividir solo por la 4.8 no resolvería la red.
    No autoriza ni coloca los puntos: esa decisión pertenece al usuario.
    """
    corregida = superficie_corregida(area, intensidad)
    columna = columna_pendiente(pendiente)
    if seccion not in ("semicircular", "rectangular"):
        raise ValueError("Sección de canalón desconocida")
    capacidad = min(CANALONES[-1][1][columna], BAJANTES[-1][1])
    numero = max(1, math.ceil(corregida / capacidad))
    parte = area / numero
    # Se vuelve a dimensionar con las funciones públicas y las mismas tablas.
    canalon(parte, intensidad, pendiente, seccion)
    return numero, bajante(parte, intensidad), parte
