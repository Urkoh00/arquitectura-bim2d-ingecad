# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: catálogo y trazos locales de mobiliario 2D desde una definición paramétrica.
"""Medidas en metros; origen en la esquina inferior izquierda de la huella.

El ancho sigue X local y el fondo Y local. En la mesa de comedor las medidas
incluyen las sillas: la huella declarada nunca oculta un vuelo del símbolo.
No hay sólidos ni dependencias del anfitrión en esta definición.
"""
import math

from .geom.soldadura import TOLERANCIA


# Tipo, nombre, familia, ancho, fondo, alto reservado, clase IFC y pieza húmeda.
CATALOGO = (
    ('cama_individual', 'Cama individual', 'Dormitorio', 0.9, 2.0, 0.5, 'IfcFurniture', False),
    ('cama_doble', 'Cama doble', 'Dormitorio', 1.5, 2.0, 0.5, 'IfcFurniture', False),
    ('mesita', 'Mesita', 'Dormitorio', 0.45, 0.4, 0.5, 'IfcFurniture', False),
    ('armario_exento', 'Armario exento', 'Dormitorio', 1.6, 0.6, 2.2, 'IfcFurniture', False),
    ('sofa_2', 'Sofá de 2 plazas', 'Salón-comedor', 1.7, 0.85, 0.85, 'IfcFurniture', False),
    ('sofa_3', 'Sofá de 3 plazas', 'Salón-comedor', 2.2, 0.9, 0.85, 'IfcFurniture', False),
    ('sillon', 'Sillón', 'Salón-comedor', 0.8, 0.8, 0.85, 'IfcFurniture', False),
    ('mesa_centro', 'Mesa de centro', 'Salón-comedor', 1.1, 0.6, 0.4, 'IfcFurniture', False),
    ('mesa_comedor', 'Mesa de comedor con sillas', 'Salón-comedor', 2.1, 1.6, 0.75, 'IfcFurniture', False),
    ('mueble_tv', 'Mueble de TV', 'Salón-comedor', 1.5, 0.4, 0.55, 'IfcFurniture', False),
    ('encimera_recta', 'Encimera recta', 'Cocina', 2.4, 0.6, 0.9, 'IfcSystemFurnitureElement', True),
    ('encimera_l', 'Encimera en L', 'Cocina', 2.4, 1.8, 0.9, 'IfcSystemFurnitureElement', True),
    ('fregadero', 'Fregadero', 'Cocina', 0.8, 0.6, 0.9, 'IfcSanitaryTerminal', True),
    ('placa', 'Placa de cocción', 'Cocina', 0.6, 0.6, 0.9, 'IfcElectricAppliance', True),
    ('horno', 'Horno', 'Cocina', 0.6, 0.6, 0.6, 'IfcElectricAppliance', True),
    ('frigorifico', 'Frigorífico', 'Cocina', 0.6, 0.65, 1.85, 'IfcElectricAppliance', True),
    ('lavavajillas', 'Lavavajillas', 'Cocina', 0.6, 0.6, 0.85, 'IfcElectricAppliance', True),
    ('inodoro', 'Inodoro', 'Baño/aseo', 0.4, 0.7, 0.4, 'IfcSanitaryTerminal', True),
    ('lavabo', 'Lavabo', 'Baño/aseo', 0.6, 0.5, 0.85, 'IfcSanitaryTerminal', True),
    ('bide', 'Bidé', 'Baño/aseo', 0.38, 0.58, 0.4, 'IfcSanitaryTerminal', True),
    ('ducha', 'Plato de ducha', 'Baño/aseo', 0.9, 0.9, 0.06, 'IfcSanitaryTerminal', True),
    ('banera', 'Bañera', 'Baño/aseo', 0.75, 1.7, 0.55, 'IfcSanitaryTerminal', True),
    ('coche', 'Coche', 'Garaje/otros', 1.8, 4.5, 1.5, 'IfcBuildingElementProxy', False),
    ('escritorio', 'Escritorio', 'Garaje/otros', 1.2, 0.7, 0.75, 'IfcFurniture', False),
    ('estanteria', 'Estantería', 'Garaje/otros', 1.0, 0.35, 1.8, 'IfcFurniture', False),
    ('electrodomestico', 'Electrodoméstico genérico', 'Garaje/otros', 0.6, 0.6, 0.85, 'IfcElectricAppliance', False),
    ('silla', 'Silla', 'Salón-comedor', 0.45, 0.5, 0.85, 'IfcFurniture', False),
)


def tipos():
    """Identificadores estables del catálogo; nunca dependen de las dimensiones."""
    return tuple(fila[0] for fila in CATALOGO)


def definicion(tipo):
    """Nueva definición editable; la tabla del catálogo no se comparte por referencia."""
    fila = next((fila for fila in CATALOGO if fila[0] == tipo), None)
    if fila is None:
        raise ValueError('Tipo de mobiliario desconocido')
    claves = ('furniture_type', 'name', 'family', 'width', 'depth', 'height',
              'ifc_class', 'is_wet_fixture')
    return {**dict(zip(claves, fila)), 'rotation': 0.0, 'base': 0.0}


def validar(datos):
    """Valida magnitudes y obtiene clasificación del tipo, no de texto introducido."""
    salida = {**datos, **{clave: valor for clave, valor in definicion(
        datos.get('furniture_type')).items() if clave in (
            'name', 'family', 'ifc_class', 'is_wet_fixture')}}
    for clave in ('width', 'depth', 'height', 'rotation', 'base'):
        valor = salida.get(clave)
        try:
            numero = float(valor)
        except (TypeError, ValueError, OverflowError):
            raise ValueError('Medida de mobiliario no válida: ' + clave) from None
        if isinstance(valor, bool) or not math.isfinite(numero):
            raise ValueError('Medida de mobiliario no finita: ' + clave)
        if clave in ('width', 'depth', 'height') and numero <= TOLERANCIA:
            raise ValueError('Ancho, fondo y alto deben ser mayores que la tolerancia')
        salida[clave] = numero
    for clave, minimo, maximo in (('chairs', 4, 26), ('modules', 1, 24)):
        if clave in salida:
            cantidad = salida[clave]
            if type(cantidad) is not int or not minimo <= cantidad <= maximo:
                raise ValueError('Número de componentes no válido: ' + clave)
    if 'chairs' in salida and salida['chairs'] % 2:
        raise ValueError('Las sillas laterales se distribuyen por parejas')
    return salida


def sillas_mesa(datos):
    """Dos cabeceras y parejas laterales; el largo incluye el espacio de las sillas."""
    return datos.get('chairs', 2 + 2 * max(1, min(12, math.floor((datos['width'] - 0.7) / 0.55))))


def modulos_encimera(datos):
    """La cantidad elegida al insertar se conserva al escalar con una orden CAD."""
    return datos.get('modules', max(1, min(24, math.ceil(datos['width'] / 0.6))))


def simbolo(datos):
    """Trazos locales de la misma definición que persiste en la pieza.

    Cada trazo es una polilínea abierta o cerrada. Las elipses están facetadas
    de forma estable para que la escala nativa, incluso desigual, sea exacta
    sobre el dibujo almacenado y no requiera un editor geométrico alternativo.
    """
    datos = validar(datos)
    tipo = datos['furniture_type']
    trazos = []

    def linea(puntos, cerrado=False):
        trazos.append({'points': [(x * datos['width'], y * datos['depth'])
                                  for x, y in puntos], 'closed': cerrado})

    def caja(x, y, ancho, fondo):
        linea([(x, y), (x + ancho, y), (x + ancho, y + fondo), (x, y + fondo)], True)

    def ovalo(x, y, ancho, fondo):
        # Dieciséis vértices bastan para reconocer el detalle en una planta.
        # No se tesela por tamaño ni se cargan curvas densas en cada referencia.
        lados = 16
        linea([(x + ancho * (1 + math.cos(i * math.tau / lados)) / 2,
                y + fondo * (1 + math.sin(i * math.tau / lados)) / 2)
               for i in range(lados)], True)

    if tipo.startswith('cama_'):
        caja(0, 0, 1, 1)
        caja(0.02, 0.92, 0.96, 0.08)
        cantidad = 2 if tipo == 'cama_doble' else 1
        for i in range(cantidad):
            caja((i + 0.1) / cantidad, 0.76, 0.8 / cantidad, 0.13)
        linea([(0.04, 0.7), (0.96, 0.7)])
        linea([(0.04, 0.1), (0.96, 0.1), (0.96, 0.7)])
    elif tipo in ('sofa_2', 'sofa_3', 'sillon', 'silla'):
        caja(0, 0, 1, 1)
        caja(0, 0.8, 1, 0.2)
        caja(0, 0, 0.12, 0.8)
        caja(0.88, 0, 0.12, 0.8)
        plazas = {'sofa_2': 2, 'sofa_3': 3}.get(tipo, 1)
        for i in range(plazas):
            caja(0.14 + i * 0.74 / plazas, 0.05, 0.7 / plazas, 0.7)
    elif tipo == 'mesa_comedor':
        caja(0.16, 0.24, 0.68, 0.52)
        cantidad = (sillas_mesa(datos) - 2) // 2
        for i in range(cantidad):
            centro = 0.16 + (i + 0.5) * 0.68 / cantidad
            ancho = min(0.24, 0.54 / cantidad)
            for y in (0, 0.8):
                caja(centro - ancho / 2, y, ancho, 0.2)
                linea([(centro - ancho / 2, y + 0.1), (centro + ancho / 2, y + 0.1)])
        for x in (0, 0.87):
            caja(x, 0.35, 0.13, 0.3)
            linea([(x + 0.065, 0.35), (x + 0.065, 0.65)])
    elif tipo == 'encimera_l':
        linea([(0, 0), (1, 0), (1, 0.3), (0.25, 0.3), (0.25, 1), (0, 1)], True)
        linea([(0.02, 0.02), (0.98, 0.02)])
        linea([(0.02, 0.02), (0.02, 0.98)])
        linea([(0.25, 0.3), (0, 0)])
    elif tipo == 'encimera_recta':
        caja(0, 0, 1, 1)
        linea([(0.01, 0.05), (0.99, 0.05)])
        modulos = modulos_encimera(datos)
        for i in range(1, modulos):
            linea([(i / modulos, 0.05), (i / modulos, 0.98)])
        linea([(0.01, 0.95), (0.99, 0.95)])
    elif tipo in ('fregadero', 'lavabo', 'bide', 'inodoro', 'banera'):
        if tipo == 'inodoro':
            caja(0, 0.74, 1, 0.26)
            ovalo(0.08, 0, 0.84, 0.81)
            ovalo(0.22, 0.12, 0.56, 0.57)
            ovalo(0.45, 0.82, 0.1, 0.06)
        else:
            caja(0, 0, 1, 1)
            ovalo(0.08, 0.08, 0.84, 0.72 if tipo != 'banera' else 0.84)
            ovalo(0.46, 0.45 if tipo != 'banera' else 0.18, 0.08, 0.06)
            linea([(0.5, 0.95), (0.5, 0.8), (0.62, 0.8)])
            if tipo == 'fregadero':
                linea([(0.72, 0.1), (0.72, 0.78)])
                linea([(0.78, 0.16), (0.9, 0.16)])
    elif tipo == 'ducha':
        caja(0, 0, 1, 1)
        caja(0.05, 0.05, 0.9, 0.9)
        ovalo(0.44, 0.44, 0.12, 0.12)
        for punto in ((0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95)):
            linea([punto, (0.5, 0.5)])
    elif tipo == 'placa':
        caja(0, 0, 1, 1)
        for x in (0.12, 0.58):
            for y in (0.12, 0.57):
                ovalo(x, y, 0.28, 0.28)
        linea([(0.3, 0.04), (0.7, 0.04)])
    elif tipo in ('horno', 'frigorifico', 'lavavajillas', 'electrodomestico'):
        caja(0, 0, 1, 1)
        caja(0.06, 0.05, 0.88, 0.9)
        linea([(0.2, 0.1), (0.8, 0.1)])
        if tipo == 'frigorifico':
            linea([(0.06, 0.75), (0.94, 0.75)])
            linea([(0.06, 0.05), (0.94, 0.95)])
        elif tipo == 'horno':
            caja(0.15, 0.2, 0.7, 0.55)
        else:
            ovalo(0.24, 0.24, 0.52, 0.52)
            linea([(0.3, 0.85), (0.7, 0.85)])
    elif tipo == 'coche':
        linea([(0.12, 0), (0.88, 0), (1, 0.15), (1, 0.88), (0.87, 1),
               (0.13, 1), (0, 0.88), (0, 0.15)], True)
        linea([(0.18, 0.25), (0.82, 0.25), (0.88, 0.7), (0.12, 0.7)], True)
        linea([(0.12, 0.7), (0.2, 0.84), (0.8, 0.84), (0.88, 0.7)])
        linea([(0.18, 0.25), (0.22, 0.15), (0.78, 0.15), (0.82, 0.25)])
        linea([(0.04, 0.1), (0.96, 0.1)])
    else:
        caja(0, 0, 1, 1)
        caja(0.04, 0.04, 0.92, 0.92)
        if tipo == 'escritorio':
            caja(0.3, 0.5, 0.4, 0.35)
            caja(0.25, 0.2, 0.5, 0.17)
        elif tipo in ('armario_exento', 'mueble_tv', 'estanteria'):
            divisiones = 3 if tipo == 'estanteria' else 2
            for i in range(1, divisiones):
                linea([(i / divisiones, 0.04), (i / divisiones, 0.96)])
            if tipo == 'armario_exento':
                linea([(0.45, 0.15), (0.55, 0.15)])
            elif tipo == 'mueble_tv':
                caja(0.2, 0.35, 0.6, 0.3)
        else:
            linea([(0.1, 0.15), (0.9, 0.15)])
            linea([(0.1, 0.85), (0.9, 0.85)])
    return trazos
