# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: clasifica magnitudes persistidas y detecta números sin declaración de unidad.
from .esquemas_modelo import (
    AREAS, ESQUEMAS as MODELOS, LONGITUDES, PUNTOS as PUNTOS, VOLUMENES, es_coordenada,
)

# Los campos comunes tienen una sola declaración. Los esquemas aportan las
# excepciones: una medida explícita SI no cambia al cambiar la unidad del CAD.
ESQUEMAS = {tipo: dict(esquema.unidades_propias) for tipo, esquema in MODELOS.items()}

ADIMENSIONALES = frozenset((
    'he_clase_aire', 'he_fraccion_vidrio', 'he_g_vidrio', 'he_g_protegido', 'he_fsh',
    'schema', 'version', 'version_simbolo', 'rotation', 'angle', 'bulge', 'side',
    'hinge', 'leaves', 'main_leaf', 'handles', 'tramo_posicion', 'modules',
    'turn', 'risers', 'winders',
    'sillas', 'modulos', 'inclination', 'inclinacion', 'escala', 'norte',
    'slope', 'slope_pct', 'gradient', 'normal', 'direction', 'eje_s', 'eje_d',
    'u', 'v', 'ex', 'ey', 'ez', 'detalle_escala', 'severidad_verano', 'g_objetivo',
    'vista_color', 'deflection_ratio', 'void_ratio', 'glass_fraction',
    'frame_fraction', 'color', 'index', 'row', 'column', 'station', 'arm', 'division',
))
UNIDADES_PROPIAS = {
    'density': 'kg/m3', 'densidad': 'kg/m3', 'intensity': 'mm/h',
    'dn_mm': 'mm', 'grosor_corte': 'mm papel', 'grosor_tierra': 'mm papel',
    'grosor_visto': 'mm papel', 'snow': 'kN/m2', 'wind': 'kN/m2',
    'he_uh': 'W/(m2 K)',
    'uw': 'W/(m2 K)', 'ug': 'W/(m2 K)', 'uf': 'W/(m2 K)',
    'g': '1', 'psi': 'W/(m K)', 'lambda': 'W/(m K)',
}


def unidad_propia(registro, clave, ruta=()):
    """Excepciones por esquema, sin deducir unidades del tamaño del número."""
    tipo = registro.get('kind')
    if tipo is None and registro.get('type') in ('door', 'window', 'gap'):
        tipo = 'opening'
    declaracion = ESQUEMAS.get(tipo, {}).get(clave)
    if declaracion:
        return declaracion
    # La ficha de pluviales pide estas dos medidas en metros y su validación
    # limita wall a 10 mm. ESCALA de la cubierta tampoco las transforma.
    pluviales = registro.get('schema') == 'arq.pluviales-cubierta/v1' or 'drainage' in ruta
    if pluviales and clave in ('wall', 'max_run'):
        return 'm'
    return UNIDADES_PROPIAS.get(clave)


def clasificar(registro, clave, valor, ruta=()):
    if unidad_propia(registro, clave, ruta):
        return 'unidad-propia'
    if clave == 'section_scale':
        return 'escala-catalogo' if registro.get('catalogue_code') else 'adimensional'
    if clave in LONGITUDES and type(valor) in (int, float):
        return 'longitud'
    if es_coordenada(clave, ruta):
        return 'coordenadas'
    if clave in AREAS:
        return 'area'
    if clave in VOLUMENES:
        return 'volumen'
    if clave in ADIMENSIONALES:
        return 'adimensional'
    return None


def campos_sin_clasificar(datos, esquema=None):
    """Audita todo el árbol numérico; un campo futuro no se supone adimensional.

    Se usa para verificar los esquemas y los modelos de prueba. No añade datos
    al dibujo ni cambia el resultado de una lectura por perfil de trabajo.
    """
    if esquema is not None and esquema not in ESQUEMAS:
        raise ValueError('Esquema dimensional desconocido: ' + str(esquema))
    pendientes = []

    def recorrer(valor, ruta=()):
        if isinstance(valor, dict):
            for nombre, contenido in valor.items():
                clase = clasificar(valor, nombre, contenido, ruta)
                if clase is not None and not isinstance(contenido, dict):
                    continue
                if nombre == 'layers' and isinstance(contenido, list):
                    # En las capas antiguas de dos columnas, solo la primera
                    # celda es espesor; la segunda es el material descriptivo.
                    for indice, capa in enumerate(contenido):
                        if isinstance(capa, dict):
                            recorrer(capa, ruta + (nombre, str(indice)))
                    continue
                if nombre == 'thickness' and isinstance(contenido, dict):
                    recorrer({k: v for k, v in contenido.items() if k != 'value'},
                             ruta + (nombre,))
                    continue
                if nombre == 'densities' and isinstance(contenido, dict):
                    # Sus claves son nombres de material, no campos de esquema.
                    continue
                recorrer(contenido, ruta + (nombre,))
        elif isinstance(valor, (list, tuple)):
            for indice, contenido in enumerate(valor):
                recorrer(contenido, ruta + (str(indice),))
        elif type(valor) in (int, float):
            pendientes.append('.'.join(ruta))

    recorrer(datos)
    return pendientes
