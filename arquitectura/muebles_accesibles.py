# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sanitarios y apoyos accesibles físicos; las reservas de maniobra no se convierten en material.
import math

from . import muebles_r52_tipos as tipos
from .geom import solids
from .geom.soldadura import TOLERANCIA
from .muebles_fisicos import Diseno

TIPOS = tipos.TIPOS


def validar_opciones(datos):
    from .muebles_juveniles import validar as validar_juveniles

    validar_juveniles(datos)
    for clave, valor in tipos.opciones(datos["furniture_type"]).items():
        datos.setdefault(clave, valor)
    for clave in ("asiento_altura", "lavabo_altura", "diametro_barra", "inclinacion"):
        if clave not in datos:
            continue
        valor = datos[clave]
        if (
            isinstance(valor, bool)
            or not isinstance(valor, (int, float))
            or not math.isfinite(valor)
        ):
            raise ValueError("Parámetro de accesibilidad no finito: " + clave)
        if clave != "inclinacion" and valor <= TOLERANCIA:
            raise ValueError("El parámetro debe ser positivo: " + clave)
    if datos.get("lado", "izquierda") not in ("izquierda", "derecha"):
        raise ValueError("El lado debe ser izquierda o derecha")
    escalas = datos.get("detalle_escala", (1, 1, 1))
    alto_local = datos["height"] / escalas[2]
    if "asiento_altura" in datos and datos["asiento_altura"] >= alto_local:
        raise ValueError(
            "El asiento debe quedar por debajo de la coronación del objeto"
        )
    if "lavabo_altura" in datos and datos["lavabo_altura"] >= alto_local:
        raise ValueError("El borde del lavabo debe dejar altura para la grifería")
    if "inclinacion" in datos and not 0 <= datos["inclinacion"] <= 20:
        raise ValueError("La inclinación del espejo debe estar entre 0 y 20 grados")
    if "diametro_barra" in datos and datos["diametro_barra"] >= min(
        datos["width"] / escalas[0], datos["depth"] / escalas[1]
    ):
        raise ValueError("El diámetro no cabe en la envolvente del asidero")


def ovalo(x, y, ancho, fondo):
    return [
        (
            x + ancho * (1 + math.cos(i * math.tau / 12)) / 2,
            y + fondo * (1 + math.sin(i * math.tau / 12)) / 2,
        )
        for i in range(12)
    ]


def inodoro(diseno):
    from .muebles_catalogo import geometria as geometria_catalogo
    from .muebles_modelo import desde_piezas

    datos = {
        **diseno.datos,
        "furniture_type": "inodoro",
        "detalle_escala": [1, 1, 1],
        "punto_insercion": "inferior_izquierda",
        "position": (0, 0),
        "base": 0,
        "rotation": 0,
        "mirrored": False,
    }
    piezas = geometria_catalogo(datos)["piezas"]
    asiento = None
    cota_asiento = diseno.datos["asiento_altura"]
    espesor_asiento = min(0.025, cota_asiento * 0.05)
    for pieza in piezas:
        if pieza["nombre"] == "Taza":
            pieza["z1"] = cota_asiento - espesor_asiento - 0.0005
            asiento = {
                **pieza,
                "nombre": "Asiento del inodoro",
                "z0": cota_asiento - espesor_asiento,
                "z1": cota_asiento,
                "material": "Plástico",
            }
    if any(p["z1"] <= p["z0"] for p in piezas):
        raise ValueError("El asiento no cabe sobre el pie del inodoro")
    caras, volumen, _ = desde_piezas(datos, piezas)
    diseno.agregar("Inodoro con asiento y respaldo", caras, volumen, "Cerámica")
    caras, volumen, _ = desde_piezas(datos, [asiento])
    diseno.agregar("Asiento anular del inodoro", caras, volumen, "Plástico")
    fondo = diseno.datos["depth"]
    diseno.caja(
        "Pulsador de gran superficie",
        0.35,
        0.74 - 0.008 / fondo,
        0.65,
        0.74 - 0.0005 / fondo,
        0.82,
        0.92,
        ver=False,
    )


def lavabo(diseno):
    from .muebles_modelo import desde_piezas

    datos = diseno.datos
    ancho, fondo, alto = datos["width"], datos["depth"], datos["height"]
    borde = datos["lavabo_altura"]
    espesor = min(0.10, borde * 0.12)
    perfil = [(0, 0), (ancho, 0), (ancho, fondo), (0, fondo)]
    hueco = ovalo(ancho * 0.10, fondo * 0.08, ancho * 0.80, fondo * 0.65)
    piezas = [
        {
            "nombre": "Fondo del vaso",
            "perfil": perfil,
            "huecos": [],
            "z0": borde - espesor,
            "z1": borde - espesor * 0.80,
            "material": "Cerámica",
        },
        {
            "nombre": "Vaso y borde",
            "perfil": perfil,
            "huecos": [hueco],
            "z0": borde - espesor * 0.80,
            "z1": borde,
            "material": "Cerámica",
        },
    ]
    locales = {**datos, "position": (0, 0), "rotation": 0, "mirrored": False, "base": 0}
    caras, volumen, _ = desde_piezas(locales, piezas)
    diseno.agregar("Lavabo suspendido sin pedestal", caras, volumen, "Cerámica")
    junta = 0.0005
    inferior = (borde + junta) / alto
    diseno.caja("Grifería monomando", 0.46, 0.83, 0.54, 0.94, inferior, 0.96)
    diseno.caja("Caño de grifería", 0.46, 0.64, 0.54, 0.83 - junta / fondo, 0.91, 0.94)
    diseno.caja("Palanca alargada", 0.47, 0.55, 0.53, 0.94, 0.98, 1)
    diseno.tubo(
        "Articulación de la palanca gerontológica",
        (ancho / 2, fondo * 0.89, alto * 0.96 + junta),
        (ancho / 2, fondo * 0.89, alto * 0.98 - junta),
        min(0.012, ancho * 0.03),
        ver=False,
    )


def barra(diseno):
    datos = diseno.datos
    ancho, fondo, alto = (datos[c] for c in ("width", "depth", "height"))
    diametro = datos["diametro_barra"]
    radio = diametro / 2
    cota = alto - radio
    eje_y = fondo - min(0.05, fondo - diametro) - radio
    if datos["furniture_type"] == "barra_abatible":
        centro = ancho * (0.65 if datos["lado"] == "izquierda" else 0.35)
        diseno.tubo(
            "Barra abatible de agarre",
            (centro, 0, cota),
            (centro, fondo, cota),
            diametro,
        )
        cota_inferior = cota - diametro * 2.5
        diseno.tubo(
            "Retorno de barra abatible",
            (centro, 0, cota_inferior),
            (centro, fondo, cota_inferior),
            diametro,
            ver=False,
        )
        diseno.tubo(
            "Cierre frontal de barra abatible",
            (centro, radio, cota_inferior + radio + 0.0005),
            (centro, radio, cota - radio - 0.0005),
            diametro,
            ver=False,
        )
        # La ménsula deja la junta del herraje y no solapa el volumen del tubo.
        izquierda = datos["lado"] == "izquierda"
        x0, x1 = (0, 0.15) if izquierda else (0.85, 1)
        diseno.caja(
            "Ménsula de articulación",
            x0,
            0.80,
            x1,
            1,
            (cota_inferior - radio) / alto,
            1,
        )
        inicio = 0.15 * ancho + 0.0005 if izquierda else centro + radio + 0.0005
        final = centro - radio - 0.0005 if izquierda else 0.85 * ancho - 0.0005
        if final > inicio:
            diseno.tubo(
                "Eje de articulación",
                (inicio, fondo * 0.9, cota),
                (final, fondo * 0.9, cota),
                min(diametro * 0.4, 0.012),
                ver=False,
            )
    elif datos["furniture_type"] == "asidero_vertical":
        diseno.tubo(
            "Asidero vertical",
            (ancho / 2, eje_y, max(0.1, alto - 0.6)),
            (ancho / 2, eje_y, alto),
            diametro,
        )
        for z in (alto - 0.58, alto - 0.06):
            diseno.caja(
                "Soporte del asidero",
                0.2,
                0.85,
                0.8,
                1,
                (z - radio) / alto,
                (z + radio) / alto,
                ver=False,
            )
    else:
        diseno.tubo(
            "Barra horizontal", (0, eje_y, cota), (ancho, eje_y, cota), diametro
        )
        for x in (0.05, 0.90):
            diseno.caja(
                "Anclaje mural", x, 0.85, x + 0.05, 1, (alto - diametro * 1.5) / alto, 1
            )
            if fondo * 0.85 > eje_y + radio + 0.001:
                diseno.tubo(
                    "Separador de anclaje",
                    ((x + 0.025) * ancho, eje_y + radio + 0.0005, cota),
                    ((x + 0.025) * ancho, fondo * 0.85 - 0.0005, cota),
                    min(diametro * 0.4, 0.012),
                    ver=False,
                )
        if datos["furniture_type"] == "barra_u":
            z = alto - diametro * 3
            diseno.tubo(
                "Retorno de asidero",
                (diametro, eje_y, z),
                (ancho - diametro, eje_y, z),
                diametro,
                ver=False,
            )
            diseno.tubo(
                "Cierre del asidero en U",
                (ancho - diametro, eje_y, z + radio + 0.0005),
                (ancho - diametro, eje_y, cota - radio - 0.0005),
                diametro,
                ver=False,
            )


def espejo(diseno):
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    inferior = min(0.9, alto * 0.6)
    vuelo = (alto - inferior) * math.tan(math.radians(diseno.datos["inclinacion"]))
    espesor = min(0.006, fondo / 4)
    if vuelo + espesor > fondo + TOLERANCIA:
        raise ValueError("La inclinación del espejo no cabe en el fondo elegido")
    # Un cizallamiento de la lámina mantiene sus caras planas y su volumen real.
    caras, volumen = solids.prism_solid(
        [(0, 0), (ancho, 0), (ancho, espesor), (0, espesor)], inferior, alto - inferior
    )
    inclinadas = [
        (
            [
                (x, y + fondo - espesor - vuelo * (z - inferior) / (alto - inferior), z)
                for x, y, z in exterior
            ],
            [],
        )
        for exterior, _ in caras
    ]
    diseno.agregar("Espejo orientable", inclinadas, volumen, "Vidrio")


def ducha(diseno):
    from .muebles_detalle3d import Diseno as DisenoAfin, solido_detallado

    datos = diseno.datos
    ancho, fondo, alto = (datos[c] for c in ("width", "depth", "height"))
    locales = {
        **datos,
        "punto_insercion": "inferior_izquierda",
        "position": (0, 0),
        "base": 0,
        "rotation": 0,
        "mirrored": False,
    }
    afin = DisenoAfin(locales)
    exterior = [(0, 0), (1, 0), (1, 1), (0, 1)]
    interior = [(0.46, 0.46), (0.54, 0.46), (0.54, 0.54), (0.46, 0.54)]
    caida = min(0.02 * min(ancho, fondo) * 0.46, alto * 0.4)
    for i in range(4):
        siguiente = (i + 1) % 4
        afin.perfil(
            "Pendiente enrasada",
            [exterior[i], exterior[siguiente], interior[siguiente], interior[i]],
            -1,
            0,
            "Cerámica",
            [0, 0, -caida / alto, -caida / alto],
        )
    # La rejilla no sobresale de la superficie contigua. Los huecos se acotan
    # en metros, en lugar de agrandarlos con la anchura del plato.
    espesor = min(0.004, alto * 0.10)
    afin.caja(
        "Fondo del sumidero",
        0.46,
        0.46,
        0.54,
        0.54,
        -1,
        (-caida - espesor) / alto,
        "Cerámica",
    )
    longitud = fondo * 0.08
    cantidad = max(3, math.ceil(longitud / 0.015))
    paso = longitud / cantidad
    ancho_barra = paso * 0.45
    for i in range(cantidad):
        y = 0.46 + (i * paso + paso * 0.10) / fondo
        afin.caja(
            "Rejilla enrasada",
            0.46,
            y,
            0.54,
            y + ancho_barra / fondo,
            (-caida - espesor + 0.0005) / alto,
            -caida / alto,
        )
    caras, volumen, _ = solido_detallado(locales, afin.piezas)
    diseno.agregar("Plato enrasado con sumidero", caras, volumen, "Cerámica")


def griferia_ducha(diseno):
    """Monomando de palanca y ducha de mano; montaje representado, no instalación calculada."""
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    diseno.caja("Placa mural de grifería", 0.30, 0.90, 0.70, 1, 0.48, 0.58, ver=False)
    diseno.caja("Mezclador de ducha", 0, 0.20, 1, 0.50, 0.48, 0.50)
    diseno.caja("Palanca gerontológica de ducha", 0.45, 0, 0.55, 0.60, 0.52, 0.54)
    diseno.tubo(
        "Articulación del monomando",
        (ancho / 2, fondo * 0.35, alto * 0.50 + 0.0005),
        (ancho / 2, fondo * 0.35, alto * 0.52 - 0.0005),
        0.012,
        ver=False,
    )
    diseno.tubo(
        "Conexión al conducto",
        (ancho / 2, fondo * 0.50 + 0.0005, alto * 0.49),
        (ancho / 2, fondo * 0.80, alto * 0.60 - 0.0005),
        0.010,
        ver=False,
    )
    diseno.tubo(
        "Conducto hacia el rociador",
        (ancho / 2, fondo * 0.80, alto * 0.60 + 0.0005),
        (ancho / 2, fondo * 0.80, alto * 0.96 - 0.0065),
        0.012,
        ver=False,
    )
    diseno.caja("Ducha de mano", 0.35, 0.10, 0.65, 0.30, 0.94, 1)
    diseno.tubo(
        "Soporte del rociador",
        (ancho / 2, fondo * 0.30 + 0.0005, alto * 0.96),
        (ancho / 2, fondo * 0.80, alto * 0.96),
        0.012,
        ver=False,
    )


def asiento(diseno):
    datos = diseno.datos
    alto = datos["height"]
    cota = datos["asiento_altura"] / alto
    diseno.caja("Asiento abatible", 0, 0, 1, 1, cota - 0.035 / alto, cota, "Madera")
    diseno.caja("Respaldo", 0.25, 0.92, 0.75, 1, cota + 0.0005 / alto, 1, "Madera")
    diseno.caja(
        "Articulación del asiento",
        0.35,
        0.92,
        0.65,
        1,
        cota - 0.09 / alto,
        cota - 0.04 / alto,
    )


def asistencia(diseno):
    ancho, fondo, alto = (diseno.datos[c] for c in ("width", "depth", "height"))
    diseno.caja("Pulsador de asistencia", 0, 0.4, 1, 1, 0.88, 1)
    diseno.tubo(
        "Cordón de llamada",
        (ancho / 2, fondo / 2, 0.105),
        (ancho / 2, fondo / 2, alto * 0.87),
        0.003,
        ver=False,
    )
    diseno.caja("Tirador inferior", 0.2, 0, 0.8, 0.4, 0.08, 0.10)


def geometria(datos):
    tipo = datos["furniture_type"]
    if tipo in tipos.SOLO_2D:
        from .muebles_trazos import Trazador, auxiliares
        from .muebles_tipos import ANCLAJES

        t = Trazador()
        if tipo == "area_inodoro_referencia":
            auxiliares(t, "inodoro_accesible")
        else:
            t.caja(0, 0, 1, 1)
            t.linea([(0, 0), (1, 1)])
        ax, ay = ANCLAJES[datos["punto_insercion"]]
        for trazo in t.trazos:
            trazo["points"] = [
                ((x - ax) * datos["width"], (y - ay) * datos["depth"])
                for x, y in trazo["points"]
            ]
        return {"planta": t.trazos, "piezas": []}
    diseno = Diseno(datos)
    constructores = {
        "inodoro_accesible": inodoro,
        "lavabo_accesible": lavabo,
        "barra_abatible": barra,
        "barra_fija": barra,
        "barra_u": barra,
        "asidero_vertical": barra,
        "espejo_inclinable": espejo,
        "ducha_accesible": ducha,
        "griferia_ducha_accesible": griferia_ducha,
        "asiento_abatible": asiento,
        "pulsador_asistencia": asistencia,
    }
    if tipo == "senal_accesibilidad":
        diseno.caja(
            "Placa de señalización",
            0,
            0,
            1,
            1,
            1 - datos["width"] / datos["height"],
            1,
            "Metal",
        )
    else:
        constructores[tipo](diseno)
    resultado = diseno.terminar()
    resultado["planta"].extend(
        {
            "points": reserva["points"],
            "closed": True,
            "auxiliar": True,
            "reserva": reserva["nombre"],
        }
        for reserva in zonas_reserva(datos)
    )
    if sum(len(t["points"]) for t in resultado["planta"]) > 80:
        raise ValueError("El símbolo y sus reservas superan 80 vértices")
    return resultado


def zonas_reserva(datos):
    """Rectángulos locales de la norma extremeña, nunca volúmenes del aparato."""
    from .muebles_tipos import ANCLAJES

    ancho, fondo = datos["width"], datos["depth"]
    tipo = datos["furniture_type"]
    zonas = []
    if tipo == "inodoro_accesible":
        zonas = [
            ("Transferencia izquierda", -0.8, -1.25, 0, -0.05),
            ("Transferencia derecha", ancho, -1.25, ancho + 0.8, -0.05),
        ]
    elif tipo == "lavabo_accesible":
        centro = ancho / 2
        zonas = [
            (
                "Aproximación frontal al lavabo",
                centro - 0.4,
                -fondo - 1.2,
                centro + 0.4,
                -fondo,
            )
        ]
    elif tipo in ("ducha_accesible", "asiento_abatible"):
        if datos.get("lado", "izquierda") == "izquierda":
            zonas = [("Transferencia lateral", -0.8, -1.2, 0, 0)]
        else:
            zonas = [("Transferencia lateral", ancho, -1.2, ancho + 0.8, 0)]
    ax, ay = ANCLAJES[datos["punto_insercion"]]
    # Las coordenadas de las zonas usan aquí la esquina posterior izquierda;
    # se trasladan cuando el usuario escoge otra esquina del mismo objeto.
    dx, dy = -ax * ancho, (1 - ay) * fondo
    return [
        {
            "nombre": nombre,
            "points": [
                (x0 + dx, y0 + dy),
                (x1 + dx, y0 + dy),
                (x1 + dx, y1 + dy),
                (x0 + dx, y1 + dy),
            ],
        }
        for nombre, x0, y0, x1, y1 in zonas
    ]
