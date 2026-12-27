# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las cadenas de COTAMUROS siguen a los muros dentro del mismo paso de Deshacer.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Cotas de COTAMUROS ligadas a los muros.

Cada cota guarda cómo se trazó su cadena, en proporción al tramo que mide:
así, si el usuario mueve, gira, copia o refleja las cotas, la línea de trazado
se recupera de donde están ahora y no hay nada que actualizar.

Tras cada orden, el reactor compara los puntos que daba la planta antes y
después. Si cambian, sustituye las cotas afectadas. No toca las que siguen
igual, no repone las que el usuario borró y deja sueltas las que cambió a mano
(sus puntos ya no son los de la planta).
"""
from __future__ import annotations

import json
import math
import uuid

from core.commands import Command

from . import cotas

APPID_COTA = "INGECAD_ARQ_COTA"
IGUAL = 1e-6                        # m: dos puntos de medida son el mismo
JUNTAS = 1e-3                       # m: dos cotas son de la misma línea de trazado
ALARGUES = (0.0, 1.0, 2.0, 4.0, 8.0)   # m que se prolonga la línea si un muro sale de ella


def anotar(dibujo, cota, datos):
    if APPID_COTA not in dibujo.appids:
        dibujo.appids.new(APPID_COTA)
    cota.set_xdata(APPID_COTA, [(1000, json.dumps(datos, separators=(",", ":")))])


def leer(cota):
    """Datos de la cota de COTAMUROS, o None."""
    if cota.dxftype() != "DIMENSION" or not cota.has_xdata(APPID_COTA):
        return None
    try:
        datos = json.loads("".join(str(t.value) for t in cota.get_xdata(APPID_COTA) if t.code == 1000))
        return datos if datos.get("v") == 1 and datos["modo"] in ("muros", "fachada") else None
    except (ValueError, KeyError, AttributeError):
        return None


def _medida(cota):
    """(a, b, separación de la línea de cota a la izquierda de a→b)."""
    a, b, d = (tuple(map(float, cota.dxf.get(k)))[:2] for k in ("defpoint2", "defpoint3", "defpoint"))
    largo = math.dist(a, b)
    if largo <= IGUAL:
        raise ValueError("cota de longitud nula")
    return a, b, ((b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0])) / largo


def describir(tramo, p, q, comun):
    """Datos que se guardan en la cota que mide ``tramo`` = (a, b, sitio)."""
    a, b, _sitio = tramo
    largo = math.dist(a, b)
    u = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
    s = [((r[0] - a[0]) * u[0] + (r[1] - a[1]) * u[1]) / largo for r in (p, q)]
    t = ((p[1] - a[1]) * u[0] - (p[0] - a[0]) * u[1]) / largo
    return {"v": 1, **comun, "p": s[0], "q": s[1], "t": abs(t)}


def _linea(cota, datos):
    """(p, q, lado, separación) de la cadena, desde donde está la cota ahora.

    ``p`` y ``q`` quedan sobre la recta que se mide; ``lado`` es +1 si la línea
    de trazado de una fachada está a la izquierda de p→q."""
    a, b, separacion = _medida(cota)
    p, q = (tuple(a[i] + (b[i] - a[i]) * float(datos[k]) for i in (0, 1)) for k in "pq")
    lado = 1.0 if separacion > -IGUAL else -1.0
    return p, q, lado, separacion, float(datos["t"]) * math.dist(a, b)


def trazar(bordes, p, q, datos, lado=1.0, t=0.0, previos=0, alargar=True):
    """(puntos, p, q, separación) de la cadena en la planta ``bordes``.

    ``previos``: cuántos puntos tenía; si ahora hay menos y no se ha borrado
    ningún muro, la línea se prolonga hasta volver a alcanzarlos."""
    largo = math.dist(p, q)
    if largo <= IGUAL:
        return [], p, q, 0.0
    u = ((q[0] - p[0]) / largo, (q[1] - p[1]) / largo)
    n = (-u[1] * lado, u[0] * lado)
    primero = None
    for extra in ALARGUES if alargar else ALARGUES[:1]:
        if datos["modo"] == "muros":
            pp = (p[0] - u[0] * extra, p[1] - u[1] * extra)
            qq = (q[0] + u[0] * extra, q[1] + u[1] * extra)
            puntos, separacion = cotas.crossings(bordes, pp, qq), 0.0
            vale = len(puntos) >= max(2, previos)
        else:
            # La fachada se busca desde la línea trazada por fuera; si el muro la
            # ha rebasado, desde más lejos, para no acotar la cara de dentro.
            pp, qq = (tuple(r[i] + n[i] * (t + extra) for i in (0, 1)) for r in (p, q))
            puntos, separacion = cotas.facade_points(bordes, pp, qq)
            vale = len(puntos) >= 2 and separacion * lado > 0
        resultado = (puntos, pp, qq, separacion)
        primero = primero or resultado
        if vale:
            return resultado
    return primero


def _tramos(puntos, datos):
    """{clave: (a, b)} de la cadena; la total lleva la clave «total»."""
    puntos = cotas.thin_out(puntos, float(datos.get("minimo") or 0.0))
    tramos = {i: (a, b) for i, (a, b) in enumerate(zip(puntos, puntos[1:]))}
    if datos.get("total") and len(puntos) > 2:
        tramos["total"] = (puntos[0], puntos[-1])
    return tramos


def _mismo(x, y):
    return math.dist(x[0], y[0]) <= IGUAL and math.dist(x[1], y[1]) <= IGUAL


def cadenas(dibujo):
    """[{'datos', 'p', 'q', 'lado', 't', 'cotas': [(entidad, a, b, separación)]}] del modelo."""
    salida = []
    for entidad in dibujo.modelspace().query("DIMENSION"):
        datos = leer(entidad)
        if datos is None:
            continue
        try:
            a, b, separacion = _medida(entidad)
            p, q, lado, _s, t = _linea(entidad, datos)
        except (ValueError, TypeError):
            continue
        total = datos.get("papel") == "total"
        cadena = next((c for c in salida if c["datos"]["cadena"] == datos["cadena"]
                       and math.dist(c["p"], p) <= JUNTAS and math.dist(c["q"], q) <= JUNTAS), None)
        if cadena is None:
            cadena = {"datos": datos, "p": p, "q": q, "lado": lado, "t": t, "cotas": []}
            salida.append(cadena)
        if not total:
            cadena["lado"] = lado
        cadena["cotas"].append((entidad, a, b, separacion, total))
    return salida


def estado(documento):
    """Lo que el reactor compara: la planta y los muros de antes de la orden. None si no hay cadenas."""
    dibujo = documento.doc
    if APPID_COTA not in dibujo.appids or not cadenas(dibujo):
        return None
    niveles = {c["datos"].get("nivel") for c in cadenas(dibujo)}
    return {"bordes": {n: cotas.outline_edges(dibujo, n) for n in niveles}, "muros": _muros(dibujo)}


def _muros(dibujo):
    from .architectural import metadata

    return {m["id"] for e in dibujo.modelspace() if (m := metadata(e) or {}).get("kind") in ("wall", "column")}


def cambios(documento, antes):
    """[(cotas que se quitan, tramos que se dibujan)] de las cadenas que ya no miden la planta."""
    dibujo = documento.doc
    plantas = {n: cotas.outline_edges(dibujo, n) for n in antes["bordes"]}
    if plantas == antes["bordes"]:
        return []
    borrados = bool(antes["muros"] - _muros(dibujo))
    salida = []
    for cadena in cadenas(dibujo):
        datos, linea = cadena["datos"], (cadena["p"], cadena["q"], cadena["datos"], cadena["lado"], cadena["t"])
        bordes = plantas.get(datos.get("nivel"))
        if bordes is None or bordes == antes["bordes"][datos.get("nivel")]:
            continue
        viejos, *_ = trazar(antes["bordes"][datos.get("nivel")], *linea, alargar=False)
        tramos_antes = _tramos(viejos, datos)
        # Qué tramo mide cada cota. La que no mide ninguno la ha cambiado el usuario: no se toca.
        puestas = {}
        for cota in cadena["cotas"]:
            clave = next((k for k, tramo in tramos_antes.items()
                          if (k == "total") == cota[4] and _mismo(tramo, cota[1:3])), None)
            if clave is not None:
                puestas[clave] = cota
        if not puestas:
            continue                                   # las cotas también se han movido: ya miden lo nuevo
        puntos, p, q, separacion = trazar(bordes, *linea, previos=len(viejos), alargar=not borrados)
        tramos = _tramos(puntos, datos)
        if len(tramos) < 1:
            continue                                   # no queda muro que acotar: se conservan
        mismo_numero = len(tramos) == len(tramos_antes)
        faltan = {k: t for k, t in tramos_antes.items() if k not in puestas}
        quitar, dibujar, servidas = [], [], set()
        for clave, tramo in tramos.items():
            igual = next((k for k, c in puestas.items() if (k == "total") == (clave == "total")
                          and _mismo(tramo, c[1:3])), None)
            if igual is not None:
                servidas.add(igual)
                continue
            if (mismo_numero and clave in faltan) or any(_mismo(tramo, f) for f in faltan.values()) or (
                    clave == "total" and "total" in faltan):
                continue                               # el usuario borró esa cota
            modelo = puestas.get(clave) if mismo_numero or clave == "total" else None
            dibujar.append((clave, tramo, modelo))
        quitar = [c[0] for k, c in puestas.items() if k not in servidas]
        if not quitar and not dibujar:
            continue
        salida.append({"quitar": quitar, "datos": datos, "p": p, "q": q, "separacion": separacion,
                       "lado": cadena["lado"], "dibujar": dibujar,
                       "tipica": next((c[3] for c in puestas.values() if not c[4]), None)})
    return salida


def comandos(dibujo, tramos, p, q, comun, documento, textos=None):
    """Órdenes nativas de cota para ``tramos`` = [(clave, a, b, sitio)], cada una con sus datos."""
    salida = []
    capa = cotas.capa_de(dibujo, comun.get("nivel"))
    for clave, a, b, sitio in tramos:
        orden = cotas.dimension_commands([(a, b, sitio)], documento, capa)[0]
        salida.append(_CotaLigada(orden, describir((a, b, sitio), p, q, {
            **comun, "papel": "total" if clave == "total" else "parcial"}), (textos or {}).get(clave)))
    return salida


def datos_comunes(modo, altura, total, minimo, nivel=None):
    return {"cadena": uuid.uuid4().hex[:12], "modo": modo, "h": altura, "total": bool(total), "minimo": minimo,
            **({"nivel": nivel} if nivel is not None else {})}


class CotaLigada(Command):
    """Cota nativa más sus datos. Deshacer la aparta y Rehacer repone la misma entidad."""

    name = "ARQ COTA LIGADA"

    def __init__(self, orden, datos, texto=None):
        self.orden, self.datos, self.texto, self.cota = orden, datos, texto, None

    def do(self, document):
        if self.cota is not None and self.cota.is_alive:
            document.doc.modelspace().add_entity(self.cota)
        else:
            self.orden.do(document)
            self.cota = self.orden.dim
            if self.cota is not None:                  # DIMASSOC 0: cota descompuesta, sin datos
                anotar(document.doc, self.cota, self.datos)
                if self.texto:
                    self.cota.dxf.text = self.texto
                    self.cota.render()
        document.dirty = True

    def undo(self, document):
        if self.cota is None:
            self.orden.undo(document)
        elif self.cota.is_alive:
            document.doc.modelspace().unlink_entity(self.cota)
        document.dirty = True

# Alias interno conservado para los módulos que aún usan este nombre.
_CotaLigada = CotaLigada


class SeguirMuros(Command):
    """Sustituye las cotas cuyos muros han cambiado."""

    name = "ARQ COTAS DE MUROS"
    needs_regen = True

    def __init__(self, documento, cambios_):
        from core.actions import EraseCommand

        self.pasos = []
        for c in cambios_:
            self.pasos.append(EraseCommand(c["quitar"]))
            h, tramos, textos = float(c["datos"]["h"]), [], {}
            for clave, (a, b), modelo in c["dibujar"]:
                # La separación del usuario se conserva; en una fachada, la línea no se mueve del sitio.
                fachada = c["datos"]["modo"] == "fachada"
                parcial = c["separacion"] if fachada else (c["tipica"] or 0.0)
                separacion = parcial if clave != "total" else parcial + c["lado"] * 3.0 * h
                if modelo is not None and (not fachada or clave == "total"):
                    separacion = modelo[3] if not fachada else parcial + modelo[3] - (c["tipica"] or 0.0)
                largo = math.dist(a, b)
                n = (-(b[1] - a[1]) / largo, (b[0] - a[0]) / largo)
                tramos.append((clave, a, b, (a[0] + n[0] * separacion, a[1] + n[1] * separacion)))
                if modelo is not None and modelo[0].dxf.get("text", "") not in ("", "<>"):
                    textos[clave] = modelo[0].dxf.text
            comun = {k: c["datos"][k] for k in ("cadena", "modo", "h", "total", "minimo", "nivel") if k in c["datos"]}
            self.pasos += comandos(documento.doc, tramos, c["p"], c["q"], comun, documento, textos)

    def do(self, document):
        hechos, completo = [], False
        try:
            for paso in self.pasos:
                paso.do(document)
                hechos.append(paso)
            completo = True
        finally:
            if not completo:
                for paso in reversed(hechos):
                    paso.undo(document)

    def undo(self, document):
        for paso in reversed(self.pasos):
            paso.undo(document)


class CotasReactor:
    """Después de cada orden, las cotas ligadas vuelven a medir la planta."""

    name = "arquitectura-cotas"

    def before(self, document):
        return estado(document)

    def react(self, document, state):
        pendientes = cambios(document, state)
        return SeguirMuros(document, pendientes) if pendientes else None
