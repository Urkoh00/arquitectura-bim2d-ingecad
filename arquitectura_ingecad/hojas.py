# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: FORMATO: hoja de papel DIN (UNE-EN ISO 5457) a escala en el espacio
#   modelo, con recuadro de márgenes y rótulo; sin Qt.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Cálculo de la hoja a escala (traducción mejorada de la rutina FP del usuario).

Las medidas del papel están en milímetros; el dibujo, en metros. A escala
1:E, un milímetro de papel son E/1000 metros del dibujo. La hoja se sitúa por
su esquina inferior izquierda o por su centro y puede girarse cualquier
ángulo (la rutina original solo la giraba 90°, después de dibujarla).
"""
import math

TOLERANCIA = 1e-7

# Ancho × alto en mm en la orientación habitual de cada hoja (la de la rutina
# original: A4 vertical, las demás apaisadas).
FORMATOS = {
    "A4": (210.0, 297.0),
    "A3": (420.0, 297.0),
    "A2": (594.0, 420.0),
    "A1": (841.0, 594.0),
    "A0": (1189.0, 841.0),
}
PERSONALIZADO = "Personalizado"
ORIENTACIONES = ("Vertical", "Horizontal")
REFERENCIAS = ("Esquina", "Centro")
ESCALAS = (50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000)
# Márgenes de la UNE-EN ISO 5457: 20 mm a la izquierda (encuadernación), 10 mm el resto.
MARGEN_ENCUADERNACION = 20.0
MARGEN = 10.0
ALTURA_ROTULO = 3.5  # mm de papel

POR_DEFECTO = {"formato": "A3", "orientacion": "Horizontal", "escala": 500.0,
               "ancho": 420.0, "alto": 297.0, "referencia": "Esquina",
               "recuadro": True, "rotulo": True}


def _positivo(valor, nombre):
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        raise ValueError(f"{nombre}: escriba un número") from None
    if not math.isfinite(numero) or numero <= TOLERANCIA:
        raise ValueError(f"{nombre} debe ser mayor que cero")
    return numero


def normalizar(datos):
    """Copia validada de las opciones de la hoja."""
    salida = dict(POR_DEFECTO, **(datos or {}))
    if salida["formato"] not in FORMATOS and salida["formato"] != PERSONALIZADO:
        raise ValueError(f"Formato desconocido: {salida['formato']}")
    if salida["orientacion"] not in ORIENTACIONES:
        raise ValueError(f"Orientación desconocida: {salida['orientacion']}")
    if salida["referencia"] not in REFERENCIAS:
        raise ValueError(f"Punto de inserción desconocido: {salida['referencia']}")
    salida["escala"] = _positivo(salida["escala"], "La escala")
    salida["ancho"] = _positivo(salida["ancho"], "El ancho de la hoja")
    salida["alto"] = _positivo(salida["alto"], "El alto de la hoja")
    salida["recuadro"] = bool(salida["recuadro"])
    salida["rotulo"] = bool(salida["rotulo"])
    return salida


def orientacion_habitual(formato):
    ancho, alto = FORMATOS.get(formato, (1.0, 1.0))
    return "Vertical" if alto > ancho else "Horizontal"


def papel(datos):
    """(ancho, alto) en mm del papel, ya orientado."""
    if datos["formato"] == PERSONALIZADO:
        return datos["ancho"], datos["alto"]
    corto, largo = sorted(FORMATOS[datos["formato"]])
    return (corto, largo) if datos["orientacion"] == "Vertical" else (largo, corto)


def a_dibujo(milimetros, escala):
    """Milímetros de papel → metros del dibujo a escala 1:escala."""
    return milimetros * escala / 1000.0


def _situar(locales, origen, giro):
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    return [(origen[0] + x * c - y * s, origen[1] + x * s + y * c) for x, y in locales]


def _rectangulo(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def hoja(datos, punto, giro=0.0):
    """Contorno, recuadro, rótulo y medidas de la hoja situada en ``punto``.

    Devuelve {"contorno": 4 puntos, "recuadro": 4 puntos o None,
    "rotulo": (texto, posición abajo a la derecha, altura, giro) o None, "ancho": m, "alto": m}.
    """
    datos = normalizar(datos)
    ancho_mm, alto_mm = papel(datos)
    e = datos["escala"]
    ancho, alto = a_dibujo(ancho_mm, e), a_dibujo(alto_mm, e)
    dx, dy = (-ancho / 2.0, -alto / 2.0) if datos["referencia"] == "Centro" else (0.0, 0.0)
    salida = {"contorno": _situar(_rectangulo(dx, dy, dx + ancho, dy + alto), punto, giro),
              "recuadro": None, "rotulo": None, "ancho": ancho, "alto": alto}
    izquierda = a_dibujo(MARGEN_ENCUADERNACION, e)
    margen = a_dibujo(MARGEN, e)
    if datos["recuadro"] and ancho > izquierda + margen and alto > 2 * margen:
        salida["recuadro"] = _situar(
            _rectangulo(dx + izquierda, dy + margen, dx + ancho - margen, dy + alto - margen),
            punto, giro)
    if datos["rotulo"]:
        nombre = datos["formato"] if datos["formato"] != PERSONALIZADO else \
            f"{ancho_mm:g} × {alto_mm:g} mm"
        texto = f"{nombre} · E 1:{datos['escala']:g}"
        altura = a_dibujo(ALTURA_ROTULO, e)
        interior = margen if datos["recuadro"] else 0.0
        # alineado abajo a la derecha, dentro del recuadro
        local = (dx + ancho - interior - altura * 0.6, dy + interior + altura * 0.6)
        salida["rotulo"] = (texto, _situar([local], punto, giro)[0], altura, giro)
    return salida


def giro_hacia(punto, otro):
    """Ángulo (grados) de ``punto`` a ``otro``; 0 si coinciden."""
    dx, dy = otro[0] - punto[0], otro[1] - punto[1]
    if math.hypot(dx, dy) <= TOLERANCIA:
        return 0.0
    return math.degrees(math.atan2(dy, dx))


def resumen(datos):
    datos = normalizar(datos)
    ancho_mm, alto_mm = papel(datos)
    e = datos["escala"]
    nombre = datos["formato"] if datos["formato"] != PERSONALIZADO else "hoja personalizada"
    return (f"{nombre} {datos['orientacion'].lower()} ({ancho_mm:g} × {alto_mm:g} mm) a 1:{e:g} "
            f"= {a_dibujo(ancho_mm, e):.2f} × {a_dibujo(alto_mm, e):.2f} m")
