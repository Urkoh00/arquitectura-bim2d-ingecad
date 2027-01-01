# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ventanas de tejado y buhardillas en planta: su dibujo y cómo siguen a Mover, Copiar y Borrar.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""El dibujo en planta de las piezas de una cubierta.

Los datos están en la cubierta. Cada pieza se dibuja con un **portador** (el
contorno de su hueco) y unos detalles, agrupados aparte del resto de la
cubierta para poder designar la pieza sola. Tras cada orden, lo que se haya
hecho con el portador pasa a los datos:

- movido o girado, la pieza va al nuevo punto;
- copiado, nace otra pieza igual;
- borrado, la pieza se quita.

``openings_drawn`` guarda qué portadores se dibujaron y con qué cubierta: en
una copia de la cubierta, que aún no tiene los suyos, no falta ninguno.
"""
from __future__ import annotations
from .indice_orden import entidades as entidades_de_orden

import math
import uuid

from . import cubiertas_huecos as H
from .architectural import guardar_datos_bim as _xdata, metadata
from .geom.soldadura import TOLERANCIA

PIEZA = "roof_opening"
DETALLE = "roof_opening_detail"
DERIVADOS = (PIEZA, DETALLE)
DIBUJADAS = "openings_drawn"
CAPA = "ARQ-CUB-VENTANAS"
COLOR = 4
SIN_ABRIR = 1            # rojo: no cabe donde está


def _punto(portador, datos, marcos):
    """Punto del dibujo en el que está ahora el portador. ``marcos``: lo que acaba de hacer
    el anfitrión con cada entidad, si se conoce."""
    from .frame import Affine, read_frame

    marco = marcos.get(portador.dxf.handle) or read_frame(portador)
    return tuple(Affine(marco).point(datos["anchor"])) if marco is not None else tuple(datos["anchor"])


def _en_dibujo(modelo, pieza):
    return tuple(modelo["origin_xy"][i] + pieza["xy"][i] for i in (0, 1))


def portadores(filas):
    """{id de cubierta: [(portador, datos)]}, del más antiguo al más nuevo."""
    salida = {}
    for entidad, datos in sorted(filas, key=lambda f: int(f[0].dxf.handle, 16)):
        if datos.get("kind") == PIEZA:
            salida.setdefault(datos.get("roof_id"), []).append((entidad, datos))
    return salida


def reconciliar(entidad, anterior, modelo, propios, de_copias, marcos):
    """La cubierta con lo que el usuario ha hecho a sus portadores.

    ``de_copias``: puntos del dibujo de las piezas de las cubiertas copiadas de
    esta; un portador que está ahí es de la copia, no otra pieza."""
    if not H.lista(modelo) and not propios:
        return modelo
    dibujadas = anterior.get(DIBUJADAS) or {}
    suyas = set(dibujadas.get("ids") or ()) if dibujadas.get("handle") == entidad.dxf.handle else set()
    por_id = {}
    for portador, datos in propios:
        por_id.setdefault(datos["opening_id"], []).append((portador, datos))
    local = lambda punto: [punto[i] - modelo["origin_xy"][i] for i in (0, 1)]
    salida = []
    for pieza in H.lista(modelo):
        encontrados = por_id.get(pieza["id"], [])
        if not encontrados:
            if pieza["id"] not in suyas:
                salida.append(pieza)
            continue
        original, *copias = encontrados
        punto = _punto(*original, marcos)
        if math.dist(punto, original[1]["anchor"]) > TOLERANCIA and math.dist(punto, _en_dibujo(modelo, pieza)) > TOLERANCIA:
            pieza = {**pieza, "xy": local(punto)}
        salida.append(pieza)
        for copia in copias:
            punto = _punto(*copia, marcos)
            if not any(math.dist(punto, otro) <= TOLERANCIA for otro in de_copias):
                salida.append({**pieza, "id": uuid.uuid4().hex, "xy": local(punto)})
    nuevo = {**modelo, H.CLAVE: salida}
    if salida != H.lista(modelo) and nuevo.get("structure"):
        from .cubiertas import resolver

        nuevo = resolver(nuevo)                      # los pares se cortan en otro sitio
    if not salida:
        nuevo.pop(H.CLAVE)
        nuevo.pop(DIBUJADAS, None)
        return nuevo
    nuevo[DIBUJADAS] = {"handle": entidad.dxf.handle, "ids": [p["id"] for p in salida]}
    return nuevo


def avisos(modelo):
    """Textos de las piezas que no caben donde están."""
    return [f"{H.nombre(pieza)}: {motivo}. No se abre ni se exporta"
            for pieza, _s, _t, motivo in H.resolver(modelo) if motivo]


def avisos_dibujo(dibujo, omitir=()):
    """[(entidad, texto)]: piezas que no caben y barras que quedan sin apoyo en sus huecos."""
    salida = []
    for entidad in entidades_de_orden(dibujo):
        datos = metadata(entidad) or {}
        if entidad.dxf.handle in omitir or datos.get("kind") != "roof" or not datos.get(H.CLAVE):
            continue
        nombre = datos.get("name") or "Cubierta"
        salida += [(entidad, f"{nombre}: {aviso}") for aviso in avisos(datos)]
        if (datos.get("structure") or {}).get("enabled"):
            from .cubiertas_estructura import pares_sin_brochal

            sueltos = pares_sin_brochal(datos)
            if sueltos:
                salida.append((entidad, f"{nombre}: {len(sueltos)} pares se interrumpen en ventanas o buhardillas sin "
                               "brochal que los recoja; active los brochales o deje un par entero a cada lado"))
    return salida


def dibujar(espacio, fuente, modelo, elevacion):
    """Portadores y detalles de las piezas de una cubierta."""
    from .frame import set_frame
    from .memoria_plano import escala_rotulos

    creadas = []
    base = elevacion + modelo["base_offset"]
    for pieza, _sitio, trazado, motivo in H.resolver(modelo):
        comun = {"schema": 1, "roof_id": modelo["id"], "level_id": modelo["level_id"], "derived": True, "opening_id": pieza["id"]}
        x, y = _en_dibujo(modelo, pieza)
        atributos = {"layer": CAPA, **({"color": SIN_ABRIR} if motivo else {})}
        if motivo:
            lado = pieza["width"] / 2
            contorno = [(x - lado, y - lado), (x + lado, y - lado), (x + lado, y + lado), (x - lado, y + lado)]
            detalles = [([contorno[0], contorno[2]], False), ([contorno[1], contorno[3]], False)]
        else:
            llevar = lambda anillo: [(p[0] + modelo["origin_xy"][0], p[1] + modelo["origin_xy"][1]) for p in anillo]
            contorno = llevar(trazado["hueco"])
            detalles = [(llevar(a), cerrado) for a, cerrado in trazado["planta"] if a is not trazado["hueco"]]
        portador = espacio.add_lwpolyline(contorno, close=True, dxfattribs={**atributos, "elevation": base})
        _xdata(espacio, portador, {**comun, "kind": PIEZA, "id": uuid.uuid4().hex, "anchor": [x, y]})
        set_frame(portador)
        creadas.append(portador)
        for anillo, cerrado in detalles:
            trazo = espacio.add_lwpolyline(anillo, close=cerrado, dxfattribs={**atributos, "elevation": base})
            creadas.append(_xdata(espacio, trazo, {**comun, "kind": DETALLE}))
        if pieza.get("mark") and not motivo and (escala := escala_rotulos(espacio.doc)):
            rotulo = espacio.add_text(pieza["mark"], dxfattribs={"layer": CAPA, "height": 0.0025 * escala})
            rotulo.dxf.insert = (x, y, base)
            creadas.append(_xdata(espacio, rotulo, {**comun, "kind": DETALLE, "role": "mark"}))
    return creadas


def grupos(entidades):
    """{id de pieza: entidades} para designar cada pieza sola."""
    salida = {}
    for entidad in entidades:
        datos = metadata(entidad) or {}
        if datos.get("kind") in DERIVADOS:
            salida.setdefault(datos["opening_id"], []).append(entidad)
    return salida


def pieza_de(documento, entidad):
    """(cubierta, id de pieza) de un dibujo de ventana o buhardilla, o (None, None)."""
    datos = metadata(entidad) or {} if entidad is not None else {}
    if datos.get("kind") not in DERIVADOS:
        return None, None
    for otra in documento.doc.modelspace():
        registro = metadata(otra) or {}
        if registro.get("kind") == "roof" and registro.get("id") == datos["roof_id"]:
            return otra, datos["opening_id"]
    return None, None

guardar_datos_bim = _xdata


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
posicion_pieza_en_dibujo = _en_dibujo
