# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba campos obligatorios antes de interpretar una fuente, sin completar sus datos.
import math

from .esquemas_modelo import ESQUEMAS, faltantes

NOMBRES = {'wall': 'Muro', 'column': 'Pilar', 'opening': 'Carpintería', 'space': 'Recinto',
           'slab': 'Forjado', 'roof': 'Cubierta', 'arq_view': 'Vista', 'furniture': 'Mueble',
           'stair': 'Escalera', 'ramp': 'Rampa', 'elevator': 'Ascensor', 'drain': 'Bajante'}
PUNTOS = frozenset(('a', 'b', 'center', 'seed', 'p', 'q', 'lado', 'position'))
NUMEROS = frozenset(('height', 'base', 'thickness', 'offset', 'width', 'depth', 'sill', 'rise', 'going'))


def _numero(valor):
    if isinstance(valor, bool):
        return False
    try:
        return math.isfinite(float(valor))
    except (TypeError, ValueError, OverflowError):
        return False


def _punto(valor):
    return (isinstance(valor, (list, tuple)) and len(valor) >= 2
            and all(_numero(coordenada) for coordenada in valor))


def _contorno(tipo, valor):
    if tipo == 'roof':
        # La cubierta conserva identidades de vértice; no es la lista XY del forjado.
        if not isinstance(valor, dict):
            return False
        vertices = valor.get('vertices')
        return (isinstance(vertices, (list, tuple)) and len(vertices) >= 3
                and all(isinstance(v, dict) and _punto(v.get('xy')) for v in vertices))
    return (isinstance(valor, (list, tuple)) and len(valor) >= 3
            and all(_punto(punto) for punto in valor))


def problemas(registro):
    """El esquema decide presencia; los motores conservan la validación geométrica."""
    if not isinstance(registro, dict) or registro.get('kind') not in ESQUEMAS:
        return ['kind: no se reconoce la clase del registro']
    errores = [campo + ': falta el campo obligatorio' for campo in faltantes(registro)]
    for campo in sorted(ESQUEMAS[registro['kind']].obligatorios & registro.keys()):
        valor = registro[campo]
        if valor is None:
            errores.append(campo + ': el campo obligatorio está vacío')
        elif campo in NUMEROS and not _numero(valor):
            errores.append(campo + ': se requiere una medida finita')
        elif campo in PUNTOS and not _punto(valor):
            errores.append(campo + ': se requiere un punto con coordenadas finitas')
        elif campo == 'outer' and not _contorno(registro['kind'], valor):
            errores.append(campo + ': se requiere un contorno con al menos tres puntos')
        elif campo in ('id', 'kind', 'wall_id', 'type', 'shape', 'furniture_type') and not (
                isinstance(valor, str) and valor.strip()):
            errores.append(campo + ': se requiere un texto no vacío')
    if 'fase' in registro:
        from .fases import problemas as problemas_fase
        errores.extend(problemas_fase(registro))
    if 'clase_vidrio' in registro or 'clase_suelo' in registro:
        from .seguridad_sua import problemas as problemas_sua
        errores.extend(problemas_sua(registro))
    if 'iluminacion' in registro:
        from .iluminacion_datos import problemas as problemas_iluminacion
        errores.extend(problemas_iluminacion(registro))
    if 'resistencia_fuego' in registro:
        from .fuego import problemas as problemas_fuego
        errores.extend(problemas_fuego(registro))
    return errores


def exigir(registro, *, entidad=None):
    """Rechaza la interpretación e identifica la fuente, sin modificarla ni normalizarla."""
    errores = problemas(registro)
    if errores:
        datos = registro if isinstance(registro, dict) else {}
        etiqueta = NOMBRES.get(datos.get('kind'), 'Elemento')
        identidad = datos.get('id') or 'sin ID'
        contexto = f' (entidad {entidad})' if entidad else ''
        raise ValueError(f'{etiqueta} {identidad}{contexto}: datos incompletos o no válidos: '
                         + '; '.join(errores))
    return registro
