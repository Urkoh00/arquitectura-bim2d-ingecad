# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el rótulo junto al cursor lleva una versión breve del mensaje de la orden; la línea
#   de órdenes conserva el mensaje entero, con todas sus opciones.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Mensajes breves junto al cursor.

IngeCAD escribe el mismo mensaje en la línea de órdenes y en el rótulo que
acompaña al cursor. Los de MURO o CARPINTERIA, con su estado y una veintena de
opciones, tapaban el dibujo. El controlador guarda aparte el texto del rótulo
(``current_prompt``): se sustituye por su versión corta después de cada mensaje.
No se pierde nada: las opciones siguen a la vista abajo y todas sus letras valen.
"""
from __future__ import annotations

import re

LARGO = 70


def corto(texto, largo=LARGO):
    """``texto`` en ``largo`` caracteres: orden, qué se pide y las primeras opciones."""
    texto = " ".join(str(texto).split()).rstrip(": ")
    if len(texto) <= largo:
        return texto
    # la lista de opciones es el último corchete con barras
    listas = [m for m in re.finditer(r"\[([^\[\]]*)\]", texto) if "/" in m.group(1)]
    opciones = listas[-1].group(1).split("/") if listas else []
    base = texto[:listas[-1].start()] if listas else texto
    base = re.sub(r"\s*\[[^\[\]]*\]", "", base)            # medidas actuales
    while re.search(r"\([^()]*\)", base):                  # estado entre paréntesis
        base = re.sub(r"\s*\([^()]*\)", "", base)
    base = re.sub(r"[\s;,]+(o)?[\s;,]*$", "", base).strip()
    if len(base) > largo - (2 if opciones else 0):
        # se queda la primera frase: lo que sigue a la coma o al «;» está abajo
        partes = re.split(r"(?<=.{20})(?:; |, | o bien | \| )", base)
        base = partes[0].strip()
        if len(base) > largo - 2:
            base = base[:largo - 3].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
    if not opciones:
        return base
    elegidas = []
    for opcion in opciones:
        propuesta = f"{base} [{'/'.join([*elegidas, opcion.strip()])}/…]"
        if len(propuesta) > largo:
            break
        elegidas.append(opcion.strip())
    return f"{base} [{'/'.join(elegidas)}/…]" if elegidas else base


def acortar(herramienta):
    """Deja en el rótulo del cursor la versión corta del mensaje vigente."""
    mostrar = getattr(getattr(herramienta, "ctx", None), "prompt", None)
    controlador = getattr(mostrar, "__self__", None)
    actual = getattr(controlador, "current_prompt", None)
    if isinstance(actual, str) and actual:
        controlador.current_prompt = corto(actual)


def con_mensaje_corto(clase):
    """La misma clase de herramienta, con el rótulo del cursor breve."""
    if getattr(clase.prompt, "_arq_corto", False):
        return clase
    original = clase.prompt

    def prompt(self, *args, **opciones):
        original(self, *args, **opciones)
        acortar(self)
    prompt._arq_corto = True
    clase.prompt = prompt
    return clase
