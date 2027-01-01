# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: COTAEXTERIOR: acota de una vez todo el contorno exterior de una planta, y lo mantiene al día.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Cotas exteriores de una planta completa.

Por cada lado del edificio, hasta tres filas de dentro afuera: los huecos con
sus esquinas, los quiebros de la fachada y el total. Un lado es todo lo que se
ve del edificio desde una dirección, aunque la fachada tenga entrantes: así las
tres filas son continuas y el total es el del lado entero.

Son cotas lineales nativas de IngeCAD en la capa de cotas de la planta. Cada
una guarda a qué fila pertenece; tras cada orden, si cambia el contorno, se
sustituyen solo las que ya no miden lo mismo. Como en COTAMUROS, no se repone
una cota borrada ni se toca una que el usuario haya cambiado a mano.
"""
from __future__ import annotations

import json
import math
import uuid

from core.commands import Command

from . import cotas
from .cotas_asociadas import APPID_COTA, IGUAL, CotaLigada as _CotaLigada
from .incidencias_ejecucion import ERRORES_ORDEN
from .incidencias_ejecucion import primero

MODO = "exterior"
FILAS = ("huecos", "quiebros", "total")
MISMA_DIRECCION = math.radians(0.5)
LADO_MINIMO = 0.50        # m: un chaflán o un pilar suelto no forman un lado
EN_LA_CARA = 2e-3         # m: la jamba pertenece a esa cara
DISTANCIA = 1.0           # m, de la fachada a la primera fila
TEXTO = 0.20              # m: 2 mm a escala 1:100


# --- geometría ---------------------------------------------------------------
def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def lados(anillo):
    """[{'u', 'n', 'caras': [(t0, t1, d)]}] de un contorno exterior, en sentido antihorario.

    ``u`` es la dirección del lado y ``n`` su normal hacia fuera; cada cara va de
    ``t0`` a ``t1`` a la distancia ``d``. Solo entran las caras que se ven desde fuera."""
    tramos = []
    for a, b in zip(anillo, anillo[1:] + anillo[:1]):
        largo = math.dist(a, b)
        if largo > 1e-9:
            tramos.append((a, b, ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo), largo))
    grupos = []
    for tramo in sorted(tramos, key=lambda t: -t[3]):
        grupo = next((g for g in grupos if _dot(g[0][2], tramo[2]) > 0 and abs(
            g[0][2][0] * tramo[2][1] - g[0][2][1] * tramo[2][0]) <= math.sin(MISMA_DIRECCION)), None)
        if grupo is None:
            grupos.append([tramo])
        else:
            grupo.append(tramo)
    salida = []
    for grupo in grupos:
        if sum(t[3] for t in grupo) < LADO_MINIMO:
            continue
        u = grupo[0][2]
        n = (u[1], -u[0])
        propios = {id(t) for t in grupo}
        cortes = []
        for t in sorted(_dot(p, u) for tramo in tramos for p in tramo[:2]):
            if not cortes or t - cortes[-1] > IGUAL:
                cortes.append(t)
        caras = []
        for t0, t1 in zip(cortes, cortes[1:]):
            medio, mejor = (t0 + t1) / 2, None
            for tramo in tramos:
                ta, tb = _dot(tramo[0], u), _dot(tramo[1], u)
                if abs(tb - ta) <= IGUAL or not min(ta, tb) < medio < max(ta, tb):
                    continue
                f = (medio - ta) / (tb - ta)
                d = _dot(tramo[0], n) * (1 - f) + _dot(tramo[1], n) * f
                if mejor is None or d > mejor[0]:
                    mejor = (d, id(tramo) in propios)
            if mejor is None or not mejor[1]:
                continue
            if caras and abs(caras[-1][2] - mejor[0]) <= cotas.MERGE and abs(caras[-1][1] - t0) <= IGUAL:
                caras[-1] = (caras[-1][0], t1, caras[-1][2])
            else:
                caras.append((t0, t1, mejor[0]))
        if sum(t1 - t0 for t0, t1, _d in caras) >= LADO_MINIMO:
            salida.append({"u": u, "n": n, "caras": caras})
    return salida


def _jambas(lado, huecos):
    """Parámetros de las jambas que dan a las caras de ``lado``."""
    salida = []
    for cara in huecos:                              # (jamba, jamba) en una cara del muro
        ts = [_dot(p, lado["u"]) for p in cara]
        ds = [_dot(p, lado["n"]) for p in cara]
        for t0, t1, d in lado["caras"]:
            if all(abs(x - d) <= EN_LA_CARA for x in ds) and min(ts) >= t0 - 1e-6 and max(ts) <= t1 + 1e-6:
                salida += [(t, d) for t in ts]
    return salida


def _ordenar(puntos, minimo):
    """Puntos (t, d) de izquierda a derecha, sin repetir: manda el más saliente."""
    salida = []
    for t, d in sorted(puntos):
        if salida and t - salida[-1][0] < cotas.MERGE:
            if d > salida[-1][1]:
                salida[-1] = (salida[-1][0], d)
            continue
        salida.append((t, d))
    if minimo > 0 and len(salida) > 2:
        profundidad = {t: d for t, d in salida}
        salida = [(t, profundidad[t]) for t, _cero in cotas.thin_out([(t, 0.0) for t, _d in salida], minimo)]
    return salida


def cadenas_de_lado(lado, huecos, distancia, altura, con_huecos=True, minimo=0.0):
    """[{'fila', 'a', 'b', 'base', 'u'}]: las cotas de un lado, de dentro afuera."""
    esquinas = _ordenar([(t, d) for t0, t1, d in lado["caras"] for t in (t0, t1)], 0.0)
    jambas = _jambas(lado, huecos) if con_huecos else []
    filas = []
    if jambas:
        filas.append(("huecos", _ordenar([(t, d) for t, d in esquinas] + jambas, minimo)))
    if len(esquinas) > 2:
        filas.append(("quiebros", _ordenar(esquinas, minimo)))
    filas.append(("total", [esquinas[0], esquinas[-1]]))
    saliente = max(d for _t0, _t1, d in lado["caras"])
    u, n = lado["u"], lado["n"]

    def punto(t, d):
        return (u[0] * t + n[0] * d, u[1] * t + n[1] * d)

    salida, anteriores = [], None
    for fila, puntos in filas:
        if len(puntos) < 2 or (anteriores is not None and [p[0] for p in puntos] == [p[0] for p in anteriores]):
            continue                                        # repetiría la fila de dentro
        linea = saliente + distancia + 3.0 * altura * len({s["fila"] for s in salida})
        for (ta, da), (tb, db) in zip(puntos, puntos[1:]):
            salida.append({"fila": fila, "a": punto(ta, da), "b": punto(tb, db), "base": punto(ta, linea), "u": u})
        anteriores = puntos
    return salida


# --- lectura del dibujo ------------------------------------------------------
def planta(dibujo, nivel):
    """(contornos exteriores, huecos) de una planta. Cada hueco da dos caras: ((x, y), (x, y))."""
    from .exchange import read_model
    from .geom import junctions as J
    from .geom import spaces as SP
    from .geom.bands import solve_records
    from .level_layers import opening_level
    from .levels import load

    registros, pilares, huecos, _incidencias = read_model(dibujo, strict=False)
    red = solve_records(registros, pilares)
    if nivel is not None:
        cota = primero((v["elevation"] for v in load(dibujo)["levels"] if v["id"] == nivel), "el nivel no figura en el catálogo de niveles")
        red = SP.network_at(red, cota + 1e-7)
    anillos = [exterior for exterior, _patios in SP.components(red)]
    anillos = [a for a in anillos if not any(a is not otro and SP.punto_interior(a[0], otro) for otro in anillos)]
    muros = {m.id: m for m in J.walls_from_records(registros)}
    datos = dict(registros)
    caras = []
    for hueco in huecos:
        muro = muros.get(hueco.get("wall_id"))
        if muro is None or muro.curved or hueco.get("cabinet"):
            continue
        if nivel is not None and opening_level(dibujo, hueco, datos[muro.id])["id"] != nivel:
            continue
        s0 = float(hueco["offset"])
        s1 = s0 + float(hueco["width"])
        caras += [(muro.point(s0, t), muro.point(s1, t)) for t in (muro.lo, muro.hi)]
    return anillos, caras


def calcular(dibujo, nivel, distancia=DISTANCIA, altura=TEXTO, con_huecos=True, minimo=0.0):
    """Todas las cotas exteriores de la planta."""
    anillos, huecos = planta(dibujo, nivel)
    return [c for anillo in anillos for lado in lados(anillo)
            for c in cadenas_de_lado(lado, huecos, distancia, altura, con_huecos, minimo)]


# --- cotas del dibujo --------------------------------------------------------
def leer(cota):
    """Los datos de una cota exterior, o None."""
    if cota.dxftype() != "DIMENSION" or not cota.has_xdata(APPID_COTA):
        return None
    try:
        datos = json.loads("".join(str(t.value) for t in cota.get_xdata(APPID_COTA) if t.code == 1000))
        return datos if datos.get("v") == 1 and datos["modo"] == MODO and datos["fila"] in FILAS else None
    except (ValueError, KeyError, AttributeError):
        return None


def puestas(dibujo):
    """[(entidad, datos, a, b, línea)] de las cotas exteriores del modelo."""
    salida = []
    for cota in dibujo.modelspace().query("DIMENSION"):
        datos = leer(cota)
        if datos is not None:
            a, b, linea = (tuple(map(float, cota.dxf.get(k)))[:2] for k in ("defpoint2", "defpoint3", "defpoint"))
            salida.append((cota, datos, a, b, linea))
    return salida


def _es(cota, a, b, fila):
    return cota["fila"] == fila and (
        (math.dist(cota["a"], a) <= IGUAL and math.dist(cota["b"], b) <= IGUAL)
        or (math.dist(cota["a"], b) <= IGUAL and math.dist(cota["b"], a) <= IGUAL))


def _orden(documento, cota, comun, desplazamiento=0.0):
    """La orden nativa que dibuja una cota, con sus datos."""
    from core import actions
    from .presentacion import anulaciones_cota

    u = cota["u"]
    n = (u[1], -u[0])
    base = (cota["base"][0] + n[0] * desplazamiento, cota["base"][1] + n[1] * desplazamiento)
    angulo = math.degrees(math.atan2(u[1], u[0]))
    angulo = angulo - 180.0 if angulo > 90.0 + 1e-9 else angulo + 180.0 if angulo <= -90.0 + 1e-9 else angulo
    anulaciones = anulaciones_cota(documento)

    def crear(espacio, _documento):
        return espacio.add_linear_dim(base=base, p1=cota["a"], p2=cota["b"], angle=angulo,
                                      dimstyle=cotas.DIM_STYLE, override=dict(anulaciones))

    orden = actions.AddDimensionCommand(crear)
    orden.layer = cotas.capa_de(documento.doc, comun.get("nivel"))
    return _CotaLigada(orden, {"v": 1, "modo": MODO, **comun, "fila": cota["fila"]})


def _comun(nivel, distancia, altura, con_huecos, minimo, cadena=None):
    return {"cadena": cadena or uuid.uuid4().hex[:12], "h": altura, "dist": distancia, "huecos": bool(con_huecos),
            "minimo": minimo, **({"nivel": nivel} if nivel is not None else {})}


def acotar(ctx, distancia=DISTANCIA, altura=TEXTO, con_huecos=True):
    """Acota la planta activa en un solo Deshacer; sustituye las cotas exteriores que ya tuviera.

    Devuelve (cotas dibujadas, cotas sustituidas)."""
    from core.actions import EraseCommand
    from .compat import require_document
    from .parameters_arq import general_options
    from .transactions import SafeArchitecturalCommand

    documento = require_document(ctx)
    nivel = cotas.nivel_de_trabajo(documento)
    minimo = float(general_options(documento)["cota_minima"])
    nuevas = calcular(documento.doc, nivel, distancia, altura, con_huecos, minimo)
    if not nuevas:
        raise ValueError("la planta activa no tiene muros rectos que acotar")
    viejas = [c[0] for c in puestas(documento.doc) if c[1].get("nivel") == nivel]
    comun = _comun(nivel, distancia, altura, con_huecos, minimo)
    pasos = [EraseCommand(viejas)] if viejas else []
    pasos.append(cotas.EstablecerEstiloCotas(altura, cotas.capa_de(documento.doc, nivel)))
    pasos += [_orden(documento, c, comun) for c in nuevas]
    ctx.execute(SafeArchitecturalCommand("ARQ COTAS EXTERIORES", pasos))
    return len(nuevas), len(viejas)


# --- seguimiento -------------------------------------------------------------
def _calcular_para(documento, nivel, datos, bordes):
    """Las cotas de una planta, sin repetir el cálculo mientras no cambie su contorno."""
    clave = (nivel, float(datos["dist"]), float(datos["h"]), bool(datos["huecos"]), float(datos.get("minimo") or 0.0))
    memoria = getattr(documento, "_arq_cotas_exteriores", None)
    if memoria is None:
        memoria = documento._arq_cotas_exteriores = {}
    guardado = memoria.get(clave)
    if guardado is None or guardado[0] != bordes:
        guardado = memoria[clave] = (bordes, calcular(documento.doc, *clave))
    return guardado[1]


class CotasExterioresReactor:
    """Después de cada orden, las cotas exteriores vuelven a medir su planta."""

    name = "arquitectura-cotas-exteriores"

    def before(self, document):
        if APPID_COTA not in document.doc.appids:
            return None
        por_planta = {}
        for cota in puestas(document.doc):
            por_planta.setdefault(cota[1].get("nivel"), []).append(cota)
        estado = {}
        for nivel, lista in por_planta.items():
            bordes = cotas.outline_edges(document.doc, nivel)
            try:
                antes = _calcular_para(document, nivel, lista[0][1], bordes)
            except ERRORES_ORDEN:
                continue                         # planta ilegible: esas cotas quedan como estén
            # Una cota calculada que no está es una que el usuario borró o cambió.
            estan = [any(_es(c, a, b, d["fila"]) for _e, d, a, b, _l in lista) for c in antes]
            estado[nivel] = {"bordes": bordes, "datos": lista[0][1], "antes": antes, "estan": estan}
        return estado or None

    def react(self, document, state):
        pasos = []
        ahora = None
        for nivel, previo in state.items():
            bordes = cotas.outline_edges(document.doc, nivel)
            if bordes == previo["bordes"]:
                continue
            if ahora is None:
                ahora = puestas(document.doc)
            lista = [c for c in ahora if c[1].get("nivel") == nivel]
            nuevas = _calcular_para(document, nivel, previo["datos"], bordes) if lista else []
            if not nuevas:
                continue                         # sin edificio que medir, o cotas ya retiradas
            pasos += _sustituir(document, previo, lista, nuevas)
        return SeguirContorno(pasos) if pasos else None


def _sustituir(documento, previo, lista, nuevas):
    from core.actions import EraseCommand

    antes, estan = previo["antes"], previo["estan"]
    datos = previo["datos"]
    comun = {k: datos[k] for k in ("cadena", "h", "dist", "huecos", "minimo", "nivel") if k in datos}
    quitar, corridas = [], []
    for entidad, propios, a, b, linea in lista:
        if any(_es(c, a, b, propios["fila"]) for c in nuevas):
            continue
        vieja = next((c for c in antes if _es(c, a, b, propios["fila"])), None)
        if vieja is None:
            continue                             # la cambió el usuario: es suya
        quitar.append(entidad)
        n = (vieja["u"][1], -vieja["u"][0])
        corridas.append((vieja, _dot(linea, n) - _dot(vieja["base"], n)))
    dibujar = []
    for nueva in nuevas:
        if any(_es(nueva, a, b, d["fila"]) for _e, d, a, b, _l in lista):
            continue
        if any(not esta and _es(vieja, nueva["a"], nueva["b"], nueva["fila"]) for vieja, esta in zip(antes, estan)):
            continue                             # el usuario borró esa cota
        # Si el usuario apartó la fila, la cota nueva nace en la misma línea.
        corrida = next((x for vieja, x in corridas if vieja["fila"] == nueva["fila"]
                        and _dot(vieja["u"], nueva["u"]) > math.cos(MISMA_DIRECCION)), 0.0)
        dibujar.append(_orden(documento, nueva, comun, corrida if abs(corrida) > IGUAL else 0.0))
    return ([EraseCommand(quitar)] if quitar else []) + dibujar


class SeguirContorno(Command):
    """Retira las cotas que ya no miden el edificio y dibuja las nuevas."""

    name = "ARQ COTAS EXTERIORES"
    needs_regen = True

    def __init__(self, pasos):
        self.pasos = pasos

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

CotaLigada = _CotaLigada
