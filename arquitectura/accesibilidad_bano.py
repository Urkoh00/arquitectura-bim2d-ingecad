# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: criterios geométricos contrastados para aseos de uso público en Extremadura, sin certificar el proyecto.
from .geom.soldadura import TOLERANCIA

# DB-SUA, Anejo A (articulado 14-06-2022); Decreto 135/2018, artículo 29.
# Los espacios de transferencia extremeños tienen profundidad 1,20 m: no se
# sustituyen por los 0,75 m del mínimo estatal para la transferencia al inodoro.
GIRO = 1.50
TRANSFERENCIA_ANCHO = 0.80
TRANSFERENCIA_FONDO = 1.20
ASIENTO_MINIMO = 0.45
ASIENTO_MAXIMO = 0.50
LAVABO_ALTURA_MAXIMA = 0.85
LAVABO_LIBRE_ALTURA = 0.70
LAVABO_LIBRE_FONDO = 0.50
BARRA_ALTURA_MINIMA = 0.70
BARRA_ALTURA_MAXIMA = 0.75
BARRA_LONGITUD_MINIMA = 0.70
BARRA_DIAMETRO_MINIMO = 0.030
BARRA_DIAMETRO_MAXIMO = 0.040
BARRAS_SEPARACION_MINIMA = 0.65
BARRAS_SEPARACION_MAXIMA = 0.70
PENDIENTE_DUCHA_MAXIMA = 0.02
REJILLA_HUECO_MAXIMO = 0.015


def diagnostico(datos):
    """Informa de dimensiones; no impide dibujar un elemento existente distinto."""
    tipo = datos["furniture_type"]
    avisos = []
    sx, sy, sz = datos.get("detalle_escala", (1, 1, 1))
    asiento = datos.get("asiento_altura", 0) * sz
    borde = datos.get("lavabo_altura", 0) * sz
    diametro = datos.get("diametro_barra", 0) * max(sx, sy, sz)

    def intervalo(valor, minimo, maximo, mensaje):
        if not minimo - TOLERANCIA <= valor <= maximo + TOLERANCIA:
            avisos.append(mensaje)

    if tipo in ("inodoro_accesible", "asiento_abatible"):
        intervalo(
            asiento,
            ASIENTO_MINIMO,
            ASIENTO_MAXIMO,
            "La altura del asiento debe estar entre 0,45 y 0,50 m (DB-SUA).",
        )
    if tipo == "lavabo_accesible":
        if borde > LAVABO_ALTURA_MAXIMA + TOLERANCIA:
            avisos.append("El borde del lavabo supera 0,85 m (DB-SUA).")
        if (
            borde - min(0.10, datos["lavabo_altura"] * 0.12) * sz
            < LAVABO_LIBRE_ALTURA - TOLERANCIA
        ):
            avisos.append("El modelo no deja 0,70 m libres bajo el lavabo (DB-SUA).")
        if datos["depth"] < LAVABO_LIBRE_FONDO - TOLERANCIA:
            avisos.append("Faltan 0,50 m de profundidad libre bajo el lavabo (DB-SUA).")
    if tipo in ("barra_fija", "barra_abatible", "barra_u"):
        intervalo(
            datos["height"] - datos["diametro_barra"] * sz / 2,
            BARRA_ALTURA_MINIMA,
            BARRA_ALTURA_MAXIMA,
            "La barra horizontal debe estar entre 0,70 y 0,75 m (DB-SUA).",
        )
        intervalo(
            diametro,
            BARRA_DIAMETRO_MINIMO,
            BARRA_DIAMETRO_MAXIMO,
            "El diámetro de agarre debe estar entre 30 y 40 mm (DB-SUA).",
        )
        largo = datos["depth"] if tipo == "barra_abatible" else datos["width"]
        if largo < BARRA_LONGITUD_MINIMA - TOLERANCIA:
            avisos.append("La barra horizontal tiene menos de 0,70 m (DB-SUA).")
    if tipo == "ducha_accesible" and (
        max(datos["width"], datos["depth"]) < 1.20 - TOLERANCIA
        or min(datos["width"], datos["depth"]) < 0.80 - TOLERANCIA
    ):
        avisos.append("La plaza de ducha no contiene 1,20 × 0,80 m (DB-SUA).")
    if tipo == "ducha_accesible" and sz / min(sx, sy) > 1 + TOLERANCIA:
        # ESCALA no conserva una pendiente cuando sus factores son distintos.
        # Se advierte sin transformar el objeto para forzar un cumplimiento.
        avisos.append(
            "La escala no uniforme puede superar el 2 % de pendiente: revise los faldones reales."
        )
    return avisos
