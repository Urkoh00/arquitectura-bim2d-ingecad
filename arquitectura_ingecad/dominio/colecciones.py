# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: selección de datos sin depender de diagnósticos ni documentos.

def primero(iterable, mensaje="no se encuentra el dato buscado"):
    """El primer elemento, o ValueError con un mensaje legible.

    Sustituye a ``next()`` sin valor por defecto: un StopIteration no dice nada
    al usuario y no lo capturan las órdenes; un ValueError sí.
    """
    for elemento in iterable:
        return elemento
    raise ValueError(mensaje)
