# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: catálogo y trazos locales de mobiliario 2D desde una definición paramétrica.
"""Medidas en metros; origen en la esquina del suelo elegida para insertar.

Por defecto se usa la esquina posterior izquierda. El ancho sigue X local y el fondo Y local. En la mesa de comedor las medidas
incluyen las sillas: la huella declarada nunca oculta un vuelo del símbolo.
Los perfiles y piezas físicas comparten definición, sin depender del anfitrión.
"""

import math

from .geom.soldadura import TOLERANCIA
from .muebles_tipos import NUEVOS, SOLO_2D, ANCLAJES, ANCLAJE_PREDETERMINADO


# Tipo, nombre, familia, ancho, fondo, alto físico, clase declarada y pieza húmeda.
CATALOGO = (
    (
        "cama_individual",
        "Cama individual",
        "Dormitorio",
        0.9,
        2.0,
        0.9,
        "IfcFurniture",
        False,
    ),
    ("cama_doble", "Cama doble", "Dormitorio", 1.5, 2.0, 0.9, "IfcFurniture", False),
    ("mesita", "Mesita", "Dormitorio", 0.45, 0.4, 0.5, "IfcFurniture", False),
    (
        "armario_exento",
        "Armario exento",
        "Dormitorio",
        1.6,
        0.6,
        2.2,
        "IfcFurniture",
        False,
    ),
    (
        "sofa_2",
        "Sofá de 2 plazas",
        "Salón-comedor",
        1.7,
        0.85,
        0.85,
        "IfcFurniture",
        False,
    ),
    (
        "sofa_3",
        "Sofá de 3 plazas",
        "Salón-comedor",
        2.2,
        0.9,
        0.85,
        "IfcFurniture",
        False,
    ),
    ("sillon", "Sillón", "Salón-comedor", 0.8, 0.8, 0.85, "IfcFurniture", False),
    (
        "mesa_centro",
        "Mesa de centro",
        "Salón-comedor",
        1.1,
        0.6,
        0.4,
        "IfcFurniture",
        False,
    ),
    (
        "mesa_comedor",
        "Mesa de comedor con sillas",
        "Salón-comedor",
        2.1,
        1.6,
        0.75,
        "IfcFurniture",
        False,
    ),
    (
        "mueble_tv",
        "Mueble de TV",
        "Salón-comedor",
        1.5,
        0.4,
        0.55,
        "IfcFurniture",
        False,
    ),
    (
        "encimera_recta",
        "Encimera recta",
        "Cocina",
        2.4,
        0.6,
        0.9,
        "IfcSystemFurnitureElement",
        True,
    ),
    (
        "encimera_l",
        "Encimera en L",
        "Cocina",
        2.4,
        1.8,
        0.9,
        "IfcSystemFurnitureElement",
        True,
    ),
    ("fregadero", "Fregadero", "Cocina", 0.8, 0.6, 0.9, "IfcSanitaryTerminal", True),
    (
        "placa",
        "Placa de cocción",
        "Cocina",
        0.6,
        0.6,
        0.06,
        "IfcElectricAppliance",
        True,
    ),
    ("horno", "Horno", "Cocina", 0.6, 0.6, 0.6, "IfcElectricAppliance", True),
    (
        "frigorifico",
        "Frigorífico",
        "Cocina",
        0.6,
        0.65,
        1.85,
        "IfcElectricAppliance",
        True,
    ),
    (
        "lavavajillas",
        "Lavavajillas",
        "Cocina",
        0.6,
        0.6,
        0.85,
        "IfcElectricAppliance",
        True,
    ),
    ("inodoro", "Inodoro", "Baño/aseo", 0.4, 0.7, 0.4, "IfcSanitaryTerminal", True),
    ("lavabo", "Lavabo", "Baño/aseo", 0.6, 0.5, 0.85, "IfcSanitaryTerminal", True),
    ("bide", "Bidé", "Baño/aseo", 0.38, 0.58, 0.4, "IfcSanitaryTerminal", True),
    (
        "ducha",
        "Plato de ducha",
        "Baño/aseo",
        0.9,
        0.9,
        0.06,
        "IfcSanitaryTerminal",
        True,
    ),
    ("banera", "Bañera", "Baño/aseo", 0.75, 1.7, 0.55, "IfcSanitaryTerminal", True),
    ("escritorio", "Escritorio", "Garaje/otros", 1.2, 0.7, 0.75, "IfcFurniture", False),
    ("estanteria", "Estantería", "Garaje/otros", 1.0, 0.35, 1.8, "IfcFurniture", False),
    (
        "electrodomestico",
        "Electrodoméstico genérico",
        "Garaje/otros",
        0.6,
        0.6,
        0.85,
        "IfcElectricAppliance",
        False,
    ),
    ("silla", "Silla", "Salón-comedor", 0.45, 0.5, 0.85, "IfcFurniture", False),
)


CATALOGO += NUEVOS


from .muebles_r52_tipos import (
    NUEVOS as R52_NUEVOS,
    SUSTITUTOS,
    opciones as opciones_r52,
)

from .muebles_juveniles import NUEVOS as JUVENILES

CATALOGO = (
    tuple(SUSTITUTOS.get(fila[0], fila) for fila in CATALOGO) + R52_NUEVOS + JUVENILES
)
SOLO_2D = (SOLO_2D - set(SUSTITUTOS)) | {fila[0] for fila in R52_NUEVOS if fila[5] == 0}


def tipos():
    """Identificadores estables del catálogo; nunca dependen de las dimensiones."""
    return tuple(fila[0] for fila in CATALOGO)


def definicion(tipo):
    """Nueva definición editable; la tabla del catálogo no se comparte por referencia."""
    fila = next((fila for fila in CATALOGO if fila[0] == tipo), None)
    if fila is None:
        raise ValueError("Tipo de mobiliario desconocido")
    claves = (
        "furniture_type",
        "name",
        "family",
        "width",
        "depth",
        "height",
        "ifc_class",
        "is_wet_fixture",
    )
    datos = {
        **dict(zip(claves, fila)),
        "rotation": 0.0,
        "base": 0.0,
        "solo_2d": tipo in SOLO_2D,
        "version_simbolo": 2,
        "detalle_escala": [1.0, 1.0, 1.0],
        "punto_insercion": ANCLAJE_PREDETERMINADO,
    }
    if datos["solo_2d"]:
        datos["height"] = 0.0
    datos.update(opciones_r52(tipo))
    return datos


def validar(datos):
    """Valida magnitudes y obtiene clasificación del tipo, no de texto introducido."""
    salida = {
        **datos,
        **{
            clave: valor
            for clave, valor in definicion(datos.get("furniture_type")).items()
            if clave
            in (
                "name",
                "family",
                "ifc_class",
                "is_wet_fixture",
                "solo_2d",
                "version_simbolo",
                "ifc_predefined_type",
                "ifc_object_type",
            )
        },
    }
    for clave in ("width", "depth", "height", "rotation", "base"):
        valor = salida.get(clave)
        try:
            numero = float(valor)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("Medida de mobiliario no válida: " + clave) from None
        if isinstance(valor, bool) or not math.isfinite(numero):
            raise ValueError("Medida de mobiliario no finita: " + clave)
        if (
            clave in ("width", "depth", "height")
            and not (clave == "height" and salida["solo_2d"])
            and numero <= TOLERANCIA
        ):
            raise ValueError("Ancho, fondo y alto deben ser mayores que la tolerancia")
        salida[clave] = numero
    salida.setdefault("punto_insercion", ANCLAJE_PREDETERMINADO)
    if salida["punto_insercion"] not in ANCLAJES:
        raise ValueError("Punto de inserción desconocido")
    if salida["solo_2d"] and salida["height"] != 0:
        raise ValueError("Una ayuda solo 2D debe tener alto cero")
    if salida["furniture_type"] in (
        "mesa_redonda",
        "giro_150",
        "giro_120",
        "arbol",
        "arbusto",
        "macetero",
    ):
        if abs(salida["width"] - salida["depth"]) > TOLERANCIA:
            raise ValueError("La pieza circular requiere ancho y fondo iguales")
    for clave, minimo, maximo in (("chairs", 4, 10),):
        if clave in salida:
            cantidad = salida[clave]
            if type(cantidad) is not int or not minimo <= cantidad <= maximo:
                raise ValueError("Número de componentes no válido: " + clave)
    if (
        salida["furniture_type"] == "mesa_comedor"
        and "chairs" in salida
        and salida["chairs"] % 2
    ):
        raise ValueError("Las sillas laterales se distribuyen por parejas")
    factores = salida.get("detalle_escala", [1.0, 1.0, 1.0])
    if not isinstance(factores, (tuple, list)) or len(factores) != 3:
        raise ValueError("Escala de detalle no válida")
    if any(
        type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in factores
    ):
        raise ValueError("Escala de detalle no válida")
    salida["detalle_escala"] = [float(v) for v in factores]
    from .muebles_frentes import MAX_MODULOS, TIPOS, cantidad, lateral

    validar_modulos(salida)
    if "side_modules" in salida and (
        type(salida["side_modules"]) is not int or not 1 <= salida["side_modules"] <= MAX_MODULOS
    ):
        raise ValueError("Número de módulos laterales no válido")
    if salida["furniture_type"] in TIPOS:
        salida.setdefault("modules", cantidad(salida))
    if salida["furniture_type"] == "encimera_l":
        salida.setdefault("side_modules", lateral(salida))
    from .muebles_accesibles import validar_opciones

    validar_opciones(salida)
    return salida


def sillas_mesa(datos):
    """Dos cabeceras y parejas laterales; el largo incluye el espacio de las sillas."""
    if datos["furniture_type"] in ("mesa_redonda", "mesa_ovalada"):
        return datos.get("chairs", max(4, min(10, math.floor(datos["width"] * 3))))
    return datos.get(
        "chairs", 2 + 2 * max(1, min(4, math.floor((datos["width"] - 0.7) / 0.55)))
    )


def limites_modulos(tipo):
    """Capacidad física compartida por ficha, línea y validadores."""
    from .muebles_frentes import MAX_MODULOS, TIPOS
    from .muebles_tipos import LIMITES_MODULOS

    if tipo in TIPOS:
        return 1, MAX_MODULOS
    return LIMITES_MODULOS.get(tipo)


def validar_modulos(datos):
    if 'modules' not in datos:
        return
    minimo, maximo = limites_modulos(datos['furniture_type']) or (1, 24)
    cantidad = datos['modules']
    if type(cantidad) is not int or not minimo <= cantidad <= maximo:
        raise ValueError(f'El número de módulos debe estar entre {minimo} y {maximo}')


def modulos_encimera(datos):
    """La cantidad elegida al insertar se conserva al escalar con una orden CAD."""
    from .muebles_frentes import TIPOS, cantidad

    if datos['furniture_type'] in TIPOS:
        return cantidad(datos)
    if 'modules' in datos:
        return datos['modules']
    minimo, maximo = limites_modulos(datos['furniture_type']) or (1, 12)
    return max(minimo, min(maximo, math.ceil(datos['width'] / 0.6)))


def simbolo(datos):
    """La planta comparte sus medidas físicas y la escala nativa del mismo objeto."""
    return geometria(datos)["planta"]


def geometria(datos):
    """La edición de medidas conserva herrajes; ESCALA transforma el objeto completo."""
    from .muebles_trazos import geometria as construir

    datos = validar(datos)
    if datos["furniture_type"] in ("mesa_comedor", "mesa_redonda", "mesa_ovalada"):
        datos.setdefault("chairs", sillas_mesa(datos))
    sx, sy, sz = datos["detalle_escala"]
    locales = {
        **datos,
        "width": datos["width"] / sx,
        "depth": datos["depth"] / sy,
        "height": datos["height"] / sz,
    }
    modelo = construir(locales)
    for trazo in modelo["planta"]:
        trazo["points"] = [(x * sx, y * sy) for x, y in trazo["points"]]
    for pieza in modelo["piezas"]:
        pieza["perfil"] = [(x * sx, y * sy) for x, y in pieza["perfil"]]
        pieza["huecos"] = [[(x * sx, y * sy) for x, y in h] for h in pieza["huecos"]]
        pieza["z0"] *= sz
        pieza["z1"] *= sz
        if "caras_locales" in pieza:
            pieza["caras_locales"] = [
                (
                    [(x * sx, y * sy, z * sz) for x, y, z in exterior],
                    [
                        [(x * sx, y * sy, z * sz) for x, y, z in hueco]
                        for hueco in huecos
                    ],
                )
                for exterior, huecos in pieza["caras_locales"]
            ]
            pieza["volumen_local"] *= sx * sy * sz
        if "cotas_superiores" in pieza:
            pieza["cotas_superiores"] = [z * sz for z in pieza["cotas_superiores"]]
    return modelo


def contorno(datos):
    """Huella real, trasladada al mismo anclaje que usa el bloque CAD."""
    from .muebles_tipos import EN_L

    datos = validar(datos)
    if datos["furniture_type"] in EN_L:
        return simbolo(datos)[0]["points"]
    ancla_x, ancla_y = ANCLAJES[datos["punto_insercion"]]
    return [
        ((x - ancla_x) * datos["width"], (y - ancla_y) * datos["depth"])
        for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))
    ]
