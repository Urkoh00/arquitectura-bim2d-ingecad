# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prepara el mismo entorno gráfico para los procesos de apertura y de opciones.
import os


def entorno_ventana():
    entorno = dict(os.environ)
    entorno['QT_QPA_PLATFORM'] = (
        os.environ.get('ARQ_QPA_VENTANA') or os.environ.get('QT_QPA_PLATFORM') or 'offscreen')
    if os.environ.get('ARQ_QPA_VENTANA'):
        entorno['QT_DEBUG_PLUGINS'] = '1'
    # El servidor de ventanas se reserva a los hijos; las unitarias no lo usan.
    if pantalla := os.environ.get('ARQ_DISPLAY_VENTANA'):
        entorno['DISPLAY'] = pantalla
    if opengl := os.environ.get('ARQ_OPENGL_VENTANA'):
        entorno['QT_OPENGL'] = opengl
    return entorno
