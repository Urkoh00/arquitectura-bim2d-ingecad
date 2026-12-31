# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los cuatro alzados del edificio de una vez, con su nombre por orientación.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Serie de cuatro alzados exteriores.

Las direcciones salen de la fachada más larga, no de los ejes del dibujo: valen
para un edificio girado. Cada alzado se llama como la orientación a la que da,
según el norte del proyecto.

La línea de cada alzado queda vinculada al edificio: al actualizar la vista, se
sitúa otra vez por fuera de todo lo construido, aunque el edificio haya crecido.
Si el usuario cambia la línea a mano, la vista pasa a ser una vista por línea.
"""
from __future__ import annotations

import math
from copy import deepcopy

GUIA = "guia_edificio"
MARGEN = 1.5              # m, de lo más saliente a la línea del alzado
SEPARACION = 3.0          # m, entre dibujos: cabe el rótulo de los niveles
PARA_COTAS = 3.0          # m más, si llevan sus cotas de alturas a la izquierda
RUMBOS = ("NORTE", "NORESTE", "ESTE", "SURESTE", "SUR", "SUROESTE", "OESTE", "NOROESTE")
#: lo que no agranda el edificio aunque esté en el modelo
SIN_VOLUMEN = ("IfcSpace", "IfcGrid", "IfcVirtualElement", "IfcFurniture")


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def rumbo(n, norte):
    """Orientación de una fachada con normal ``n``; ``norte`` en grados horarios desde +Y."""
    azimut = (math.degrees(math.atan2(n[0], n[1])) - float(norte or 0.0)) % 360.0
    return RUMBOS[int((azimut + 22.5) // 45.0) % 8]


def _puntos(elementos):
    for e in elementos:
        if e.get("ifc_class") in SIN_VOLUMEN:
            continue
        for cara in e.get("faces", ()):
            for p in (cara["outer"] if isinstance(cara, dict) else cara[0]):
                yield (float(p[0]), float(p[1]))


def direcciones(dibujo):
    """Las cuatro normales, en sentido horario desde la más próxima al norte del dibujo."""
    from . import cotas_exteriores as CE
    from .levels import load

    catalogo = load(dibujo)
    plantas = [v["id"] for v in catalogo["levels"]] if catalogo.get("layer_managed") else [None]
    lados = [(sum(t1 - t0 for t0, t1, _d in lado["caras"]), lado["n"])
             for nivel in plantas for anillo in CE.planta(dibujo, nivel)[0] for lado in CE.lados(anillo)]
    if not lados:
        raise ValueError("no hay muros rectos de los que tomar las fachadas")
    n = max(lados, key=lambda x: x[0])[1]
    cuatro = [n, (n[1], -n[0]), (-n[0], -n[1]), (-n[1], n[0])]
    inicio = max(range(4), key=lambda i: cuatro[i][1])
    return [cuatro[(inicio + k) % 4] for k in range(4)]


def linea(elementos, n, margen=MARGEN):
    """(p, q, lado) de la línea que deja todo el edificio delante, mirando contra ``n``."""
    u = (-n[1], n[0])
    puntos = list(_puntos(elementos))
    if not puntos:
        raise ValueError("el modelo no tiene nada que proyectar")
    ts = [_dot(p, u) for p in puntos]
    fuera = max(_dot(p, n) for p in puntos) + margen
    t0, t1 = min(ts) - margen, max(ts) + margen

    def xy(t, d):
        return [u[0] * t + n[0] * d, u[1] * t + n[1] * d]

    return xy(t0, fuera), xy(t1, fuera), xy((t0 + t1) / 2, fuera - 1.0)


def resolver(datos, lectura):
    """Vuelve a situar la línea por fuera del edificio. Sin el modelo a mano, la deja como está."""
    if lectura is None:
        return datos
    guia = datos[GUIA]
    nuevos = deepcopy(datos)
    nuevos["p"], nuevos["q"], nuevos["lado"] = linea(lectura["elementos"], guia["n"], guia["margen"])
    return nuevos


def preparar(contexto, insercion=(0.0, 0.0), margen=MARGEN, **extra):
    """Las cuatro vistas en fila a partir de ``insercion``, sin escribir nada."""
    from .compat import require_document
    from .exchange import build
    from .parameters_arq import general_options
    from .unidades_exportacion import exigir_metros
    from .vistas_arq import VistaArq, vistas
    from .vistas_estado import contexto as leer

    documento = require_document(contexto)
    dibujo = documento.doc
    exigir_metros(dibujo, "ALZADOARQ")
    modelo = build(dibujo)
    lectura = leer(dibujo, modelo)
    comun = {"modelo": modelo, "lectura": lectura}      # las cuatro leen el edificio una vez
    norte = general_options(documento).get("norte")
    usados = {m["nombre"] for _e, m in vistas(dibujo)}
    x, y = map(float, insercion[:2])
    cambios = []
    for n in direcciones(dibujo):
        base = rumbo(n, norte)
        nombre, numero = base, 2
        while nombre in usados:
            nombre, numero = f"{base} ({numero})", numero + 1
        usados.add(nombre)
        datos = resolver({"tipo": "alzado", "nombre": nombre, "profundidad": None, "insert": [x, y], **extra,
                          GUIA: {"n": [float(n[0]), float(n[1])], "margen": float(margen)}}, lectura)
        cambios.append(VistaArq(datos, comun=comun))
        x += math.dist(datos["p"], datos["q"]) + SEPARACION + (PARA_COTAS if extra.get("cotas_alturas") else 0.0)
    return cambios


def generar(contexto, insercion, margen=MARGEN, **extra):
    """Dibuja los cuatro alzados en un solo Deshacer."""
    from .transactions import SafeArchitecturalCommand

    cambios = preparar(contexto, insercion, margen, **extra)
    contexto.execute(SafeArchitecturalCommand("ARQ alzados del edificio", cambios))
    return cambios


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
puntos_del_modelo = _puntos
