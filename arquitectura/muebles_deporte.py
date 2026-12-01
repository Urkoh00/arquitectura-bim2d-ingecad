# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: perfiles de skate y aparatos de entrenamiento genéricos, sin cálculo resistente ni copias comerciales.
import math

from .muebles_fisicos import Diseno
from .muebles_informatica import junta

NUEVOS = (
    (
        "quarter_pipe",
        "Rampa de cuarto de tubo",
        "Skate de interior",
        2,
        2,
        1.2,
        "IfcFurniture",
        False,
    ),
    (
        "mini_rampa",
        "Rampa doble",
        "Skate de interior",
        2.4,
        4,
        1.2,
        "IfcFurniture",
        False,
    ),
    (
        "fun_box",
        "Plataforma con rampas y raíl",
        "Skate de interior",
        2.4,
        3,
        1,
        "IfcFurniture",
        False,
    ),
    (
        "cajon_ledge",
        "Cajón con borde de deslizamiento",
        "Skate de interior",
        2,
        0.6,
        0.45,
        "IfcFurniture",
        False,
    ),
    (
        "grind_rail",
        "Raíl de deslizamiento",
        "Skate de interior",
        2,
        0.35,
        0.55,
        "IfcFurniture",
        False,
    ),
    ("bank", "Rampa plana", "Skate de interior", 2, 1.5, 0.6, "IfcFurniture", False),
    (
        "manual_pad",
        "Plataforma baja",
        "Skate de interior",
        2,
        1,
        0.20,
        "IfcFurniture",
        False,
    ),
    (
        "piramide_skate",
        "Pirámide de skate",
        "Skate de interior",
        2.4,
        2.4,
        0.60,
        "IfcFurniture",
        False,
    ),
    (
        "plataformas_parkour",
        "Plataformas de parkour",
        "Parkour y calistenia",
        2.4,
        1,
        1.2,
        "IfcFurniture",
        False,
    ),
    (
        "barras_salto",
        "Barras de salto",
        "Parkour y calistenia",
        2,
        2,
        1.2,
        "IfcFurniture",
        False,
    ),
    (
        "muro_parkour",
        "Muro de parkour",
        "Parkour y calistenia",
        2,
        0.3,
        1.8,
        "IfcFurniture",
        False,
    ),
    (
        "estructura_calistenia",
        "Estructura de calistenia",
        "Parkour y calistenia",
        2.4,
        1.4,
        2.4,
        "IfcFurniture",
        False,
    ),
    (
        "dominadas",
        "Pórtico de dominadas",
        "Parkour y calistenia",
        1.8,
        0.6,
        2.3,
        "IfcFurniture",
        False,
    ),
    (
        "barra_fija_calistenia",
        "Barra fija de entrenamiento",
        "Parkour y calistenia",
        1.8,
        0.5,
        1.5,
        "IfcFurniture",
        False,
    ),
    (
        "paralelas",
        "Barras paralelas",
        "Parkour y calistenia",
        1.8,
        0.9,
        1.1,
        "IfcFurniture",
        False,
    ),
    (
        "espaldera",
        "Espaldera",
        "Parkour y calistenia",
        0.9,
        0.18,
        2.2,
        "IfcFurniture",
        False,
    ),
    (
        "anillas",
        "Anillas de entrenamiento",
        "Parkour y calistenia",
        1.2,
        0.25,
        2.5,
        "IfcFurniture",
        False,
    ),
)


def medida_tubo(diseno):
    return min(0.05, min(diseno.datos[c] for c in ("width", "depth", "height")) * 0.12)


def portico(diseno, y, altura, franja=(0, 1)):
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    diametro = medida_tubo(diseno)
    z = altura * alto - diametro / 2
    for x in (0.12, 0.88):
        diseno.caja(
            "Placa de apoyo",
            x - 0.06,
            franja[0],
            x + 0.06,
            franja[1],
            0,
            0.025,
            ver=False,
        )
        diseno.tubo(
            "Montante",
            (x * ancho, y * fondo, 0.025 * alto + 0.0005),
            (x * ancho, y * fondo, z - diametro / 2 - 0.0005),
            diametro,
            ver=False,
        )
    diseno.tubo("Barra horizontal", (0, y * fondo, z), (ancho, y * fondo, z), diametro)


def rampa(diseno):
    tipo = diseno.datos["furniture_type"]
    if tipo == "bank":
        perfil = [(0, 0), (1, 0), (1, 1)]
    elif tipo == "quarter_pipe":
        perfil = [(0, 0), (1, 0), (1, 1), (0.8, 1)]
        perfil.extend(
            (0.8 * math.sin(math.pi * i / 16), 1 - math.cos(math.pi * i / 16))
            for i in range(7, 0, -1)
        )
    elif tipo == "mini_rampa":
        perfil = [(0, 0), (1, 0), (1, 1), (0.9, 1)]
        perfil.extend(
            (
                0.65 + 0.25 * math.sin(math.pi * i / 12),
                0.03 + 0.97 * (1 - math.cos(math.pi * i / 12)),
            )
            for i in range(5, -1, -1)
        )
        perfil.append((0.35, 0.03))
        perfil.extend(
            (
                0.35 - 0.25 * math.sin(math.pi * i / 12),
                0.03 + 0.97 * (1 - math.cos(math.pi * i / 12)),
            )
            for i in range(1, 7)
        )
        perfil.append((0, 1))
    else:
        perfil = [(0, 0), (1, 0), (0.66, 0.60), (0.34, 0.60)]
    diseno.perfil_lateral("Cuerpo de rampa", perfil, "Genérico")
    if tipo == "fun_box":
        ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
        diametro = medida_tubo(diseno)
        cota = alto - diametro / 2
        for x in (0.2, 0.8):
            diseno.tubo(
                "Soporte de raíl",
                (x * ancho, fondo / 2, 0.60 * alto + 0.0005),
                (x * ancho, fondo / 2, alto - diametro - 0.0005),
                diametro,
                ver=False,
            )
        diseno.tubo(
            "Raíl superior", (0, fondo / 2, cota), (ancho, fondo / 2, cota), diametro
        )


def plataforma(diseno):
    tipo = diseno.datos["furniture_type"]
    if tipo == "plataformas_parkour":
        for x0, x1, cota in ((0, 0.30, 0.40), (0.35, 0.65, 0.70), (0.70, 1, 1)):
            diseno.caja("Plataforma de salto", x0, 0, x1, 1, 0, cota, "Genérico")
    else:
        diseno.caja("Cuerpo de apoyo", 0, 0, 1, 1, 0, 0.95, "Madera")
        diseno.caja("Superficie superior", 0, 0, 1, 1, 0.95 + junta(diseno), 1, "Metal")


def piramide(diseno):
    from .muebles_detalle3d import Diseno as DisenoAfin, solido_detallado

    datos = {
        **diseno.datos,
        "punto_insercion": "inferior_izquierda",
        "position": (0, 0),
        "base": 0,
        "rotation": 0,
        "mirrored": False,
    }
    afin = DisenoAfin(datos)
    esquinas = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for i in range(4):
        afin.perfil(
            "Paño de pirámide",
            [esquinas[i], esquinas[(i + 1) % 4], (0.5, 0.5)],
            0,
            1,
            "Genérico",
            [0, 0, 1],
        )
    caras, volumen, _ = solido_detallado(datos, afin.piezas)
    diseno.agregar("Pirámide de entrenamiento", caras, volumen, "Genérico")


def paralelas(diseno):
    portico(diseno, 0.15, 1, (0, 0.30))
    portico(diseno, 0.85, 1, (0.70, 1))


def estructura(diseno):
    portico(diseno, 0.12, 1, (0, 0.24))
    portico(diseno, 0.88, 0.85, (0.76, 1))
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    diametro = medida_tubo(diseno)
    diseno.tubo(
        "Barra longitudinal",
        (0.5 * ancho, 0.12 * fondo, 0.7 * alto),
        (0.5 * ancho, 0.88 * fondo, 0.7 * alto),
        diametro,
    )
    for y in (0.12, 0.88):
        diseno.caja(
            "Apoyo intermedio", 0.44, y - 0.06, 0.56, y + 0.06, 0, 0.025, ver=False
        )
        diseno.tubo(
            "Montante intermedio",
            (0.5 * ancho, y * fondo, 0.025 * alto + 0.0005),
            (0.5 * ancho, y * fondo, 0.7 * alto - diametro / 2 - 0.0005),
            diametro,
            ver=False,
        )


def espaldera(diseno):
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    for x in (0, 0.94):
        diseno.caja("Larguero", x, 0.5, x + 0.06, 1, 0, 1, "Madera")
    diametro = min(0.035, fondo * 0.25, ancho * 0.04)
    for i in range(1, 9):
        diseno.tubo(
            "Peldaño de espaldera",
            (0.06 * ancho + 0.0005, fondo * 0.45, alto * i / 9),
            (0.94 * ancho - 0.0005, fondo * 0.45, alto * i / 9),
            diametro,
            "Madera",
            ver=i in (1, 8),
        )


def anillas(diseno):
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    diseno.caja("Placa superior de anclaje", 0, 0, 1, 1, 0.98, 1)
    radio = min(0.09, ancho * 0.15, alto * 0.12)
    for x in (0.30, 0.70):
        diseno.anillo(
            "Anilla",
            (ancho * x, fondo * 0.40, alto * 0.55),
            radio,
            radio * 0.70,
            min(0.025, fondo * 0.20),
        )
        diseno.tubo(
            "Tirante",
            (ancho * x, fondo * 0.45, alto * 0.55 + radio + 0.0005),
            (ancho * x, fondo * 0.45, 0.98 * alto - 0.0005),
            min(0.008, fondo * 0.08),
            "Tejido",
            ver=False,
        )


def geometria(datos):
    diseno = Diseno(datos)
    tipo = datos["furniture_type"]
    if tipo in ("quarter_pipe", "mini_rampa", "fun_box", "bank"):
        rampa(diseno)
    elif tipo == "piramide_skate":
        piramide(diseno)
    elif tipo in ("cajon_ledge", "manual_pad", "plataformas_parkour", "muro_parkour"):
        plataforma(diseno)
    elif tipo in ("grind_rail", "dominadas", "barra_fija_calistenia"):
        portico(diseno, 0.5, 1)
    elif tipo == "barras_salto":
        for y, altura in ((0.15, 0.5), (0.5, 0.75), (0.85, 1)):
            portico(diseno, y, altura, (y - 0.15, y + 0.15))
    else:
        {
            "estructura_calistenia": estructura,
            "paralelas": paralelas,
            "espaldera": espaldera,
            "anillas": anillas,
        }[tipo](diseno)
    return diseno.terminar()
