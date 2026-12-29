# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta el BC3 emitido sin importar el escritor y obtiene sus precisiones de ~K.
import re
from decimal import ROUND_HALF_UP, Decimal


class Precision:
    """DN, DD y DS del registro ~K; DS rige las cantidades de las unidades medibles."""

    def __init__(self, registro):
        valores = registro[1].split('\\') if registro is not None and len(registro) > 1 else []
        self.valores = valores

    def decimales(self, indice, concepto):
        if indice >= len(self.valores) or not self.valores[indice].isdigit():
            raise ValueError(f'BC3: ~K no declara decimales de {concepto}')
        return int(self.valores[indice])

    def cantidad(self, unidad):
        if unidad not in ('m', 'm2', 'm3', 'ud', 'kg'):
            raise ValueError(f'BC3: unidad de cantidad no reconocida: {unidad}')
        return self.decimales(2, 'cantidad en ' + unidad)


def comparar_cantidad(dimensiones_ifc, partes_ifc, valor_bc3, precision, unidad):
    """Aplica ~K exclusivamente en la comparación, sin devolver ni escribir otro dato."""
    decimales = precision.cantidad(unidad)
    quantum = Decimal(1).scaleb(-decimales)
    partes = Decimal(1).scaleb(-precision.decimales(0, 'partes iguales en ' + unidad))
    dimension = Decimal(1).scaleb(-precision.decimales(1, 'dimensiones en ' + unidad))
    valor = Decimal(str(partes_ifc)).quantize(partes, rounding=ROUND_HALF_UP)
    for medida in dimensiones_ifc:
        if medida is not None:
            valor *= Decimal(str(medida)).quantize(dimension, rounding=ROUND_HALF_UP)
    valor = valor.quantize(quantum, rounding=ROUND_HALF_UP)
    assert valor == valor_bc3, (
        f'Cantidad IFC contrastada {valor} y BC3 {valor_bc3}: '
        f'~K declara {decimales} decimales ({unidad})'
    )


def leer(ruta):
    texto = ruta.read_bytes().decode('cp1252')
    registros = [r.split('|') for r in re.split(r'(?m)^~', texto)[1:]]
    cabecera = next(r for r in registros if r[0] == 'V')
    precision = Precision(next((r for r in registros if r[0] == 'K'), None))
    assert cabecera[5] == 'ANSI'
    conceptos = {r[1]: {'unidad': r[2], 'resumen': r[3]}
                 for r in registros if r[0] == 'C'}
    textos = {r[1]: r[2].strip() for r in registros if r[0] == 'T'}
    mediciones = {}
    por_linea = {}
    for registro in registros:
        if registro[0] != 'M':
            continue
        codigo = registro[1].split('\\')[1]
        unidad = conceptos[codigo]['unidad']
        quantum = Decimal(1).scaleb(-precision.cantidad(unidad))
        tokens = registro[4].split('\\')
        assert len(tokens) % 6 == 1
        cantidad = Decimal(0)
        lineas = []
        for inicio in range(0, len(tokens) - 1, 6):
            datos = tokens[inicio:inicio + 6]
            assert datos[0] == ''
            assert datos[2] != ''
            parcial = Decimal(1)
            for indice, valor in enumerate(datos[2:]):
                if valor == '':
                    continue
                decimales = precision.decimales(0 if indice == 0 else 1,
                                               'partes iguales' if indice == 0 else 'dimensiones')
                assert len(valor.partition('.')[2]) <= decimales
                parcial *= Decimal(valor)
            parcial = parcial.quantize(quantum, rounding=ROUND_HALF_UP)
            cantidad += parcial
            comentario, _separador, guid = datos[1].partition('#')
            lineas.append({'guid': guid, 'comentario': comentario,
                           'uds': Decimal(datos[2]), 'cantidad': parcial})
        assert cantidad == Decimal(registro[3])
        mediciones[codigo] = cantidad
        por_linea[codigo] = lineas
    return conceptos, textos, mediciones, precision, por_linea
