# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: SECCIONARQ y ALZADOARQ: dibujan en el dibujo una sección o un alzado
#   derivados del modelo BIM (los mismos sólidos que van a IngeTrazo), con su
#   marca en planta; «Actualizar» los regenera en un solo Deshacer.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Secciones y alzados derivados.

La geometría la calcula ``geom/vistas.py`` a partir de ``exchange.build``.
Aquí solo se dibuja y se guarda:

- un **ancla** (un punto invisible) con los datos de la vista: tipo, nombre,
  línea, lado, profundidad e inserción. Si el usuario mueve el ancla junto con
  la vista, «Actualizar» respeta la nueva posición;
- los **detalles**: relleno y contorno de lo cortado, líneas vistas, niveles,
  título y la marca de la sección en planta. Cada uno lleva el identificador
  de su vista y todos forman un grupo, para moverlos juntos.

Regenerar sustituye todos los detalles de la vista en un solo Deshacer. La
vista no es asociativa: los detalles generados se sustituyen al actualizar.
Las anotaciones independientes que añada el usuario se conservan.

Aspecto (PARAMETROSARQ > General, v1.48.3): lo cortado se rellena con un gris
de la gama (por defecto, claro) o se raya en diagonal o cruzado; tres grosores
distinguen lo cortado (0,50 mm), la línea de tierra (0,70 mm) y lo visto
(0,18 mm). Cada vista aplica esas opciones a sus capas al generarse, y el
Deshacer devuelve las capas como estaban.

Capas: ``ARQ-VISTA-CORTE``, ``ARQ-VISTA-RELLENO``, ``ARQ-VISTA-VISTO``,
``ARQ-VISTA-TIERRA`` (la cota ±0,00), ``ARQ-VISTA-NIVELES`` (0,13 mm),
``ARQ-VISTA-TEXTOS`` y ``ARQ-VISTA-MARCAS`` (la línea de corte en planta).
"""

from __future__ import annotations
from .indice_orden import entidades as entidades_de_orden
from .indice_orden import con_indice

import math
import uuid
from copy import deepcopy

from core.commands import Command

from .architectural import guardar_datos_bim as _xdata, metadata, reenlazar
from .incidencias_ejecucion import primero

KIND = "arq_view"
DETALLE = "arq_view_detail"
VERSION = 7
CAPAS = {
    "ARQ-VISTA-CORTE": (7, 50),
    "ARQ-VISTA-RELLENO": (9, 13),
    "ARQ-VISTA-VISTO": (7, 18),
    "ARQ-VISTA-TIERRA": (7, 70),
    "ARQ-VISTA-NIVELES": (3, 13),
    "ARQ-VISTA-TEXTOS": (7, 18),
    "ARQ-VISTA-MARCAS": (1, 50),
    "ARQ-VISTA-GUIAS": (8, 13),
}
#: relleno de lo cortado (opción general «vista_relleno»)
RELLENOS = {"color": "Color completo", "diagonal": "Rayado diagonal", "cruzado": "Rayado cruzado"}
PATRONES = {"diagonal": "ANSI31", "cruzado": "ANSI37"}
#: gama de grises del relleno: (nombre, color ACI)
GAMA = (
    ("Gris muy claro", 254),
    ("Gris claro", 9),
    ("Gris medio", 8),
    ("Gris oscuro", 251),
    ("Casi negro", 250),
)
#: grosores normalizados de línea, en mm
GROSORES = (0.13, 0.18, 0.25, 0.35, 0.50, 0.70, 1.00)
#: separación de los trazos del rayado en el papel, en mm
RAYADO_MM = 2.0
#: altura de los textos de la vista, en metros de dibujo (≈ 2,5 mm a 1:50)
TEXTO = 0.125
TIPOS = {"seccion": "SECCIÓN", "alzado": "ALZADO", "perspectiva": "PERSPECTIVA"}


def centesimas(mm):
    """Grosor DXF (centésimas de mm) de un grosor en mm de la tabla."""
    return int(
        primero((x for x in GROSORES if abs(x - mm) < 1e-9), "el valor queda fuera de la tabla")
        * 100
        + 0.5
    )


def vistas(dibujo):
    """[(ancla, datos)] de las vistas del dibujo."""
    return [
        (e, m) for e in entidades_de_orden(dibujo) if (m := metadata(e) or {}).get("kind") == KIND
    ]


def nombre_libre(dibujo, tipo):
    usados = {m.get("nombre") for _e, m in vistas(dibujo)}
    if tipo == "seccion":
        for letra in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            if letra not in usados:
                return letra
    n = 1
    while f"{n}" in usados:
        n += 1
    return f"{n}"


def _num(v):
    texto = f"{v:+.2f}".replace(".", ",")
    return texto if v else "±0,00"


def punto_insercion(ancla, datos):
    """Punto insercion; comparte la implementación usada por las órdenes."""
    try:
        punto = ancla.dxf.location
        return (float(punto.x), float(punto.y))
    except AttributeError:
        return tuple(map(float, datos["insert"][:2]))

# Alias interno conservado para los módulos que aún usan este nombre.
_insercion = punto_insercion


@con_indice
def calcular(dibujo, datos, comun=None):
    """La previsualización y el dibujo definitivo comparten contrato, cámara y proyector.

    ``comun``: diccionario que comparten las vistas de una misma operación, para
    leer el edificio una sola vez."""
    from .exchange import build

    if datos["tipo"] == "perspectiva":
        from .perspectiva_modelo import resolver
    else:
        from .vistas_cara import resolver
    from .vistas_estado import camara, contexto, entrada, elementos_en_vista, proyectar

    comun = {} if comun is None else comun
    if not comun:
        comun["modelo"] = build(dibujo)
        comun["lectura"] = contexto(dibujo, comun["modelo"])
    modelo, lectura = comun["modelo"], comun["lectura"]
    resueltos = resolver(dibujo, datos, lectura)
    cam = camara(resueltos)
    elementos = (
        elementos_en_vista(lectura, resueltos, cam)
        if resueltos.get("guia_recinto")
        else modelo["elements"]
    )
    resultado = proyectar(elementos, cam)
    from .vistas_origen import mapa

    resultado["fuentes"] = mapa(modelo, lectura["fuentes"])
    huella = entrada(dibujo, resueltos, lectura, resultado)
    return resueltos, cam, resultado, huella


class VistaArq(Command):
    """Crea o regenera una vista (sección o alzado) como una transacción."""

    name = "ARQ VISTA"
    needs_regen = True

    def __init__(self, datos, ancla=None, comun=None):
        self.comun = comun
        self.datos = deepcopy(datos)
        self.ancla = ancla
        self.datos.setdefault("id", uuid.uuid4().hex)
        self.grupo = "ARQVISTA_" + self.datos["id"]
        self.grupo_guia = "ARQGUIA_" + self.datos["id"]
        self.nuevos = None
        self.aplicado = False
        self.resumen = {}

    # ------------------------------------------------------------ dibujo
    def _capas(self, dibujo, opciones):
        """Crea las capas que faltan y les aplica las opciones generales;
        guarda cómo estaban las existentes para el Deshacer."""
        deseado = dict(CAPAS)
        deseado["ARQ-VISTA-CORTE"] = (7, centesimas(opciones["grosor_corte"]))
        deseado["ARQ-VISTA-TIERRA"] = (7, centesimas(opciones["grosor_tierra"]))
        deseado["ARQ-VISTA-VISTO"] = (7, centesimas(opciones["grosor_visto"]))
        deseado["ARQ-VISTA-RELLENO"] = (int(opciones["vista_color"]), 13)
        if self.datos.get("cotas_alturas"):
            from .vistas_cotas import CAPA, TINTA

            deseado[CAPA] = TINTA
        for nombre, (color, grosor) in deseado.items():
            if nombre not in dibujo.layers:
                capa = dibujo.layers.new(nombre, dxfattribs={"color": color})
                capa.dxf.lineweight = grosor
                if nombre == "ARQ-VISTA-GUIAS":
                    capa.dxf.plot = 0
                self.capas_creadas.append(nombre)
                continue
            capa = dibujo.layers.get(nombre)
            if nombre == "ARQ-VISTA-GUIAS":
                self.plot_guia_anterior = ("plot" in capa.dxfattribs(), capa.dxf.plot)
                capa.dxf.plot = 0
            antes = (capa.dxf.color, capa.dxf.get("lineweight", -3))
            if nombre in (
                "ARQ-VISTA-CORTE",
                "ARQ-VISTA-TIERRA",
                "ARQ-VISTA-VISTO",
                "ARQ-VISTA-RELLENO",
            ) and antes != (color, grosor):
                self.capas_cambiadas.setdefault(nombre, antes)
                capa.dxf.color = color
                capa.dxf.lineweight = grosor

    def _detalle(self, espacio, entidad, papel, origen=None):
        datos = {"kind": DETALLE, "schema": 1, "view_id": self.datos["id"], "role": papel}
        from .vistas_trazado import es_papel, forma

        if es_papel(datos):
            datos["forma_generada"] = forma(entidad, self.datos["insert"])
        if origen is not None and self.datos["tipo"] != "perspectiva":
            from .vistas_origen import identificadores

            datos["projected_ids"] = list(identificadores(origen))
            datos["source_ids"] = sorted(
                {
                    fuente
                    for ident in datos["projected_ids"]
                    for fuente in self.origenes.get(ident, ())
                }
            )
        _xdata(espacio, entidad, datos)
        return entidad

    def _dibujar(self, documento):
        from .levels import load as niveles

        dibujo = documento.doc
        espacio = dibujo.modelspace()
        d = self.datos
        opciones = self.opciones
        # Dibujar una vista no cambia el edificio: las de la misma orden lo leen una vez.
        self.comun = {} if self.comun is None else self.comun
        d, cam, resultado, self.entrada = calcular(dibujo, d, self.comun)
        self.datos = d
        self.elementos = self.comun["modelo"]["elements"]
        self.origenes = resultado["fuentes"]
        x0, y0 = d["insert"]

        def xy(s, z):
            return (x0 + s, y0 + z)

        for corte in resultado["cortes"]:
            relleno = espacio.add_hatch(color=256, dxfattribs={"layer": "ARQ-VISTA-RELLENO"})
            if opciones["vista_relleno"] == "color":
                relleno.set_solid_fill(color=256)
            else:
                # ANSI31/37 separan sus trazos 3,175 unidades: se escalan
                # para que en el papel queden a RAYADO_MM a la escala elegida
                escala = RAYADO_MM / 1000.0 * opciones["escala"] / 3.175
                relleno.set_pattern_fill(
                    PATRONES[opciones["vista_relleno"]], color=256, scale=escala
                )
            for anillo in corte["anillos"]:
                relleno.paths.add_polyline_path([xy(*v) for v in anillo], is_closed=True)
            self._detalle(espacio, relleno, "relleno", corte["id"])
            for anillo, cerrado in corte.get("contornos") or [(r, True) for r in corte["anillos"]]:
                self._detalle(
                    espacio,
                    espacio.add_lwpolyline(
                        [xy(*v) for v in anillo],
                        close=cerrado,
                        dxfattribs={"layer": "ARQ-VISTA-CORTE"},
                    ),
                    "corte",
                    corte["id"],
                )
        for a, b, identificador in resultado["vistos"]:
            self._detalle(
                espacio,
                espacio.add_line(xy(*a), xy(*b), dxfattribs={"layer": "ARQ-VISTA-VISTO"}),
                "visto",
                identificador,
            )
        if d["tipo"] == "perspectiva":
            self._encuadre(espacio, cam, xy)
            self._guia(espacio, cam)
            self.resumen = {"cortados": 0, "lineas": len(resultado["vistos"]), "niveles": 0}
            return
        zmin, zmax = resultado["cotas"]
        catalogo = niveles(dibujo)
        n_niveles = 0
        # En el alzado por cara la referencia es el suelo de su planta; no se
        # añade una línea del nivel cero fuera del recorte de una planta alta.
        suelo = d.get("cota_minima", 0.0)
        self._detalle(
            espacio,
            espacio.add_line(
                xy(-1.0, suelo),
                xy(cam.largo + 1.0, suelo),
                dxfattribs={"layer": "ARQ-VISTA-TIERRA"},
            ),
            "tierra",
        )
        for nivel in catalogo.get("levels", []):
            z = float(nivel.get("elevation", 0.0))
            if resultado["vistos"] or resultado["cortes"]:
                if not (zmin - 1e-6 <= z <= zmax + 1e-6):
                    continue
            if abs(z) > 1e-9:
                self._detalle(
                    espacio,
                    espacio.add_line(
                        xy(-0.5, z),
                        xy(cam.largo + 0.5, z),
                        dxfattribs={"layer": "ARQ-VISTA-NIVELES"},
                    ),
                    "nivel",
                )
            self._detalle(
                espacio,
                espacio.add_text(
                    f"{_num(z)} {nivel.get('name', '')}".strip(),
                    dxfattribs={
                        "layer": "ARQ-VISTA-TEXTOS",
                        "height": TEXTO,
                        "insert": xy(cam.largo + 0.6, z + 0.03),
                    },
                ),
                "nivel",
            )
            n_niveles += 1
        self._cotas(documento, espacio, resultado, catalogo, suelo, xy)
        titulo = f"{TIPOS[d['tipo']]} {d['nombre']}"
        if d["tipo"] == "seccion":
            titulo = f"{TIPOS['seccion']} {d['nombre']}-{d['nombre']}'"
        self._detalle(
            espacio,
            espacio.add_text(
                titulo,
                dxfattribs={
                    "layer": "ARQ-VISTA-TEXTOS",
                    "height": 2 * TEXTO,
                    "insert": xy(0.0, min(zmin, suelo) - 6 * TEXTO),
                },
            ),
            "titulo",
        )
        self._marca(espacio, cam)
        self._guia(espacio, cam)
        self.resumen = {
            "cortados": len(resultado["cortes"]),
            "lineas": len(resultado["vistos"]),
            "niveles": n_niveles,
        }

    def _cotas(self, documento, espacio, resultado, catalogo, suelo, xy):
        """Filas de cotas de alturas a la izquierda de lo dibujado (``vistas_cotas``)."""
        from . import vistas_cotas as VC

        if not self.datos.get(VC.CLAVE):
            return
        cadenas = VC.filas(
            self.datos[VC.CLAVE],
            resultado,
            self.elementos,
            catalogo.get("levels", []),
            seccion=self.datos["tipo"] == "seccion",
            suelo=suelo,
            minimo=float(self.opciones.get("cota_minima", 0.0)),
        )
        if not cadenas:
            return
        izquierda = min(
            [
                0.0,
                *(v[0] for c in resultado["cortes"] for r in c["anillos"] for v in r),
                *(v[0] for a, b, _i in resultado["vistos"] for v in (a, b)),
            ]
        )
        for entidad in VC.dibujar(
            espacio, cadenas, izquierda - 1.0, 0.0025 * self.opciones["escala"], xy, documento
        ):
            self._detalle(espacio, entidad, "cota")

    def _encuadre(self, espacio, cam, xy):
        self._detalle(
            espacio,
            espacio.add_lwpolyline(
                [xy(0, 0), xy(cam.ancho, 0), xy(cam.ancho, cam.alto), xy(0, cam.alto)],
                close=True,
                dxfattribs={"layer": "ARQ-VISTA-VISTO"},
            ),
            "marco",
        )
        if getattr(cam, "paralela", False):
            titulo = f"ISOMETRÍA {self.datos['nombre']} · medidas reales en los ejes del edificio"
        else:
            titulo = f"PERSPECTIVA {self.datos['nombre']} · SIN ESCALA"
        self._detalle(
            espacio,
            espacio.add_text(
                titulo,
                dxfattribs={
                    "layer": "ARQ-VISTA-TEXTOS",
                    "height": 2 * TEXTO,
                    "insert": xy(0, -6 * TEXTO),
                },
            ),
            "titulo",
        )

    def _marca(self, espacio, cam):
        """Línea de corte en planta: tramos gruesos en los extremos, flechas
        hacia donde se mira y la letra de la sección."""
        from .vistas_quebrada import en_planta

        u, d = cam.u, cam.d
        escala = self.opciones["escala"]
        linea = en_planta(cam)
        # En una sección quebrada, cada esquina de la línea lleva su ángulo en trazo grueso.
        for i in range(1, len(linea) - 1):
            for otra in (linea[i - 1], linea[i + 1]):
                tramo = math.dist(linea[i], otra)
                k = min(0.004 * escala, tramo / 3) / tramo
                self._detalle(
                    espacio,
                    espacio.add_line(
                        linea[i],
                        tuple(linea[i][j] + (otra[j] - linea[i][j]) * k for j in (0, 1)),
                        dxfattribs={"layer": "ARQ-VISTA-MARCAS"},
                    ),
                    "marca",
                )
        largo = min(0.006 * escala, math.dist(*linea[:2]) / 3, math.dist(*linea[-2:]) / 3)
        flecha = min(0.0035 * escala, cam.largo / 4)
        for extremo, signo in ((linea[0], 1), (linea[-1], -1)):
            interior = (extremo[0] + u[0] * largo * signo, extremo[1] + u[1] * largo * signo)
            self._detalle(
                espacio,
                espacio.add_line(extremo, interior, dxfattribs={"layer": "ARQ-VISTA-MARCAS"}),
                "marca",
            )
            punta = (extremo[0] + d[0] * flecha, extremo[1] + d[1] * flecha)
            self._detalle(
                espacio,
                espacio.add_line(extremo, punta, dxfattribs={"layer": "ARQ-VISTA-MARCAS"}),
                "marca",
            )
            for lado in (1, -1):
                ala = (
                    punta[0] - d[0] * flecha * 0.3 + u[0] * flecha * 0.2 * lado,
                    punta[1] - d[1] * flecha * 0.3 + u[1] * flecha * 0.2 * lado,
                )
                self._detalle(
                    espacio,
                    espacio.add_line(punta, ala, dxfattribs={"layer": "ARQ-VISTA-MARCAS"}),
                    "marca",
                )
            letra = (
                extremo[0] + d[0] * flecha * 1.3 - u[0] * 0.0025 * escala * signo,
                extremo[1] + d[1] * flecha * 1.3 - u[1] * 0.0025 * escala * signo,
            )
            if self.datos["tipo"] == "seccion":
                nombre = self.datos["nombre"] + ("" if signo == 1 else "'")
            else:
                nombre = "ALZ " + self.datos["nombre"]
            self._detalle(
                espacio,
                espacio.add_text(
                    nombre,
                    dxfattribs={
                        "layer": "ARQ-VISTA-MARCAS",
                        "height": 0.005 * escala,
                        "insert": letra,
                    },
                ),
                "marca",
            )

    def _guia(self, espacio, cam):
        from .frame import set_frame
        from .vistas_guias import CAPA, geometria

        segmentos, limite = geometria(self.datos, self.opciones["escala"])
        portador = espacio.add_lwpolyline(segmentos[0], dxfattribs={"layer": CAPA})
        papel = "guia_camara" if self.datos["tipo"] == "perspectiva" else "guia"
        self._detalle(espacio, portador, papel)
        set_frame(portador)
        for inicial, final in segmentos[1:]:
            entidad = espacio.add_line(inicial, final, dxfattribs={"layer": CAPA})
            self._detalle(espacio, entidad, "guia_aux")
        for inicial, final in limite:
            entidad = espacio.add_line(inicial, final, dxfattribs={"layer": CAPA})
            self._detalle(espacio, entidad, "guia_limite")

    def _grupo(self, dibujo, entidades):
        planta = []
        papel = []
        for entidad in entidades:
            funcion = (metadata(entidad) or {}).get("role", "")
            (planta if funcion == "marca" or funcion.startswith("guia") else papel).append(entidad)
        for nombre, contenido in ((self.grupo, papel), (self.grupo_guia, planta)):
            if contenido:
                if nombre not in dibujo.groups:
                    dibujo.groups.new(nombre)
                dibujo.groups.get(nombre).set_data(contenido)

    # --------------------------------------------------------- transacción
    def do(self, documento):
        dibujo = documento.doc
        espacio = dibujo.modelspace()
        self.capas_creadas = []
        self.capas_cambiadas = {}
        self.plot_guia_anterior = None
        inicial = self.nuevos is None
        nuevos_para_rehacer = self.nuevos
        ancla_inicial = self.ancla
        if inicial:
            from .parameters_arq import general_options

            self.opciones = general_options(documento)
        if inicial:
            self.anteriores = [
                e for e in espacio if (metadata(e) or {}).get("view_id") == self.datos["id"]
            ]
            self.datos_anteriores = (
                deepcopy(metadata(self.ancla)) if self.ancla is not None else None
            )
            self.grupo_anterior = self.grupo in dibujo.groups
            self.grupos_anteriores = {
                nombre: list(dibujo.groups.get(nombre))
                for nombre in (self.grupo, self.grupo_guia)
                if nombre in dibujo.groups
            }
            self.nuevos = []
        originales = {e.dxf.handle for e in espacio}
        completado = False
        try:
            self._capas(dibujo, self.opciones)
            for nombre in (self.grupo, self.grupo_guia):
                if nombre in dibujo.groups:
                    dibujo.groups.get(nombre).clear()
            for e in self.anteriores:
                if e.is_alive and e.dxf.owner is not None:
                    espacio.unlink_entity(e)
            if inicial:
                self._dibujar(documento)
                self.comun = self.elementos = None  # el diario no retiene el edificio entero
                self.nuevos = [e for e in espacio if e.dxf.handle not in originales]
                self.datos_nuevos = {
                    "kind": KIND,
                    "schema": 1,
                    "version": VERSION,
                    **{
                        k: self.datos[k]
                        for k in ("id", "tipo", "nombre", "p", "q", "lado", "profundidad", "insert")
                    },
                    "resumen": self.resumen,
                    **self.entrada,
                }
                from .vistas_trazado import es_papel

                self.datos_nuevos["drawing_handles"] = [
                    e.dxf.handle for e in self.nuevos if es_papel(metadata(e) or {})
                ]
                from .vistas_cara import CAMPOS

                self.datos_nuevos.update(
                    {k: self.datos[k] for k in (*CAMPOS, "perspectiva") if k in self.datos}
                )
                if self.ancla is None:
                    self.ancla = espacio.add_point(
                        (*self.datos["insert"], 0.0),
                        dxfattribs={"layer": "ARQ-VISTA-TEXTOS", "invisible": 1},
                    )
            else:
                for e in self.nuevos:
                    reenlazar(espacio, e)
                if self.datos_anteriores is None:
                    reenlazar(espacio, self.ancla)
            _xdata(espacio, self.ancla, self.datos_nuevos)
            self._grupo(dibujo, [self.ancla, *self.nuevos])
            self.aplicado = True
            documento.dirty = True
            completado = True
        finally:
            if not completado:
                self.nuevos = [
                    e for e in espacio if e.dxf.handle not in originales and e is not self.ancla
                ]
                self.aplicado = True
                try:
                    self.undo(documento)
                finally:
                    self.nuevos = None if inicial else nuevos_para_rehacer
                    if inicial:
                        self.ancla = ancla_inicial
                        self.comun = self.elementos = None

    def undo(self, documento):
        if not self.aplicado:
            return
        dibujo = documento.doc
        espacio = dibujo.modelspace()
        for nombre in (self.grupo, self.grupo_guia):
            if nombre in dibujo.groups:
                dibujo.groups.get(nombre).clear()
                if nombre not in self.grupos_anteriores:
                    dibujo.groups.delete(nombre)
        for e in self.nuevos or []:
            if e.is_alive and e.dxf.owner is not None:
                espacio.unlink_entity(e)
        if self.datos_anteriores is None:
            if self.ancla is not None and self.ancla.dxf.owner is not None:
                espacio.unlink_entity(self.ancla)
        else:
            _xdata(espacio, self.ancla, self.datos_anteriores)
        for e in self.anteriores:
            reenlazar(espacio, e)
        for nombre, contenido in self.grupos_anteriores.items():
            dibujo.groups.get(nombre).set_data(contenido)
        for nombre in reversed(self.capas_creadas):
            if nombre in dibujo.layers:
                dibujo.layers.remove(nombre)
        for nombre, (color, grosor) in self.capas_cambiadas.items():
            if nombre in dibujo.layers:
                capa = dibujo.layers.get(nombre)
                capa.dxf.color = color
                capa.dxf.lineweight = grosor
        if self.plot_guia_anterior is not None and "ARQ-VISTA-GUIAS" in dibujo.layers:
            capa = dibujo.layers.get("ARQ-VISTA-GUIAS")
            existia, valor = self.plot_guia_anterior
            if existia:
                capa.dxf.plot = valor
            else:
                capa.dxf.discard("plot")
        self.aplicado = False
        documento.dirty = True


def generar(ctx, datos):
    """Crea una vista nueva. ``datos``: tipo, nombre, p, q, lado,
    profundidad (o None) e insert."""
    from .compat import require_document
    from .transactions import SafeArchitecturalCommand

    require_document(ctx)
    vista = VistaArq(datos)
    ctx.execute(SafeArchitecturalCommand("ARQ " + TIPOS[datos["tipo"]].capitalize(), [vista]))
    return vista


def actualizar(ctx, solo_obsoletas=False, identificadores=None):
    """Regenera todas, las obsoletas o las designadas en un solo Deshacer."""
    from .compat import require_document
    from .transactions import SafeArchitecturalCommand

    documento = require_document(ctx)
    existentes = vistas(documento.doc)
    vistos = set()
    for _ancla, datos in sorted(existentes, key=lambda z: int(z[0].dxf.handle, 16)):
        # Una vista copiada con COPIA conserva la identidad: actualizar las dos
        # borraría el dibujo de una de ellas (TAREA 4, M3).
        if datos["id"] in vistos:
            raise ValueError(
                f"La vista «{datos.get('nombre') or datos['id'][:8]}» está copiada con la "
                "misma identidad; borre la copia y créela con SECCIONARQ/ALZADOARQ"
            )
        vistos.add(datos["id"])
    if identificadores is not None:
        seleccion = set(identificadores)
        existentes = [(ancla, datos) for ancla, datos in existentes if datos["id"] in seleccion]
    if solo_obsoletas and existentes:
        from .vistas_estado import estados

        pendientes = {
            datos["id"]
            for _ancla, datos, estado in estados(documento.doc)
            if estado["estado"] == "obsoleta"
        }
        existentes = [(ancla, datos) for ancla, datos in existentes if datos["id"] in pendientes]
    if not existentes:
        ctx.echo(
            "No hay vistas obsoletas que actualizar"
            if solo_obsoletas
            else "No hay secciones ni alzados que actualizar"
        )
        return []
    cambios, comun = [], {}
    for ancla, datos in existentes:
        nuevos = dict(datos, insert=list(_insercion(ancla, datos)))
        cambios.append(VistaArq(nuevos, ancla, comun))
    ctx.execute(SafeArchitecturalCommand("ARQ Actualizar vistas", cambios))
    return cambios


# ------------------------------------------------------------------- órdenes


def texto_numero(texto):
    """Texto numero; comparte la implementación usada por las órdenes."""
    try:
        v = float(str(texto).strip().replace(",", "."))
    except ValueError:
        return None
    return v if math.isfinite(v) else None

# Alias interno conservado para los módulos que aún usan este nombre.
_texto_numero = texto_numero


class _ComportamientoVista:
    name = "SECCIONARQ"
    tipo = "seccion"

    def start(self):
        self.name = type(self).name
        from .compat import require_document

        self.dibujo = require_document(self.ctx).doc
        self.puntos = []
        self.profundidad = None
        self.nombre = nombre_libre(self.dibujo, self.tipo)
        self.esperando = None
        self.por_cara = False
        self.alcance_cara = 2.0
        self.guia = None
        self.proyeccion = []
        self.cuatro = False
        self.quebrada = False
        self.trazo = None
        self.definida = None
        self.con_cotas = bool(getattr(require_document(self.ctx), "_arq_cotas_de_vistas", False))
        self._pedir()

    def _cotas_elegidas(self):
        from .vistas_cotas import FILAS

        return {"cotas_alturas": list(FILAS)} if self.con_cotas else {}

    def _pedir(self):
        if self.quebrada and self.definida is None:
            if self.trazo is None:
                self.prompt(
                    f"{self.name} {self.nombre}: "
                    + (
                        "primer punto de la línea quebrada:"
                        if not self.puntos
                        else "fin del primer tramo, que da la dirección:"
                    )
                )
            elif not self.por_lado:
                self.prompt(f"{self.name}: siguiente esquina; Intro para terminar [Retroceder]:")
            else:
                self.prompt(f"{self.name}: punto del lado hacia el que se mira:")
            return
        if self.quebrada:
            self.prompt(f"{self.name}: punto de inserción de la vista:")
            return
        if self.cuatro:
            self.prompt(f"{self.name}: punto de inserción de los cuatro alzados:")
            return
        if self.por_cara:
            if self.guia is None:
                self.prompt(
                    f"{self.name}: designe una cara longitudinal recta "
                    f"[Alcance/Linea/Nombre] <alcance {self.alcance_cara:g} m>:"
                )
            else:
                self.prompt(
                    f"{self.name}: punto de inserción del alzado [Alcance/Cara/Linea/Nombre]:"
                )
            return
        n = len(self.puntos)
        linea = "la línea de corte" if self.tipo == "seccion" else "la línea del alzado"
        if n == 0:
            extra = "/Cara/Alcance/cUatro" if self.tipo == "alzado" else "/Quebrada"
            extra += "/cOtas" + ("=Sí" if self.con_cotas else "=No")
            self.prompt(
                f"{self.name} {self.nombre}: primer punto de {linea} "
                f"[Nombre/Profundidad/Actualizar/Obsoletas{extra}]:"
            )
        elif n == 1:
            self.prompt(f"{self.name}: segundo punto de {linea}:")
        elif n == 2:
            self.prompt(f"{self.name}: punto del lado hacia el que se mira:")
        else:
            self.prompt(f"{self.name}: punto de inserción de la vista:")

    def on_option(self, texto):
        palabra = str(texto).strip()
        clave = palabra.casefold()
        if self.esperando == "alcance_cara":
            valor = _texto_numero(palabra)
            if valor is None or valor <= 1e-6:
                self.ctx.echo("El alcance debe ser una distancia positiva y finita")
                return True
            self.esperando = None
            self.alcance_cara = valor
            if self.guia is not None:
                self.guia["guia_cara"]["distancia"] = valor
                self._preparar_cara()
            self._pedir()
            return True
        # Una respuesta a Nombre puede llamarse Cara, Linea o Alcance.
        # Las opciones solo se interpretan cuando no hay una respuesta pendiente.
        if (
            self.tipo == "alzado"
            and self.esperando is None
            and clave in ("cara", "linea", "línea", "alcance")
        ):
            if clave == "alcance":
                self.esperando = "alcance_cara"
                self.prompt(f"{self.name}: alcance desde la cara <{self.alcance_cara:g}> m:")
            else:
                self.por_cara = clave == "cara"
                self.puntos = []
                self.guia = None
                self.proyeccion = []
                self._pedir()
            return True
        if (
            self.tipo == "alzado"
            and self.esperando is None
            and clave in ("u", "cuatro", "edificio")
        ):
            self._preparar_cuatro()
            return True
        if self.esperando is None and clave in ("o", "cotas", "cotas=sí", "cotas=no"):
            from .compat import require_document

            self.con_cotas = not self.con_cotas
            require_document(self.ctx)._arq_cotas_de_vistas = self.con_cotas
            self.ctx.echo(
                f"{self.name}: "
                + (
                    "con cotas de alturas a la izquierda de la vista."
                    if self.con_cotas
                    else "sin cotas de alturas."
                )
            )
            self._pedir()
            return True
        if (
            self.tipo == "seccion"
            and self.esperando is None
            and clave in ("q", "quebrada")
            and not self.puntos
        ):
            self.quebrada, self.por_lado = True, False
            self._pedir()
            return True
        if (
            self.quebrada
            and self.esperando is None
            and clave in ("r", "retroceder")
            and self.trazo is not None
        ):
            if not self.trazo.retroceder():
                self.ctx.echo("No hay más esquinas que quitar")
            self.por_lado = False
            self._pedir()
            return True
        if self.esperando == "nombre":
            self.esperando = None
            if palabra:
                self.nombre = palabra
            self._pedir()
            return True
        if self.esperando == "profundidad":
            self.esperando = None
            v = _texto_numero(palabra)
            if clave in ("", "todo", "toda"):
                self.profundidad = None
            elif v is None or v <= 0:
                self.ctx.echo("La profundidad debe ser un número positivo o «Todo»")
                self.esperando = "profundidad"
                return True
            else:
                self.profundidad = v
            if len(self.puntos) == 3:
                self._preparar_linea()
            self._pedir()
            return True
        if clave in ("n", "nombre"):
            self.esperando = "nombre"
            self.prompt(f"{self.name}: nombre de la vista <{self.nombre}>:")
            return True
        if clave in ("p", "profundidad"):
            self.esperando = "profundidad"
            actual = "Todo" if self.profundidad is None else f"{self.profundidad:g}"
            self.prompt(
                f"{self.name}: profundidad visible detrás de la línea, en m, o Todo <{actual}>:"
            )
            return True
        if clave in ("a", "actualizar", "obsoletas"):
            try:
                cambios = actualizar(self.ctx, solo_obsoletas=clave == "obsoletas")
                if cambios:
                    self.ctx.echo(f"{len(cambios)} vistas actualizadas desde el modelo.")
            except (ValueError, RuntimeError) as error:
                self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return True
        return False

    def on_point(self, punto):
        if self.esperando:
            self.ctx.echo("Responda antes a la pregunta")
            return
        if self.cuatro:
            self._colocar_cuatro(punto)
            return
        if self.quebrada:
            self._punto_quebrada(punto)
            return
        if self.por_cara:
            self._punto_cara(punto)
            return
        self.puntos.append(tuple(map(float, punto[:2])))
        if len(self.puntos) == 2 and math.dist(*self.puntos) < 1e-6:
            self.puntos.pop()
            self.ctx.echo("El segundo punto coincide con el primero")
        if len(self.puntos) == 3 and not self._preparar_linea():
            self.puntos.pop()
        if len(self.puntos) < 4:
            self._pedir()
            return
        p, q, lado, insercion = self.puntos
        datos = {
            "tipo": self.tipo,
            "nombre": self.nombre,
            "p": list(p),
            "q": list(q),
            "lado": list(lado),
            "profundidad": self.profundidad,
            "insert": list(insercion),
            **self._cotas_elegidas(),
        }
        try:
            vista = generar(self.ctx, datos)
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f"{self.name}: {error}")
            # el lado (3.er punto) suele ser la causa: se piden de nuevo
            # el lado y la inserción (revisión del 24-11)
            del self.puntos[2:]
            self._pedir()
            return
        r = vista.resumen
        self.ctx.echo(
            f"{self.name}: {r.get('cortados', 0)} elementos cortados, "
            f"{r.get('lineas', 0)} líneas vistas. «Actualizar» la regenera "
            "desde el modelo."
        )
        self.ctx.finish()

    def _punto_quebrada(self, punto):
        """Esquinas de la línea, lado al que se mira e inserción."""
        from .vistas_quebrada import Trazo

        punto = tuple(map(float, punto[:2]))
        try:
            if self.definida is not None:
                vista = generar(
                    self.ctx, {**self.definida, "insert": list(punto), **self._cotas_elegidas()}
                )
                r = vista.resumen
                self.ctx.echo(
                    f"{self.name}: sección quebrada en {len(self.definida['quiebros']) + 1} tramos, "
                    f"{r.get('cortados', 0)} elementos cortados y {r.get('lineas', 0)} líneas vistas."
                )
                self.ctx.finish()
                return
            if not self.puntos:
                self.puntos.append(punto)
            elif self.trazo is None:
                self.trazo = Trazo(self.puntos[0], punto)
            elif not self.por_lado:
                self.trazo.poner(punto)
            else:
                definida = {
                    "tipo": self.tipo,
                    "nombre": self.nombre,
                    "profundidad": self.profundidad,
                    "insert": [0.0, 0.0],
                    **self.trazo.datos(punto),
                }
                _datos, _cam, resultado, _huella = calcular(self.dibujo, definida)
                self.proyeccion = [(a, b) for a, b, _ident in resultado["vistos"]]
                self.definida = definida
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f"{self.name}: {error}")
        self._pedir()

    def _preparar_cuatro(self):
        from .alzados_edificio import preparar

        self.puntos, self.guia, self.por_cara, self.proyeccion = [], None, False, []
        try:
            for cambio in preparar(self.ctx):
                datos, _cam, resultado, _huella = calcular(self.dibujo, cambio.datos, cambio.comun)
                x, y = datos["insert"]
                self.proyeccion += [
                    ((a[0] + x, a[1] + y), (b[0] + x, b[1] + y))
                    for a, b, _ident in resultado["vistos"]
                ]
            self.cuatro = True
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.proyeccion = []
        self._pedir()

    def _colocar_cuatro(self, punto):
        from .alzados_edificio import generar as generar_serie

        try:
            cambios = generar_serie(self.ctx, punto, **self._cotas_elegidas())
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.cuatro, self.proyeccion = False, []
            self._pedir()
            return
        self.ctx.echo(
            f"{self.name}: alzados "
            + ", ".join(c.datos["nombre"] for c in cambios)
            + ". «Actualizar» los rehace y los ajusta al edificio; un solo Deshacer los retira."
        )
        self.ctx.finish()

    def _datos_linea(self, lado=None):
        return {
            "tipo": self.tipo,
            "nombre": self.nombre,
            "p": list(self.puntos[0]),
            "q": list(self.puntos[1]),
            "lado": list(lado if lado is not None else self.puntos[2]),
            "profundidad": self.profundidad,
            "insert": [0, 0],
        }

    def _preparar_linea(self):
        # La proyección se calcula al confirmar la mirada, nunca por píxel.
        try:
            _datos, _cam, resultado, _huella = calcular(self.dibujo, self._datos_linea())
            self.proyeccion = [(a, b) for a, b, _ident in resultado["vistos"]]
            return True
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.proyeccion = []
            return False

    def _preparar_cara(self):
        try:
            self.guia, _cam, resultado, _huella = calcular(self.dibujo, self.guia)
            self.proyeccion = [(a, b) for a, b, _ident in resultado["vistos"]]
            return True
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.guia = None
            self.proyeccion = []
            return False

    def _punto_cara(self, punto):
        try:
            if self.guia is None:
                from .vistas_cara import desde_cara

                entidad = self.ctx.services.pick_entity(punto)
                self.guia = desde_cara(self.dibujo, entidad, punto, self.alcance_cara)
                self.guia.update(tipo="alzado", nombre=self.nombre)
                self._preparar_cara()
            else:
                datos = dict(
                    self.guia, nombre=self.nombre, insert=list(punto[:2]), **self._cotas_elegidas()
                )
                cambio = generar(self.ctx, datos)
                self.ctx.echo(
                    f"{self.name}: {cambio.resumen['lineas']} líneas vistas; "
                    "Actualizar conserva el vínculo con la cara y su planta."
                )
                self.guia = None
                self.proyeccion = []
                self.ctx.finish()
                return
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.guia = None
            self.proyeccion = []
        self._pedir()

    def overlay(self, cursor):
        from .vistas_guias import geometria

        if self.cuatro:
            return {}
        if self.quebrada:
            return {"chosen": self._linea_quebrada(cursor)}
        if self.por_cara:
            datos = self.guia
        elif len(self.puntos) >= 2:
            datos = self._datos_linea(cursor if len(self.puntos) == 2 else None)
        elif len(self.puntos) == 1:
            return {"chosen": [(self.puntos[0], tuple(cursor[:2]))]}
        else:
            datos = None
        if datos is None:
            return {}
        try:
            segmentos, limite = geometria(datos)
            return {"chosen": segmentos + limite}
        except ValueError:
            return {}

    def _linea_quebrada(self, cursor):
        if self.definida is not None:
            segmentos, limite = self._geometria_guia(self.definida)
            return [*zip(segmentos[0], segmentos[0][1:]), *segmentos[1:], *limite]
        if self.trazo is None:
            return [(self.puntos[0], tuple(cursor[:2]))] if self.puntos else []
        puntos = [self.trazo.xy(v) for v in self.trazo.puntos]
        if not self.por_lado:
            try:
                puntos.append(self.trazo.xy(self.trazo.siguiente(cursor)))
            except ValueError:  # tramo provisional inválido: se conserva el confirmado
                pass
        return list(zip(puntos, puntos[1:]))

    def preview_segments(self, cursor):
        # No se reconstruye el contrato durante el movimiento del ratón.
        if self.quebrada and self.definida is None:
            return []
        if (
            not self.cuatro
            and not self.quebrada
            and (
                (self.por_cara and self.guia is None)
                or (not self.por_cara and len(self.puntos) != 3)
            )
        ):
            return []
        return [
            ((a[0] + cursor[0], a[1] + cursor[1]), (b[0] + cursor[0], b[1] + cursor[1]))
            for a, b in self.proyeccion
        ]

    def on_enter(self):
        if self.quebrada and self.trazo is not None and not self.por_lado:
            if self.trazo.completo:
                self.por_lado = True
            else:
                self.ctx.echo(
                    f"{self.name}: el último punto es un salto; señale el final de su tramo"
                )
            self._pedir()
            return
        self.ctx.finish()


def crear_herramientas(Tool):
    """Las herramientas se crean con la clase Tool del núcleo (inyectada para
    poder probar el módulo sin ventana)."""

    from .vistas_guias import geometria as geometria_guia

    class VistaTool(_ComportamientoVista, Tool):
        _geometria_guia = staticmethod(geometria_guia)

    class AlzadoTool(VistaTool):
        name = "ALZADOARQ"
        tipo = "alzado"

    return VistaTool, AlzadoTool

guardar_datos_bim = _xdata
