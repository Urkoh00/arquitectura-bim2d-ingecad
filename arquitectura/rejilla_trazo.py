# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: separa los extremos de referencia y el trazo visible del mismo eje nativo.
import math
from copy import deepcopy


def extremos(entidad, registro):
    """Reproyecta la referencia si una orden nativa ha transformado el trazo."""
    actuales = [tuple(map(float, punto)) for punto in entidad.get_points("xy")]
    referencia = registro.get("axis_reference")
    if referencia is None:
        return actuales
    dibujados = [tuple(punto) for punto in referencia["drawn"]]
    originales = [tuple(punto) for punto in referencia["points"]]
    if actuales == dibujados:
        return originales
    vector = [dibujados[1][i] - dibujados[0][i] for i in range(2)]
    cuadrado = math.fsum(v * v for v in vector)
    if cuadrado <= 1e-18:
        raise ValueError("El trazo del eje no tiene longitud")
    resultado = []
    for punto in originales:
        parametro = (
            math.fsum((punto[i] - dibujados[0][i]) * vector[i] for i in range(2))
            / cuadrado
        )
        resultado.append(
            tuple(
                actuales[0][i] + parametro * (actuales[1][i] - actuales[0][i])
                for i in range(2)
            )
        )
    return resultado


def preparar(registro, puntos):
    """La entidad sigue siendo designable; no se superpone una segunda línea de eje."""
    longitud = math.dist(*puntos)
    if longitud <= 1e-8:
        raise ValueError("El eje no tiene longitud suficiente")
    direccion = [(puntos[1][i] - puntos[0][i]) / longitud for i in range(2)]
    altura = float(registro.get("text_height", 0.25))
    semiancho = max(1, len(registro.get("label", ""))) * altura / 2
    # El rótulo permanece horizontal en el dibujo. Su proyección conservadora
    # sobre el eje evita atravesar prefijos largos que salen de la burbuja.
    reserva_texto = abs(direccion[0]) * semiancho + abs(direccion[1]) * altura
    margen = max(registro["radius"] * 1.05, reserva_texto + altura * 0.1)
    margenes = [margen if activo else 0 for activo in registro["ends"]]
    if longitud <= math.fsum(margenes) + 1e-8:
        raise ValueError(
            "Eje demasiado corto para burbujas o rótulo; reduzca radio o texto"
        )
    dibujados = [
        tuple(
            puntos[j][i] + direccion[i] * margenes[j] * (1 if j == 0 else -1)
            for i in range(2)
        )
        for j in range(2)
    ]
    nuevo = deepcopy(registro)
    nuevo["axis_reference"] = {
        "points": [list(p) for p in puntos],
        "drawn": [list(p) for p in dibujados],
    }
    return nuevo, dibujados
