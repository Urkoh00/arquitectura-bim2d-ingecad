# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: etiquetas que leen el elemento al que señalan (marca, medidas, capas) y lo siguen.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Etiquetas de carpinterías, muros y pilares.

Una etiqueta es un texto de IngeCAD (MTEXT) que guarda la identidad de su
elemento, qué dice de él y a qué punto señala. El contenido no se escribe a
mano: se lee del elemento. Tras cada orden, el reactor:

- la mueve con su elemento, si este se ha movido y ella no;
- vuelve a leer el contenido, salvo que el usuario haya escrito otro texto;
- la retira si se ha borrado el elemento, y enlaza la copia con su copia.

Todo entra en el mismo Deshacer que la orden que lo provocó.
"""
from __future__ import annotations

import math
import uuid
from copy import deepcopy

from core.commands import Command

from .architectural import guardar_datos_bim as _xdata, metadata, reenlazar
from .incidencias_ejecucion import ERRORES_DATOS

KIND = "arq_label"
GUIA = "arq_label_leader"
CAPA = "ARQ-ETIQUETAS"
COLOR = 2
GRUPO = "ARQETIQUETA_"
CLASES = ("opening", "wall", "column")
IGUAL = 1e-9


def _xy(entidad):
    punto = entidad.dxf.insert
    return (float(punto.x), float(punto.y))


def _numero(valor, decimales=2):
    return f"{valor:.{decimales}f}".replace(".", ",")


def _cm(valor):
    texto = f"{valor * 100:.1f}".replace(".", ",")
    return texto[:-2] if texto.endswith(",0") else texto


def texto_de(datos, detalle):
    """Lo que dice la etiqueta de un elemento. ``detalle``: además de la marca, sus medidas o sus capas."""
    clase = datos["kind"]
    if clase == "opening":
        marca = datos.get("mark") or "Sin marca"
        return f"{marca}\\P{_numero(datos['width'])} × {_numero(datos['height'])}" if detalle else marca
    if clase == "wall":
        nombre = datos.get("type_name") or datos.get("name") or "Muro"
        cabecera = f"{nombre} · {_cm(datos['thickness'])} cm"
        capas = datos.get("layers") or ()
        if not detalle:
            return cabecera
        if not capas:
            material = datos.get("material")
            return f"{cabecera}\\P{material}" if material and material != "Sin definir" else cabecera
        sentido = " (de fuera a dentro)" if datos.get("orden_capas") == "exterior-interior" else ""
        return "\\P".join([cabecera + sentido, *(f"{_cm(float(e))} {m}" for e, m in capas)])
    if datos.get("shape") == "steel":
        texto = str(datos.get("profile") or "Perfil metálico")
    elif datos.get("shape") in ("circ", "hex", "oct"):
        texto = f"Ø{_cm(2 * float(datos.get('radius') or 0))}"
    else:
        texto = f"{_cm(float(datos['width']))} × {_cm(float(datos['depth']))}"
    enlace = datos.get("grid_link") or {}
    if detalle and enlace.get("mark"):
        texto = f"{enlace['mark']}\\P{texto}"
    return texto


def ancla(entidad, datos, fraccion=0.5):
    """Punto al que señala la etiqueta. En un muro, a la fracción ``fraccion`` de su longitud."""
    if datos["kind"] == "column":
        return tuple(map(float, datos["center"][:2]))
    if datos["kind"] == "opening":
        a, b = (tuple(map(float, p)) for p in entidad.get_points("xy"))
        return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    muro = _muro(datos)
    return tuple(map(float, muro.point(fraccion * muro.length, (muro.lo + muro.hi) / 2)[:2]))


def _muro(datos):
    from .geom.junctions import walls_from_records
    return walls_from_records([(datos["id"], datos)])[0]


def fraccion_en(datos, punto):
    """Dónde cae un clic a lo largo del muro, de 0 a 1."""
    if datos["kind"] != "wall":
        return 0.5
    muro = _muro(datos)
    return min(1.0, max(0.0, muro.local(punto)[0] / muro.length))


def elementos(dibujo):
    """{id: (entidad, datos)} de lo que admite etiqueta."""
    return {m["id"]: (e, m) for e in dibujo.modelspace()
            if (m := metadata(e) or {}).get("kind") in CLASES and m.get("id")}


def etiquetas(dibujo):
    """[(entidad, datos)] de las etiquetas del modelo."""
    return [(e, m) for e in dibujo.modelspace().query("MTEXT") if (m := metadata(e) or {}).get("kind") == KIND]


def nivel_de(dibujo, datos, todos):
    """La planta en la que se ve el elemento."""
    if datos["kind"] != "opening":
        return datos.get("level_id")
    from .level_layers import opening_level
    muro = todos.get(datos.get("wall_id"))
    return opening_level(dibujo, datos, muro[1])["id"] if muro else None


def capa_para(dibujo, nivel):
    from .cotas import capa_de
    from .levels import load
    catalogo = load(dibujo)
    return capa_de(dibujo, nivel, CAPA) if catalogo.get("layer_managed") and len(catalogo["levels"]) > 1 else CAPA


def _media_caja(texto, altura):
    """Media anchura y media altura, aproximadas, de un texto de varias líneas."""
    filas = texto.split("\\P")
    return max(len(f) for f in filas) * altura * 0.40, len(filas) * altura * 0.83


def posicion_libre(entidad, datos, todos, altura, detalle=True):
    """(sitio, giro) de la etiqueta de una carpintería: junto al hueco, a lo largo del muro y
    del lado contrario al que abre."""
    centro = ancla(entidad, datos)
    muro = _muro(todos[datos["wall_id"]][1])
    _s, t = muro.local(centro)
    lado = -1.0 if float(datos.get("side", 1)) > 0 else 1.0
    cara = muro.hi if lado > 0 else muro.lo
    _ancho, alto = _media_caja(texto_de({**datos, "mark": datos.get("mark") or "V10"}, detalle), altura)
    separacion = abs(cara - t) + alto + 0.8 * altura
    a, b = (tuple(map(float, p)) for p in entidad.get_points("xy"))
    giro = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    giro = giro - 180.0 if giro > 90.0 + 1e-9 else giro + 180.0 if giro <= -90.0 + 1e-9 else giro
    return (centro[0] + muro.n[0] * lado * separacion, centro[1] + muro.n[1] * lado * separacion), giro


def cercania(datos, todos, altura):
    """Con el texto a menos de esto del elemento, la guía sobra."""
    if datos["kind"] == "opening":
        muro = todos.get(datos.get("wall_id"))
        return (float(muro[1]["thickness"]) / 2 if muro else 0.0) + 3.0 * altura
    if datos["kind"] == "column":
        return max(float(datos.get(k) or 0.0) for k in ("width", "depth", "radius")) / 2 + 1.2 * altura
    return 1.2 * altura


# --- dibujo ------------------------------------------------------------------
def _capa(dibujo, nombre, creadas):
    if nombre not in dibujo.layers:
        base = dibujo.layers.get(CAPA) if CAPA in dibujo.layers else None
        dibujo.layers.new(nombre, dxfattribs={"color": abs(base.dxf.color) if base is not None else COLOR})
        creadas.append(nombre)


def _crear(espacio, datos, texto, punto, capa, señal, clase, giro=0.0):
    # La lista de capas de un muro se alinea por el lado de su guía; lo demás va centrado.
    anclaje = 5 if clase != "wall" else 4 if punto[0] >= señal[0] else 6
    entidad = espacio.add_mtext(texto, dxfattribs={
        "layer": capa, "char_height": datos["h"], "insert": (*punto, 0.0), "attachment_point": anclaje,
        "rotation": giro})
    _xdata(espacio, entidad, datos)
    return entidad


def _crear_guia(espacio, entidad, datos, señal, cerca):
    """Línea con punta de flecha desde el elemento hasta el texto; nada si el texto está encima."""
    x, y = _xy(entidad)
    h = float(datos["h"])
    medio_ancho, medio_alto = _media_caja(entidad.text, h)
    dx, dy = x - señal[0], y - señal[1]
    largo = math.hypot(dx, dy)
    if largo <= IGUAL:
        return None
    if entidad.dxf.attachment_point == 5:
        # La línea para en el borde de la caja del texto, que puede estar girada.
        giro = math.radians(float(entidad.dxf.get("rotation", 0.0)))
        lx = abs(dx * math.cos(giro) + dy * math.sin(giro))
        ly = abs(dy * math.cos(giro) - dx * math.sin(giro))
        recorte = min((medio_ancho + 0.4 * h) / lx if lx > IGUAL else math.inf,
                      (medio_alto + 0.4 * h) / ly if ly > IGUAL else math.inf)
        fin = (x - dx * recorte, y - dy * recorte) if recorte < 1.0 else señal
    else:
        fin = (x + (-0.4 * h if entidad.dxf.attachment_point == 4 else 0.4 * h), y)
    dx, dy = fin[0] - señal[0], fin[1] - señal[1]
    largo = math.hypot(dx, dy)
    if largo < cerca:
        return None
    # Punta abierta en el mismo trazo: ala, punta, ala, punta y línea.
    ux, uy = dx / largo * 0.8 * h, dy / largo * 0.8 * h
    alas = [(señal[0] + ux + lado * 0.3 * uy, señal[1] + uy - lado * 0.3 * ux) for lado in (1, -1)]
    guia = espacio.add_lwpolyline([alas[0], señal, alas[1], señal, fin], format="xy",
                                  dxfattribs={"layer": entidad.dxf.layer})
    _xdata(espacio, guia, {"kind": GUIA, "schema": 1, "label_id": datos["id"]})
    return guia


def _agrupar(dibujo, entidad, guia):
    nombre = GRUPO + metadata(entidad)["id"]
    grupo = dibujo.groups.get(nombre) if nombre in dibujo.groups else dibujo.groups.new(nombre)
    grupo.set_data([entidad] if guia is None else [entidad, guia])


def _desagrupar(dibujo, ident):
    nombre = GRUPO + ident
    if nombre in dibujo.groups:
        dibujo.groups.get(nombre).clear()
        dibujo.groups.delete(nombre)


class Etiquetar(Command):
    """Crea etiquetas: ``[(id del elemento, punto del texto, giro, fracción, detalle)]``."""

    name = "ARQ ETIQUETA"
    needs_regen = True

    def __init__(self, filas, altura):
        self.filas, self.altura, self.hechas, self.capas = filas, altura, None, []

    def do(self, document):
        dibujo, espacio = document.doc, document.doc.modelspace()
        if self.hechas is None:
            todos = elementos(dibujo)
            self.hechas, completo = [], False
            try:
                for ident, punto, giro, fraccion, detalle in self.filas:
                    entidad, datos = todos[ident]
                    nivel = nivel_de(dibujo, datos, todos)
                    capa = capa_para(dibujo, nivel)
                    _capa(dibujo, capa, self.capas)
                    propios = {"kind": KIND, "schema": 1, "id": uuid.uuid4().hex, "target_id": ident,
                               "detail": bool(detalle), "f": fraccion, "h": self.altura}
                    señal = ancla(entidad, datos, fraccion)
                    texto = _crear(espacio, propios, texto_de(datos, detalle), punto, capa, señal, datos["kind"], giro)
                    self.hechas.append([texto, None])
                    self.hechas[-1][1] = _crear_guia(espacio, texto, propios, señal,
                                                      cercania(datos, todos, self.altura))
                completo = True
            finally:
                if not completo:
                    self.undo(document)
                    self.hechas = None
        else:
            for nombre in self.capas:
                _capa(dibujo, nombre, [])
            for par in self.hechas:
                for entidad in par:
                    reenlazar(espacio, entidad)
        for texto, guia in self.hechas:
            _agrupar(dibujo, texto, guia)
        document.dirty = True

    def undo(self, document):
        dibujo, espacio = document.doc, document.doc.modelspace()
        for texto, guia in self.hechas or ():
            _desagrupar(dibujo, metadata(texto)["id"])
            for entidad in (texto, guia):
                if entidad is not None and entidad.is_alive and entidad.dxf.owner is not None:
                    espacio.unlink_entity(entidad)
        _retirar_capas(dibujo, self.capas)
        document.dirty = True


def _retirar_capas(dibujo, nombres):
    for nombre in nombres:
        if nombre in dibujo.layers and not any(e.dxf.layer == nombre for e in dibujo.modelspace()):
            dibujo.layers.remove(nombre)


# --- seguimiento -------------------------------------------------------------
def _foto(dibujo):
    """Lo que había antes de la orden: cada etiqueta, su elemento y lo que decía de él."""
    lista = etiquetas(dibujo)
    if not lista:
        return None
    todos = elementos(dibujo)
    estado = {}
    for entidad, datos in lista:
        señalado = todos.get(datos.get("target_id"))
        estado[entidad.dxf.handle] = {
            "datos": datos, "insert": _xy(entidad),
            "ancla": ancla(*señalado, datos["f"]) if señalado else None,
            "texto": texto_de(señalado[1], datos["detail"]) if señalado else None}
    return {"etiquetas": estado, "ids": set(todos)}


def _copia_de(todos, conocidos, ident, desfase, insert, fraccion):
    """El elemento recién copiado de ``ident`` que guarda con la etiqueta el desfase de la original."""
    candidatos = [(math.dist(desfase, _resta(insert, ancla(e, m, fraccion))), i) for i, (e, m) in todos.items()
                  if i not in conocidos and m.get("copied_from") == ident]
    return min(candidatos)[1] if candidatos else None


def _resta(a, b):
    return (a[0] - b[0], a[1] - b[1])


def cambios(dibujo, antes):
    """[(entidad, datos, texto, inserción, señal)] que hay que poner al día, y [entidades] que sobran."""
    todos = elementos(dibujo)
    previas = antes["etiquetas"]
    originales = {v["datos"]["id"]: v for v in previas.values()}
    poner, quitar = [], []
    for entidad, datos in etiquetas(dibujo):
        insert = _xy(entidad)
        previa = previas.get(entidad.dxf.handle)
        nuevos = datos
        if previa is None:
            # Una copia: es otra etiqueta, y si se copió su elemento señala al nuevo.
            original = originales.get(datos["id"])
            nuevos = {**datos, "id": uuid.uuid4().hex}
            if original is not None and original["ancla"] is not None:
                otro = _copia_de(todos, antes["ids"], datos["target_id"],
                                 _resta(original["insert"], original["ancla"]), insert, datos["f"])
                if otro is not None:
                    nuevos["target_id"] = otro
        señalado = todos.get(nuevos.get("target_id"))
        if señalado is None:
            if previa is None or previa["ancla"] is not None:
                quitar.append(entidad)
            continue
        señal = ancla(*señalado, nuevos["f"])
        texto = texto_de(señalado[1], nuevos["detail"])
        if previa is not None:
            if previa["ancla"] is not None and math.dist(insert, previa["insert"]) <= IGUAL:
                movida = _resta(señal, previa["ancla"])
                insert = (insert[0] + movida[0], insert[1] + movida[1])
            propio = previa["texto"] is not None and entidad.text != previa["texto"]
            if propio:
                texto = entidad.text                  # lo escribió el usuario
            if (texto == entidad.text and math.dist(señal, previa["ancla"] or señal) <= IGUAL
                    and math.dist(insert, previa["insert"]) <= IGUAL and previa["ancla"] is not None):
                continue
        else:
            texto = entidad.text if original is not None and entidad.text != original["texto"] else texto
        poner.append((entidad, nuevos, texto, insert, señal))
    return poner, quitar


class SeguirElementos(Command):
    """Pone al día las etiquetas afectadas por la orden anterior."""

    name = "ARQ ETIQUETAS"
    needs_regen = True

    def __init__(self, antes):
        self.antes, self.plan, self.hecho = antes, None, None

    def _vigente(self):
        return self.plan is not None and all(e.is_alive for e, *_r in self.plan[0]) and all(
            e.is_alive for e in self.plan[1])

    def do(self, document):
        dibujo, espacio = document.doc, document.doc.modelspace()
        if not self._vigente():
            # Rehacer una copia crea entidades nuevas: el plan anterior ya no vale.
            self.plan = cambios(dibujo, self.antes)
        poner, quitar = self.plan
        self.hecho = {"textos": [], "retiradas": [], "guias": [], "capas": []}
        todos = elementos(dibujo)
        guias = {}
        for e in dibujo.modelspace().query("LWPOLYLINE"):
            m = metadata(e) or {}
            if m.get("kind") == GUIA:
                guias.setdefault(m["label_id"], []).append(e)
        tocadas = [metadata(e)["id"] for e, *_r in poner] + [metadata(e)["id"] for e in quitar]
        conservadas = set(self.antes["etiquetas"])
        for ident in dict.fromkeys(tocadas):
            copiada = all(e.dxf.handle not in conservadas for e, *_r in poner if metadata(e)["id"] == ident) and all(
                e.dxf.handle not in conservadas for e in quitar if metadata(e)["id"] == ident)
            lista = guias.get(ident, [])
            # La guía de la etiqueta original, si solo se ha tocado su copia, no se retira.
            for guia in (lista[1:] if copiada else lista):
                espacio.unlink_entity(guia)
                self.hecho["retiradas"].append(guia)
        for entidad in quitar:
            _desagrupar(dibujo, metadata(entidad)["id"])
            espacio.unlink_entity(entidad)
            self.hecho["retiradas"].append(entidad)
        for entidad, datos, texto, insert, señal in poner:
            self.hecho["textos"].append((entidad, deepcopy(metadata(entidad)), entidad.text,
                                         tuple(entidad.dxf.insert), entidad.dxf.layer))
            capa = capa_para(dibujo, nivel_de(dibujo, todos[datos["target_id"]][1], todos))
            _capa(dibujo, capa, self.hecho["capas"])
            entidad.text = texto
            entidad.dxf.insert = (*insert, 0.0)
            entidad.dxf.layer = capa
            _xdata(espacio, entidad, datos)
            guia = _crear_guia(espacio, entidad, datos, señal,
                               cercania(todos[datos["target_id"]][1], todos, float(datos["h"])))
            if guia is not None:
                self.hecho["guias"].append(guia)
            _agrupar(dibujo, entidad, guia)
        document.dirty = True

    def undo(self, document):
        dibujo, espacio = document.doc, document.doc.modelspace()
        for guia in self.hecho["guias"]:
            if guia.is_alive and guia.dxf.owner is not None:
                espacio.unlink_entity(guia)
        for entidad, datos, texto, insert, capa in self.hecho["textos"]:
            _desagrupar(dibujo, metadata(entidad)["id"])
            if entidad.is_alive:
                entidad.text = texto
                entidad.dxf.insert = insert
                entidad.dxf.layer = capa
                _xdata(espacio, entidad, datos)
        for entidad in self.hecho["retiradas"]:
            reenlazar(espacio, entidad)
        for entidad in espacio.query("MTEXT"):
            datos = metadata(entidad) or {}
            if datos.get("kind") == KIND and GRUPO + datos["id"] not in dibujo.groups:
                guia = next((e for e in espacio.query("LWPOLYLINE")
                             if (metadata(e) or {}).get("label_id") == datos["id"]), None)
                _agrupar(dibujo, entidad, guia)
        _retirar_capas(dibujo, self.hecho["capas"])
        document.dirty = True


class EtiquetasReactor:
    """Después de cada orden, las etiquetas vuelven a leer sus elementos."""

    name = "arquitectura-etiquetas"

    def before(self, document):
        try:
            return _foto(document.doc)
        except ERRORES_DATOS:
            return None                          # elemento ilegible: ARQVALIDAR lo señala

    def react(self, document, state):
        try:
            poner, quitar = cambios(document.doc, state)
        except ERRORES_DATOS:
            return None
        return SeguirElementos(state) if poner or quitar else None


# --- órdenes -----------------------------------------------------------------
def altura_texto(documento):
    """2,5 mm en el papel, a la escala de documentación."""
    from .parameters_arq import general_options
    return 0.0025 * float(general_options(documento)["escala"])


def etiquetar(ctx, filas, altura=None):
    """Etiqueta ``filas`` en un solo Deshacer, con las marcas de carpintería ya fijadas."""
    from . import memoria_modelo
    from .compat import require_document
    from .memoria_plano import planos
    from .transactions import ArchitecturalRegeneration, SafeArchitecturalCommand

    documento = require_document(ctx)
    todos = elementos(documento.doc)
    pasos = []
    if any(todos[f[0]][1]["kind"] == "opening" for f in filas):
        pasos.append(memoria_modelo.preparar(documento.doc)[1])
    pasos.append(Etiquetar(filas, altura or altura_texto(documento)))
    if any(datos["config"].get("rotulos") for _e, datos in planos(documento.doc)):
        pasos.append(ArchitecturalRegeneration())       # el rótulo automático cede ante la etiqueta
    ctx.execute(SafeArchitecturalCommand("ARQ ETIQUETA", pasos))


def con_etiqueta(dibujo):
    """Ids de los elementos que ya tienen etiqueta."""
    return {m["target_id"] for _e, m in etiquetas(dibujo)}


def pendientes(documento, nivel=None, altura=None, detalle=True):
    """Las carpinterías de la planta sin etiqueta: ``[(id, punto, giro, fracción)]``."""
    dibujo = documento.doc
    todos = elementos(dibujo)
    ya = con_etiqueta(dibujo)
    altura = altura or altura_texto(documento)
    salida = []
    for ident, (entidad, datos) in todos.items():
        if datos["kind"] != "opening" or ident in ya or datos.get("wall_id") not in todos:
            continue
        if nivel is not None and nivel_de(dibujo, datos, todos) != nivel:
            continue
        salida.append((ident, *posicion_libre(entidad, datos, todos, altura, detalle), 0.5))
    return salida

guardar_datos_bim = _xdata
