# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ISOMETRIAARQ: isometrías NE, NO, SE y SO del edificio desde el modelo, con líneas ocultas quitadas.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Isometrías del edificio.

Cada isometría es una vista de tipo perspectiva con ``proyeccion = isometrica``:
mismo registro, misma regeneración (``Actualizar``), mismo gestor de vistas y la
misma eliminación exacta de líneas ocultas que la perspectiva cónica. Las
direcciones salen de las fachadas del edificio (``alzados_edificio.direcciones``),
así que los ejes del edificio forman 120° en la imagen aunque esté girado; cada
esquina se nombra por el norte del proyecto.
"""
from __future__ import annotations

import math

from tools.base import Tool

from . import alzados_edificio as AE
from .perspectiva_modelo import PREDETERMINADOS

#: m entre una isometría y la siguiente de la serie.
SEPARACION = 3.0
ESQUINAS = ("NE", "NO", "SE", "SO")
NOMBRES = {"NE": "NORESTE", "NO": "NOROESTE", "SE": "SURESTE", "SO": "SUROESTE"}


def _normales(dibujo, elementos):
    """Las cuatro direcciones de fachada: las de los alzados del edificio o, si el
    dibujo no las da (plantas sin capas propias), la de la arista horizontal más
    larga de los muros del modelo."""
    try:
        return AE.direcciones(dibujo)
    except ValueError:  # sin fachadas reconocidas se usa la arista horizontal más larga
        pass
    mejor, n = 0.0, None
    for e in elementos:
        if e.get("ifc_class") != "IfcWall":
            continue
        for cara in e.get("faces", ()):
            anillo = cara["outer"] if isinstance(cara, dict) else cara[0]
            for p, q in zip(anillo, anillo[1:] + anillo[:1]):
                largo = math.hypot(q[0] - p[0], q[1] - p[1])
                if abs(q[2] - p[2]) <= 1e-9 and largo > mejor:
                    mejor, n = largo, ((q[1] - p[1]) / largo, -(q[0] - p[0]) / largo)
    if n is None:
        raise ValueError("no hay muros de los que tomar las direcciones del edificio")
    cuatro = [n, (n[1], -n[0]), (-n[0], -n[1]), (-n[1], n[0])]
    inicio = max(range(4), key=lambda i: cuatro[i][1])
    return [cuatro[(inicio + k) % 4] for k in range(4)]


def esquinas(dibujo, norte, elementos=()):
    """{"NE": (dx, dy), …}: hacia dónde queda el observador de cada isometría.

    Es la diagonal entre dos fachadas consecutivas; su cuadrante da el nombre."""
    normales = _normales(dibujo, elementos)
    salida = {}
    for k in range(4):
        a, b = normales[k], normales[(k + 1) % 4]
        d = ((a[0] + b[0]) / math.sqrt(2), (a[1] + b[1]) / math.sqrt(2))
        salida[esquina_de(d, norte)] = d
    return salida


def esquina_de(d, norte):
    """Cuadrante (NE, SE, SO, NO) del rumbo de ``d``; ``norte`` en grados horarios desde +Y.
    Cuatro diagonales a 90° caen en cuadrantes distintos."""
    azimut = (math.degrees(math.atan2(d[0], d[1])) - float(norte or 0.0)) % 360.0
    return ("NE", "SE", "SO", "NO")[int(azimut // 90.0) % 4]


def _centro(elementos):
    puntos = list(AE.puntos_del_modelo(elementos))
    if not puntos:
        raise ValueError("no hay elementos construidos que dibujar")
    xs, ys = [p[0] for p in puntos], [p[1] for p in puntos]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)


def preparar(contexto, insercion=(0.0, 0.0), elegidas=ESQUINAS):
    """Las isometrías elegidas en fila desde ``insercion``, sin escribir nada."""
    from .compat import require_document
    from .exchange import build
    from .geom.perspectiva import CamaraParalela
    from .levels import load
    from .parameters_arq import general_options
    from .unidades_exportacion import exigir_metros
    from .vistas_arq import VistaArq, vistas
    from .vistas_estado import contexto as leer

    documento = require_document(contexto)
    dibujo = documento.doc
    exigir_metros(dibujo, "ISOMETRIAARQ")
    modelo = build(dibujo)
    lectura = leer(dibujo, modelo)
    comun = {"modelo": modelo, "lectura": lectura}
    norte = general_options(documento).get("norte")
    centro = _centro(modelo["elements"])
    catalogo = load(dibujo)
    nivel = catalogo["active"]
    base = next((float(n["elevation"]) for n in catalogo["levels"] if n["id"] == nivel), 0.0)
    direcciones = esquinas(dibujo, norte, modelo["elements"])
    usados = {m["nombre"] for _e, m in vistas(dibujo)}
    x, y = map(float, insercion[:2])
    cambios = []
    for esquina in elegidas:
        if esquina not in direcciones:
            continue
        d = direcciones[esquina]
        nombre, numero = esquina, 2
        while nombre in usados:
            nombre, numero = f"{esquina} ({numero})", numero + 1
        usados.add(nombre)
        ajustes = {**PREDETERMINADOS, "level_id": nivel, "objetivo_xy": list(centro),
                   "proyeccion": "isometrica", "direccion": [d[0], d[1]]}
        lado = [centro[0] + 10.0 * d[0], centro[1] + 10.0 * d[1]]
        datos = {"tipo": "perspectiva", "nombre": nombre, "p": list(centro), "q": list(centro),
                 "lado": lado, "profundidad": None, "perspectiva": ajustes, "insert": [x, y]}
        cambios.append(VistaArq(datos, comun=comun))
        ancho, _alto = CamaraParalela((*centro, base), d).encajar(modelo["elements"])
        x += ancho + SEPARACION
    if not cambios:
        raise ValueError("no hay ninguna isometría que dibujar")
    return cambios


def generar(contexto, insercion, elegidas=ESQUINAS):
    """Dibuja las isometrías elegidas en un solo Deshacer."""
    from .transactions import SafeArchitecturalCommand

    cambios = preparar(contexto, insercion, elegidas)
    contexto.execute(SafeArchitecturalCommand("ARQ isometrías", cambios))
    return cambios


def elegidas_de_texto(texto):
    """``"NE"``, ``"ne so"``, ``"T"``/``"Todas"`` → tupla de esquinas."""
    limpio = str(texto).strip().upper().replace(",", " ").replace(";", " ")
    if not limpio or limpio in ("T", "TODAS"):
        return ESQUINAS
    partes = tuple(dict.fromkeys(limpio.split()))
    if not all(p in ESQUINAS for p in partes):
        raise ValueError("escriba NE, NO, SE, SO o Todas")
    return partes


class IsometriaTool(Tool):
    """ISOMETRIAARQ: inserta las isometrías del edificio en fila."""

    name = "ISOMETRIAARQ"

    def start(self):
        self.name = type(self).name
        self.elegidas = ESQUINAS
        self.esperando = False
        self._pedir()

    def _pedir(self):
        self.prompt(f"{self.name}: punto de inserción de {' '.join(self.elegidas)} "
                    "[Esquinas/Actualizar]:")

    def wants_raw_text(self):
        return self.esperando

    def on_option(self, texto):
        texto = str(texto).strip()
        if self.esperando:
            try:
                self.elegidas = elegidas_de_texto(texto)
            except ValueError as error:
                self.ctx.echo(f"{self.name}: {error}")
                return True
            self.esperando = False
            self._pedir()
            return True
        clave = texto.casefold()
        if clave in ("e", "esquinas"):
            self.esperando = True
            self.prompt(f"{self.name}: esquinas (NE, NO, SE, SO o Todas) <Todas>:")
            return True
        if clave in ("a", "actualizar"):
            from .vistas_arq import actualizar
            try:
                actualizar(self.ctx)
            except (ValueError, RuntimeError) as error:
                self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return True
        return False

    def on_enter(self):
        if self.esperando:
            self.on_option("")
            return
        self.ctx.finish()

    def on_point(self, punto):
        try:
            cambios = generar(self.ctx, punto, self.elegidas)
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f"{self.name}: {error}")
            self._pedir()
            return
        lineas = sum(c.resumen.get("lineas", 0) for c in cambios)
        self.ctx.echo(f"{self.name}: {len(cambios)} isometrías, {lineas} líneas. "
                      "Actualizar las regenera desde el modelo.")
        self.ctx.finish()
