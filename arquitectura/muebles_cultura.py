# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: danza, juegos y fotografía mediante piezas genéricas propias y cuerpos reutilizados del catálogo.

from .geom import solids
from .muebles_fisicos import Diseno
from .muebles_informatica import junta, patas, reutilizar

NUEVOS = (
    (
        "barra_ballet_mural",
        "Barra de ballet mural",
        "Danza y expresión",
        2,
        0.16,
        1.10,
        "IfcFurniture",
        False,
    ),
    (
        "barra_ballet_pie",
        "Barra de ballet de pie",
        "Danza y expresión",
        2,
        0.60,
        1.10,
        "IfcFurniture",
        False,
    ),
    (
        "aro_aereo",
        "Aro aéreo con anclaje representado",
        "Danza y expresión",
        0.90,
        0.25,
        3.2,
        "IfcFurniture",
        False,
    ),
    (
        "telas_aereas",
        "Telas aéreas con anclaje representado",
        "Danza y expresión",
        0.90,
        0.30,
        3.2,
        "IfcFurniture",
        False,
    ),
    (
        "espejo_sala",
        "Espejo mural de sala",
        "Danza y expresión",
        2,
        0.04,
        2,
        "IfcFurniture",
        False,
    ),
    (
        "mesa_pingpong",
        "Mesa de ping-pong plegable abierta",
        "Juegos y ocio",
        2.74,
        1.525,
        0.92,
        "IfcFurniture",
        False,
    ),
    (
        "mesa_pingpong_plegada",
        "Mesa de ping-pong plegada",
        "Juegos y ocio",
        0.75,
        1.525,
        1.90,
        "IfcFurniture",
        False,
    ),
    (
        "futbolin",
        "Mesa de futbolín",
        "Juegos y ocio",
        1.40,
        1.20,
        0.95,
        "IfcFurniture",
        False,
    ),
    (
        "mesa_juegos",
        "Mesa modular de juegos",
        "Juegos y ocio",
        1.20,
        0.80,
        0.75,
        "IfcFurniture",
        False,
    ),
    (
        "silla_apilable",
        "Silla apilable",
        "Juegos y ocio",
        0.50,
        0.50,
        0.85,
        "IfcFurniture",
        False,
    ),
    (
        "mesa_revelado",
        "Mesa de revelado con cubetas",
        "Laboratorio de fotografía",
        1.80,
        0.70,
        0.90,
        "IfcFurniture",
        True,
    ),
    (
        "ampliadora",
        "Ampliadora fotográfica",
        "Laboratorio de fotografía",
        0.50,
        0.60,
        0.90,
        "IfcElectricAppliance",
        False,
    ),
    (
        "armario_opaco",
        "Armario opaco de secado",
        "Laboratorio de fotografía",
        0.80,
        0.55,
        1.80,
        "IfcFurniture",
        False,
    ),
)


def ballet(diseno):
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    diametro = min(0.04, fondo * 0.3)
    centro = alto - diametro / 2
    centro_y = (
        fondo / 2
        if diseno.datos["furniture_type"] == "barra_ballet_pie"
        else diametro / 2
    )
    diseno.tubo(
        "Barra de ballet",
        (0, centro_y, centro),
        (ancho, centro_y, centro),
        diametro,
        "Madera",
    )
    if diseno.datos["furniture_type"] == "barra_ballet_pie":
        for x in (0.12, 0.88):
            diseno.caja("Pie de apoyo", x - 0.05, 0, x + 0.05, 1, 0, 0.025)
            diseno.tubo(
                "Montante",
                (ancho * x, fondo / 2, 0.025 * alto + 0.0005),
                (ancho * x, fondo / 2, alto - diametro - 0.0005),
                diametro,
                ver=False,
            )
    else:
        for x in (0.12, 0.88):
            diseno.caja("Placa mural", x - 0.02, 0.90, x + 0.02, 1, 0.91, 1)
            diseno.tubo(
                "Separador mural",
                (ancho * x, centro_y + diametro / 2 + 0.0005, centro),
                (ancho * x, fondo * 0.9 - 0.0005, centro),
                diametro * 0.5,
                ver=False,
            )


def anclaje_aereo(diseno):
    alto = diseno.datos["height"]
    diseno.caja("Placa constructiva de anclaje", 0, 0, 1, 1, 0.96, 1)
    for x in (0.30, 0.65):
        for y in (0.15, 0.75):
            diseno.caja(
                "Cabeza de fijación",
                x,
                y,
                x + 0.05,
                y + 0.10,
                0.94,
                0.96 - junta(diseno),
                ver=False,
            )
    return 0.94 * alto


def danza(diseno):
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    superior = anclaje_aereo(diseno)
    if diseno.datos["furniture_type"] == "aro_aereo":
        radio = ancho / 2
        if alto * 0.52 + radio + 0.001 >= superior:
            raise ValueError("El aro no cabe bajo el anclaje con esta altura")
        espesor = min(0.025, fondo * 0.15)
        diseno.anillo(
            "Aro de danza",
            (ancho / 2, fondo * 0.4, alto * 0.52),
            radio,
            radio - min(0.025, radio * 0.15),
            espesor,
        )
        diseno.tubo(
            "Suspensión del aro",
            (ancho / 2, fondo * 0.4 + espesor / 2, alto * 0.52 + radio + 0.0005),
            (ancho / 2, fondo * 0.4 + espesor / 2, superior - 0.0005),
            min(0.012, fondo * 0.08),
            "Tejido",
            ver=False,
        )
    else:
        for x0, x1, y in ((0.20, 0.45, 0.32), (0.55, 0.80, 0.62)):
            diseno.caja(
                "Banda textil",
                x0,
                y,
                x1,
                y + 0.015,
                0.10,
                0.96 - junta(diseno),
                "Tejido",
            )


def espejo(diseno):
    diseno.caja("Vidrio de espejo mural", 0, 0, 1, 0.15, 0.05, 1, "Vidrio")
    for x in (0.02, 0.94):
        for z in (0.1, 0.9):
            diseno.caja(
                "Soporte del espejo", x, 0.16, x + 0.04, 1, z, z + 0.04, ver=False
            )


def pingpong(diseno):
    alto = diseno.datos["height"]
    if diseno.datos["furniture_type"] == "mesa_pingpong_plegada":
        diseno.caja("Base de transporte", 0, 0.12, 1, 0.88, 0, 0.06)
        diseno.caja(
            "Soporte central", 0.42, 0.35, 0.58, 0.65, 0.06 + junta(diseno), 0.28
        )
        for x in (0.30, 0.66):
            diseno.caja(
                "Medio tablero plegado",
                x,
                0,
                x + 0.025,
                1,
                0.28 + junta(diseno),
                1,
                "Madera",
            )
        return
    tapa = 0.76 / alto
    patas(diseno, tapa - 0.018 / alto)
    diseno.caja(
        "Tablero izquierdo", 0, 0, 0.498, 1, tapa - 0.018 / alto, tapa, "Madera"
    )
    diseno.caja("Tablero derecho", 0.502, 0, 1, 1, tapa - 0.018 / alto, tapa, "Madera")
    diseno.caja(
        "Red", 0.499, 0.03, 0.501, 0.97, tapa + junta(diseno), 0.9125 / alto, "Tejido"
    )
    for y in (0, 0.975):
        diseno.caja("Poste de red", 0.496, y, 0.504, y + 0.025, tapa + junta(diseno), 1)


def futbolin(diseno):
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    # El fondo incluye las varillas; las patas pertenecen al cuerpo central.
    for x in (0.06, 0.88):
        for y in (0.26, 0.68):
            diseno.caja(
                "Pata", x, y, x + 0.06, y + 0.06, 0, 0.72 - junta(diseno), ver=False
            )
    diseno.caja("Cuerpo de mesa", 0, 0.20, 1, 0.80, 0.72, 0.76, "Madera")
    diseno.caja(
        "Campo de juego", 0.04, 0.24, 0.96, 0.76, 0.76 + junta(diseno), 0.78, "Madera"
    )
    for y in (0.20, 0.77):
        diseno.caja(
            "Banda lateral", 0, y, 1, y + 0.03, 0.78 + junta(diseno), 0.85, "Madera"
        )
    diametro = min(0.008, ancho * 0.01)
    for i, cantidad in enumerate((1, 2, 3, 5, 5, 3, 2, 1)):
        x = (0.1 + 0.8 * i / 7) * ancho
        diseno.tubo(
            "Varilla de juego", (x, 0, alto * 0.88), (x, fondo, alto * 0.88), diametro
        )
        z_superior = 0.88 - diametro / 2 / alto - junta(diseno)
        for j in range(cantidad):
            y = 0.26 + 0.48 * (j + 0.5) / cantidad
            diseno.caja(
                "Jugador",
                x / ancho - 0.012,
                y - 0.012,
                x / ancho + 0.012,
                y + 0.012,
                0.79,
                z_superior,
                "Plástico",
                ver=False,
            )
    diseno.caja("Marcador", 0.46, 0.805, 0.54, 0.85, 0.86, 1, "Madera", ver=False)


def mesa_juegos(diseno):
    patas(diseno, 0.95)
    diseno.caja("Panel izquierdo", 0, 0, 0.498, 1, 0.95, 1, "Madera")
    diseno.caja("Panel derecho", 0.502, 0, 1, 1, 0.95, 1, "Madera")


def silla(diseno):
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    diametro = min(0.025, ancho * 0.06, fondo * 0.06)
    for x, y in ((0.06, 0.06), (0.94, 0.06), (0.06, 0.94), (0.94, 0.94)):
        superiorx = 0.16 if x < 0.5 else 0.84
        superiory = 0.16 if y < 0.5 else 0.84
        diseno.tubo(
            "Pata inclinada",
            (x * ancho, y * fondo, 0),
            (superiorx * ancho, superiory * fondo, alto * 0.50 - 0.0005),
            diametro,
            ver=False,
        )
    diseno.caja("Asiento apilable", 0, 0, 1, 0.87, 0.50, 0.55, "Madera")
    caras, volumen = solids.prism_solid(
        [
            (0.10 * ancho, 0.87 * fondo),
            (0.90 * ancho, 0.87 * fondo),
            (0.90 * ancho, 0.90 * fondo),
            (0.10 * ancho, 0.90 * fondo),
        ],
        alto * 0.55 + 0.0005,
        alto * 0.45 - 0.0005,
    )
    caras = [
        (
            [
                (x, y + (z - alto * 0.55) * 0.10 * fondo / (0.45 * alto), z)
                for x, y, z in exterior
            ],
            [],
        )
        for exterior, _huecos in caras
    ]
    diseno.agregar("Respaldo inclinado", caras, volumen, "Madera")


def revelado(diseno):
    from .muebles_modelo import desde_piezas

    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    patas(diseno, 0.83)
    exterior = [(0, 0), (ancho, 0), (ancho, fondo), (0, fondo)]
    huecos = []
    for i in range(3):
        x0 = (0.04 + i * 0.32) * ancho
        x1 = x0 + 0.28 * ancho
        huecos.append(
            [
                (x0, fondo * 0.12),
                (x1, fondo * 0.12),
                (x1, fondo * 0.85),
                (x0, fondo * 0.85),
            ]
        )
    pieza = {
        "nombre": "Tablero perforado",
        "perfil": exterior,
        "huecos": huecos,
        "z0": alto * 0.83,
        "z1": alto * 0.87,
        "material": "Metal",
    }
    locales = {
        **diseno.datos,
        "position": (0, 0),
        "base": 0,
        "rotation": 0,
        "mirrored": False,
    }
    caras, volumen, _ = desde_piezas(locales, [pieza])
    diseno.agregar("Tablero de laboratorio", caras, volumen)
    for i, hueco in enumerate(huecos):
        margen = 0.0005
        x0, y0 = hueco[0]
        x1, y1 = hueco[2]
        fondo = {
            "nombre": "Fondo cubeta",
            "perfil": [
                (x0 + margen, y0 + margen),
                (x1 - margen, y0 + margen),
                (x1 - margen, y1 - margen),
                (x0 + margen, y1 - margen),
            ],
            "huecos": [],
            "z0": alto * 0.78,
            "z1": alto * 0.80,
            "material": "Plástico",
        }
        interior = [
            (x0 + 0.01, y0 + 0.01),
            (x1 - 0.01, y0 + 0.01),
            (x1 - 0.01, y1 - 0.01),
            (x0 + 0.01, y1 - 0.01),
        ]
        pared = {
            **fondo,
            "nombre": "Pared cubeta",
            "huecos": [interior],
            "z0": alto * 0.80 + 0.0005,
            "z1": alto,
        }
        caras, volumen, _ = desde_piezas(locales, [fondo, pared])
        diseno.agregar("Cubeta de revelado", caras, volumen, "Plástico")


def ampliadora(diseno):
    diseno.caja("Base de ampliadora", 0, 0, 1, 1, 0, 0.08)
    diseno.caja(
        "Columna de ampliadora", 0.45, 0.82, 0.55, 0.92, 0.08 + junta(diseno), 1
    )
    diseno.caja("Brazo del cabezal", 0.43, 0.62, 0.57, 0.80, 0.78, 0.84, ver=False)
    diseno.caja("Cabezal óptico", 0.20, 0.10, 0.80, 0.60, 0.64, 0.90)
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    diseno.tubo(
        "Objetivo",
        (ancho * 0.5, fondo * 0.35, alto * 0.54),
        (ancho * 0.5, fondo * 0.35, alto * 0.64 - 0.0005),
        min(ancho, fondo) * 0.15,
        "Vidrio",
    )


def geometria(datos):
    diseno = Diseno(datos)
    tipo = datos["furniture_type"]
    if tipo == "armario_opaco":
        reutilizar(diseno, "armario_exento")
    elif tipo in ("barra_ballet_mural", "barra_ballet_pie"):
        ballet(diseno)
    elif tipo in ("aro_aereo", "telas_aereas"):
        danza(diseno)
    elif tipo in ("mesa_pingpong", "mesa_pingpong_plegada"):
        pingpong(diseno)
    else:
        {
            "espejo_sala": espejo,
            "futbolin": futbolin,
            "mesa_juegos": mesa_juegos,
            "silla_apilable": silla,
            "mesa_revelado": revelado,
            "ampliadora": ampliadora,
        }[tipo](diseno)
    return diseno.terminar()
