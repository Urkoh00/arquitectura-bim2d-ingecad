# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: favoritos y tipos recientes del usuario, separados del dibujo y sus parámetros BIM.
import json

from . import muebles_catalogo

CLAVE = 'biblioteca/favoritos_y_recientes_v1'
LIMITE_RECIENTES = 12


def _ajustes():
    from PySide6.QtCore import QSettings

    return QSettings('IngeCAD', 'Arquitectura')


def _normalizar(datos):
    disponibles = set(muebles_catalogo.tipos())
    salida = {}
    for clave in ('favoritos', 'recientes'):
        valores = datos.get(clave, []) if isinstance(datos, dict) else []
        if not isinstance(valores, list):
            valores = []
        salida[clave] = list(dict.fromkeys(
            valor for valor in valores if isinstance(valor, str) and valor in disponibles))
    salida['recientes'] = salida['recientes'][:LIMITE_RECIENTES]
    return salida


def leer():
    """Una preferencia dañada se descarta; nunca se interpreta como geometría."""
    try:
        datos = json.loads(_ajustes().value(CLAVE, '{}'))
    except (ValueError, TypeError):
        datos = {}
    return _normalizar(datos)


def guardar(datos):
    from PySide6.QtCore import QSettings

    ajustes = _ajustes()
    ajustes.setValue(CLAVE, json.dumps(_normalizar(datos), ensure_ascii=True))
    ajustes.sync()
    return ajustes.status() == QSettings.Status.NoError


def _exigir_tipo(tipo):
    if tipo not in muebles_catalogo.tipos():
        raise ValueError('El tipo no pertenece a la biblioteca de mobiliario')


def favorito(tipo, activo):
    _exigir_tipo(tipo)
    datos = leer()
    valores = [valor for valor in datos['favoritos'] if valor != tipo]
    if activo:
        valores.append(tipo)
    datos['favoritos'] = valores
    return guardar(datos)


def registrar(tipo):
    """Solo una colocación confirmada entra en recientes, sin planta ni identidad."""
    _exigir_tipo(tipo)
    datos = leer()
    datos['recientes'] = [tipo] + [valor for valor in datos['recientes'] if valor != tipo]
    return guardar(datos)
