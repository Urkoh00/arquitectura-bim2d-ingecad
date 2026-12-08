# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: puestos y equipos genéricos de fabricación digital, modelados con cuerpos ligeros propios.
from .muebles_fisicos import Diseno

FAMILIA = "Informática y fabricación digital"
NUEVOS = (
    (
        "mesa_ordenadores",
        "Puesto corrido de ordenadores",
        FAMILIA,
        2.40,
        0.80,
        1.10,
        "IfcFurniture",
        False,
    ),
    (
        "silla_oficina",
        "Silla de oficina",
        FAMILIA,
        0.65,
        0.65,
        1.10,
        "IfcFurniture",
        False,
    ),
    (
        "torre_cpu",
        "Torre de ordenador",
        FAMILIA,
        0.20,
        0.45,
        0.50,
        "IfcElectricAppliance",
        False,
    ),
    (
        "monitor_puesto",
        "Monitor de puesto",
        FAMILIA,
        0.50,
        0.18,
        0.40,
        "IfcElectricAppliance",
        False,
    ),
    (
        "impresora_3d",
        "Impresora 3D abierta",
        FAMILIA,
        0.50,
        0.50,
        0.60,
        "IfcElectricAppliance",
        False,
    ),
    (
        "impresora_3d_cerrada",
        "Impresora 3D con cerramiento",
        FAMILIA,
        0.55,
        0.55,
        0.65,
        "IfcElectricAppliance",
        False,
    ),
    (
        "plotter_corte",
        "Trazador de corte",
        FAMILIA,
        1.60,
        0.75,
        1.20,
        "IfcElectricAppliance",
        False,
    ),
    (
        "rack_bobinas",
        "Rack de materiales y bobinas",
        FAMILIA,
        1.20,
        0.50,
        1.80,
        "IfcFurniture",
        False,
    ),
)


def junta(diseno):
    return (
        min(0.0005, min(diseno.datos[c] for c in ("width", "depth", "height")) / 100)
        / diseno.datos["height"]
    )


def patas(diseno, techo):
    for x in (0.06, 0.88):
        for y in (0.06, 0.88):
            diseno.caja(
                "Pata", x, y, x + 0.06, y + 0.06, 0, techo - junta(diseno), ver=False
            )


def mesa(diseno):
    cantidad = diseno.datos.get("modules", 2)
    patas(diseno, 0.66)
    diseno.caja("Tablero del puesto", 0, 0, 1, 1, 0.66, 0.69, "Madera")
    for i in range(1, cantidad):
        x = i / cantidad
        diseno.caja(
            "Separador de puestos",
            x - 0.004,
            0.08,
            x + 0.004,
            0.96,
            0.69 + junta(diseno),
            1,
            "Madera",
        )


def silla(diseno):
    from .geom import solids

    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    perfil = [
        (0.42, 0.0),
        (0.58, 0.0),
        (0.58, 0.42),
        (1, 0.42),
        (1, 0.58),
        (0.58, 0.58),
        (0.58, 1),
        (0.42, 1),
        (0.42, 0.58),
        (0, 0.58),
        (0, 0.42),
        (0.42, 0.42),
    ]
    caras, volumen = solids.prism_solid(
        [(x * ancho, y * fondo) for x, y in perfil], 0, alto * 0.06
    )
    diseno.agregar("Base en cruz", caras, volumen)
    diseno.tubo(
        "Columna regulable",
        (ancho / 2, fondo / 2, alto * 0.06 + 0.0005),
        (ancho / 2, fondo / 2, alto * 0.43),
        min(ancho, fondo) * 0.08,
        ver=False,
    )
    diseno.caja(
        "Asiento", 0.10, 0.10, 0.90, 0.82, 0.43 + junta(diseno), 0.48, "Tapizado"
    )
    diseno.caja("Respaldo", 0.10, 0.84, 0.90, 0.96, 0.48 + junta(diseno), 1, "Tapizado")
    for x in (0.04, 0.92):
        diseno.caja(
            "Reposabrazos", x, 0.25, x + 0.04, 0.7, 0.62, 0.65, "Metal", ver=False
        )
        # La ménsula une el reposabrazos al asiento sin atravesar su material.
        izquierda = x < 0.5
        diseno.caja(
            "Ménsula de reposabrazos",
            x,
            0.60,
            x + 0.04,
            0.66,
            0.46,
            0.62 - junta(diseno),
            ver=False,
        )
        diseno.caja(
            "Unión al asiento",
            0.08 + 0.0005 / ancho if izquierda else 0.90 + 0.0005 / ancho,
            0.60,
            0.10 - 0.0005 / ancho if izquierda else 0.92 - 0.0005 / ancho,
            0.66,
            0.46,
            0.48,
            ver=False,
        )


def torre(diseno):
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    diseno.caja("Carcasa de torre", 0, 0.08, 1, 1, 0, 1)
    diseno.caja("Panel frontal", 0.02, 0.02, 0.98, 0.07, 0.02, 0.98, "Metal")
    diseno.tubo(
        "Pulsador",
        (ancho * 0.75, fondo * 0.005, alto * 0.88),
        (ancho * 0.75, fondo * 0.015, alto * 0.88),
        min(ancho, fondo) * 0.04,
        ver=False,
    )
    for z in (0.72, 0.78):
        diseno.caja(
            "Ranura frontal", 0.15, 0, 0.60, 0.015, z, z + 0.012, "Metal", ver=False
        )


def impresora(diseno):
    cerrada = diseno.datos["furniture_type"] == "impresora_3d_cerrada"
    j = junta(diseno)
    diseno.caja("Base de impresora", 0, 0, 1, 1, 0, 0.10)
    if cerrada:
        diseno.caja("Lateral izquierdo", 0, 0, 0.08, 0.92, 0.10 + j, 0.95)
        diseno.caja("Lateral derecho", 0.92, 0, 1, 0.92, 0.10 + j, 0.95)
        diseno.caja("Panel posterior", 0, 0.93, 1, 1, 0.10 + j, 0.95)
        diseno.caja("Tapa superior", 0, 0, 1, 1, 0.95 + j, 1)
        diseno.caja("Puerta transparente", 0.10, 0.04, 0.90, 0.05, 0.12, 0.92, "Vidrio")
    else:
        for x in (0, 0.92):
            diseno.caja("Montante del pórtico", x, 0.72, x + 0.08, 0.88, 0.10 + j, 0.90)
        diseno.caja("Puente superior", 0, 0.72, 1, 0.88, 0.90 + j, 1)
    diseno.caja("Cama de impresión", 0.15, 0.10, 0.85, 0.66, 0.12, 0.15)
    diseno.caja("Carro transversal", 0.09, 0.73, 0.91, 0.80, 0.62, 0.67, ver=False)
    diseno.caja("Cabezal de extrusión", 0.42, 0.54, 0.58, 0.70, 0.67 + j, 0.80)
    diseno.caja("Boquilla", 0.48, 0.57, 0.52, 0.62, 0.58, 0.67 - j, ver=False)


def plotter(diseno):
    patas(diseno, 0.72)
    diseno.caja("Mesa de corte", 0, 0, 1, 1, 0.72, 0.76)
    for x in (0.04, 0.92):
        diseno.caja(
            "Soporte del puente", x, 0.72, x + 0.04, 0.88, 0.76 + junta(diseno), 0.94
        )
    diseno.caja("Puente de corte", 0.04, 0.72, 0.96, 0.88, 0.94 + junta(diseno), 1)
    diseno.caja("Carro de cuchilla", 0.45, 0.54, 0.55, 0.70, 0.82, 0.95)


def reutilizar(diseno, tipo):
    from .muebles_catalogo import geometria as geometria_catalogo
    from .muebles_modelo import desde_piezas

    datos = {
        **diseno.datos,
        "furniture_type": tipo,
        "detalle_escala": [1, 1, 1],
        "punto_insercion": "inferior_izquierda",
        "position": (0, 0),
        "base": 0,
        "rotation": 0,
        "mirrored": False,
    }
    geometria = geometria_catalogo(datos)
    caras, volumen, _partes = desde_piezas(datos, geometria["piezas"])
    diseno.agregar(
        "Cuerpo reutilizado del catálogo",
        caras,
        volumen,
        "Metal" if tipo == "televisor" else "Madera",
    )


def rack(diseno):
    reutilizar(diseno, "estanteria")
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    cantidad = diseno.datos.get("modules", 3)
    radio = min(
        ancho * 0.93 / cantidad * 0.35, alto * (0.8 / (cantidad + 1) - 0.025) * 0.40
    )
    for nivel in dict.fromkeys((1, cantidad)):
        superior = (0.1 + 0.8 * nivel / (cantidad + 1) + 0.015) * alto
        for i in range(cantidad):
            centrox = (0.035 + 0.93 * (i + 0.5) / cantidad) * ancho
            diseno.anillo(
                "Bobina de material",
                (centrox, fondo * 0.20, superior + radio + 0.0005),
                radio,
                radio * 0.40,
                fondo * 0.35,
                "Plástico",
            )


def geometria(datos):
    diseno = Diseno(datos)
    tipo = datos["furniture_type"]
    if tipo == "monitor_puesto":
        reutilizar(diseno, "televisor")
    else:
        {
            "mesa_ordenadores": mesa,
            "silla_oficina": silla,
            "torre_cpu": torre,
            "impresora_3d": impresora,
            "impresora_3d_cerrada": impresora,
            "plotter_corte": plotter,
            "rack_bobinas": rack,
        }[tipo](diseno)
    return diseno.terminar()
