# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: VERTPOLY / VERTICES: parcela con cuadro de coordenadas, edición de sus
#   vértices y validación gráfica frente a la parcela catastral y las colindantes.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Orden del parcelario (cálculo en ``parcelario.py``; ficha en ``parcelario_ficha.py``).

Designe la polilínea cerrada de la parcela y, si quiere, las de sus
colindantes (por ejemplo, las del DXF de la Sede del Catastro insertado en el
dibujo). Con ventana se abre la ficha: tabla de vértices editable, figura,
validación gráfica, importación del GML catastral y exportación del GML de la
parcela. Aceptar cambia los vértices de la polilínea (o la crea), guarda su
referencia y, si se pide, numera los vértices y coloca el cuadro de
coordenadas: todo en un solo paso de Deshacer. Sin ventana, la orden informa
por la línea de órdenes. -VERTPOLY conserva el trazado punto a punto.
"""
import json

from core.commands import Command
from tools.base import Tool

from .transactions import SafeArchitecturalCommand

from . import parcelario as PA

APPID = "ARQPARCELA"
CAPA_PARCELA = "ARQ-PARCELA"
CAPA_CATASTRO = "ARQ-CATASTRO"
CAPA_COORD = "ARQ-COORD"
COLORES = {CAPA_PARCELA: 5, CAPA_CATASTRO: 8, CAPA_COORD: 3}


def anillo_de(entidad):
    """Vértices de una polilínea cerrada, o None si la entidad no lo es."""
    tipo = entidad.dxftype()
    if tipo == "LWPOLYLINE":
        if not entidad.closed:
            return None
        puntos = list(entidad.get_points("xyb"))
        if any(abs(b) > 0 for _x, _y, b in puntos):
            raise ValueError("La parcela tiene arcos; descompóngalos en lados rectos")
        return PA.limpiar([(x, y) for x, y, _b in puntos])
    if tipo == "POLYLINE" and entidad.is_2d_polyline:
        if not entidad.is_closed:
            return None
        return PA.limpiar([(v.dxf.location[0], v.dxf.location[1]) for v in entidad.vertices])
    return None


def datos_de(entidad):
    """Referencia catastral, sistema y superficie catastral guardados en la parcela."""
    if entidad is None or not entidad.has_xdata(APPID):
        return {}
    texto = "".join(t.value for t in entidad.get_xdata(APPID) if t.code == 1000)
    try:
        datos = json.loads(texto)
    except ValueError:
        return {}
    return datos if isinstance(datos, dict) else {}


class AsegurarCapa(Command):
    """Crea la capa si falta; Deshacer la retira si la creó y quedó vacía."""

    name = "ARQ capa de parcelario"

    def __init__(self, capa, color=None):
        self.capa = capa
        self.color = COLORES.get(capa, 7) if color is None else color
        self.creada = False

    def do(self, document):
        if self.capa not in document.doc.layers:
            document.doc.layers.new(self.capa, dxfattribs={"color": self.color})
            self.creada = True

    def undo(self, document):
        capas = document.doc.layers
        if self.creada and self.capa in capas and not any(
                e.dxf.layer == self.capa for e in document.doc.modelspace()):
            capas.remove(self.capa)
        self.creada = False


class GuardarParcela(Command):
    """Vértices y datos de la parcela; crea la polilínea si no existía.
    Deshacer devuelve los vértices, los datos y la existencia anteriores."""

    name = "ARQ parcela"

    def __init__(self, entidad, anillo, datos):
        self.entidad = entidad
        self.anillo = list(anillo)
        self.datos = dict(datos)
        self.creada = entidad is None
        self.antes = None

    def _escribir(self, document, anillo, datos):
        if APPID not in document.doc.appids:
            document.doc.appids.new(APPID)
        self.entidad.set_points([(x, y) for x, y in anillo], format="xy")
        self.entidad.closed = True
        self.entidad.set_xdata(APPID, [(1000, json.dumps(datos, ensure_ascii=False))])

    def do(self, document):
        espacio = document.doc.modelspace()
        if self.creada:
            if self.entidad is None:
                self.entidad = espacio.add_lwpolyline(self.anillo, close=True,
                                                      dxfattribs={"layer": CAPA_PARCELA})
            elif self.entidad.dxf.get("owner") is None:
                espacio.add_entity(self.entidad)
        elif self.antes is None:
            self.antes = (list(self.entidad.get_points("xyseb")), self.entidad.closed,
                          datos_de(self.entidad) if self.entidad.has_xdata(APPID) else None)
        self._escribir(document, self.anillo, self.datos)
        document.dirty = True

    def undo(self, document):
        if self.creada:
            document.doc.modelspace().unlink_entity(self.entidad)
        else:
            puntos, cerrada, datos = self.antes
            self.entidad.set_points(puntos, format="xyseb")
            self.entidad.closed = cerrada
            if datos is None:
                self.entidad.discard_xdata(APPID)
            else:
                self.entidad.set_xdata(APPID, [(1000, json.dumps(datos, ensure_ascii=False))])
        document.dirty = True


class Entidades(Command):
    """Añade entidades auxiliares (números, cuadro, parcelas catastrales)."""

    name = "ARQ cuadro de coordenadas"

    def __init__(self, fabricas):
        self.fabricas = list(fabricas)
        self.entidades = []

    def do(self, document):
        espacio = document.doc.modelspace()
        if self.entidades:
            for entidad in self.entidades:
                espacio.add_entity(entidad)
        else:
            self.entidades = [fabrica(espacio) for fabrica in self.fabricas]
        document.dirty = True

    def undo(self, document):
        espacio = document.doc.modelspace()
        for entidad in self.entidades:
            espacio.unlink_entity(entidad)
        document.dirty = True


def fabricas_cuadro(anillo, origen, altura):
    """Números de vértice y cuadro de coordenadas (Nº, X, Y, lado) en ARQ-COORD."""
    import math

    fabricas = []
    cx = sum(x for x, _y in anillo) / len(anillo)
    cy = sum(y for _x, y in anillo) / len(anillo)
    for numero, (x, y) in enumerate(anillo, start=1):
        largo = math.hypot(x - cx, y - cy) or 1.0
        separacion = 1.5 * altura
        posicion = (x + separacion * (x - cx) / largo, y + separacion * (y - cy) / largo)
        fabricas.append(lambda e, p=posicion, n=numero: e.add_text(
            str(n), dxfattribs={"layer": CAPA_COORD, "height": altura, "insert": p}))
        fabricas.append(lambda e, c=(x, y): e.add_circle(
            c, altura / 4, dxfattribs={"layer": CAPA_COORD}))
    columnas = (0.0, 4 * altura, 14 * altura, 24 * altura, 31 * altura)
    filas = [("Nº", "X", "Y", "Lado")] + [
        (str(n), f"{x:.3f}", f"{y:.3f}", f"{lado:.3f}") for n, x, y, lado in PA.cuadro(anillo)]
    paso = 1.8 * altura
    x0, y0 = origen
    for k, fila in enumerate(filas):
        base = y0 - (k + 1) * paso
        for columna, texto in zip(columnas, fila):
            fabricas.append(lambda e, t=texto, p=(x0 + columna + altura / 2, base + altura / 3): e.add_text(
                t, dxfattribs={"layer": CAPA_COORD, "height": altura, "insert": p}))
    for k in range(len(filas) + 1):
        y = y0 - k * paso
        fabricas.append(lambda e, y=y: e.add_line((x0, y), (x0 + columnas[-1], y),
                                                  dxfattribs={"layer": CAPA_COORD}))
    for columna in columnas:
        fabricas.append(lambda e, x=x0 + columna: e.add_line(
            (x, y0), (x, y0 - len(filas) * paso), dxfattribs={"layer": CAPA_COORD}))
    fabricas.append(lambda e: e.add_text(
        f"Superficie {PA.superficie(anillo):.2f} m²  ·  perímetro {PA.perimetro(anillo):.2f} m",
        dxfattribs={"layer": CAPA_COORD, "height": altura,
                    "insert": (x0, y0 - (len(filas) + 1) * paso)}))
    return fabricas


def orden(entidad, resultado):
    """Un solo paso de Deshacer con todo lo que pide la ficha."""
    anillo = PA.limpiar(resultado["anillo"])
    if len(anillo) < 3:
        raise ValueError("La parcela necesita al menos tres vértices distintos")
    datos = {k: resultado[k] for k in ("referencia", "epsg", "superficie_catastral")
             if resultado.get(k) not in (None, "")}
    pasos = [AsegurarCapa(CAPA_PARCELA), GuardarParcela(entidad, anillo, datos)]
    catastrales = [p["anillo"] for p in resultado.get("dibujar_catastrales", ()) if len(p["anillo"]) >= 3]
    if catastrales:
        pasos += [AsegurarCapa(CAPA_CATASTRO), Entidades(
            lambda e, a=a: e.add_lwpolyline(a, close=True, dxfattribs={"layer": CAPA_CATASTRO})
            for a in catastrales)]
    if resultado.get("cuadro"):
        xs = [x for x, _y in anillo]
        ys = [y for _x, y in anillo]
        altura = max(0.2, min(2.0, (max(max(xs) - min(xs), max(ys) - min(ys))) / 60))
        origen = resultado.get("origen_cuadro") or (max(xs) + 4 * altura, max(ys))
        pasos += [AsegurarCapa(CAPA_COORD), Entidades(fabricas_cuadro(anillo, origen, altura))]
    return SafeArchitecturalCommand("ARQ parcela y coordenadas", pasos)


def informe(anillo, comprobaciones):
    lineas = [f"{n:>3}  X {x:.3f}  Y {y:.3f}  lado {lado:.3f} m" for n, x, y, lado in PA.cuadro(anillo)]
    marca = {"error": "✗", "aviso": "!", "correcto": "✓"}
    return lineas + [f"{marca[c['nivel']]} {c['texto']}" for c in comprobaciones]


class ParcelaTool(Tool):
    name = "VERTPOLY"
    wants_selection = True

    def start(self):
        self.name = type(self).name

    def selection_prompt(self):
        return (f"{self.name}: designe la polilínea cerrada de la parcela y, si quiere, las "
                "colindantes (Intro sin designar: escribir sus coordenadas):")

    def on_selection(self, entidades):
        from .bim_dialogs import available

        cerradas = []
        for entidad in entidades:
            try:
                anillo = anillo_de(entidad)
            except ValueError as error:
                self.ctx.echo(f"{self.name}: {error}")
                continue
            if anillo is not None and len(anillo) >= 3:
                cerradas.append((entidad, anillo))
        # La parcela es la que ya lo era (capa o datos); si no, la primera designada.
        cerradas.sort(key=lambda par: not (par[0].dxf.layer == CAPA_PARCELA or datos_de(par[0])))
        if not available(self.ctx):
            if not cerradas:
                self.ctx.echo(f"{self.name}: designe una polilínea cerrada "
                              "(o use -VERTPOLY para dibujarla punto a punto).")
            else:
                entidad, anillo = cerradas[0]
                datos = datos_de(entidad)
                comprobaciones = PA.validar(
                    anillo, superficie_catastral=datos.get("superficie_catastral"),
                    colindantes=[a for _e, a in cerradas[1:]])
                for linea in informe(anillo, comprobaciones):
                    self.ctx.echo(linea)
            self.ctx.finish()
            return
        from .parcelario_ficha import ficha

        resultado = ficha(self.ctx, cerradas)
        if resultado is not None:
            entidad = resultado.pop("entidad")
            try:
                self.ctx.execute(orden(entidad, resultado))
            except ValueError as error:
                self.ctx.echo(f"{self.name}: {error}")
            else:
                self.ctx.echo(f"{self.name}: parcela de {len(PA.limpiar(resultado['anillo']))} "
                              f"vértices, {PA.superficie(PA.limpiar(resultado['anillo'])):.2f} m².")
        self.ctx.finish()

    def on_enter(self):
        self.ctx.finish()


class VerticesParcelaTool(ParcelaTool):
    name = "VERTICES"
