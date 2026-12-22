# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: estado de una capa DXF aunque no esté en la tabla de capas.
"""Lectura segura del estado de una capa.

Un DXF puede tener entidades en una capa que no figura en su tabla (lo
admiten ezdxf y los DXF de otros programas). ``dibujo.layers.get`` lanza
entonces un error que no dice nada al usuario. Como hacen los programas de
CAD, una capa ausente se trata como encendida, sin inutilizar y sin
bloquear. Sin dependencias de Qt.
"""
from __future__ import annotations


def capa(dibujo, nombre):
    """La capa de la tabla, o None si no está."""
    return dibujo.layers.get(nombre) if nombre in dibujo.layers else None


def visible(dibujo, nombre):
    """Encendida y sin inutilizar (una capa ausente lo está)."""
    c = capa(dibujo, nombre)
    return c is None or (c.is_on() and not c.is_frozen())


def bloqueada(dibujo, nombre):
    c = capa(dibujo, nombre)
    return c is not None and c.is_locked()
