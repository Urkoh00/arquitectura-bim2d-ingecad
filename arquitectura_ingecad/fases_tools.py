# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: FASEARQ asigna la fase de reforma a la selección; VISTAFASESARQ
#   enciende o apaga las capas de fase (comparativa, estado actual, reformado).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Órdenes de las fases de reforma (datos y reglas en ``fases.py``).

FASEARQ: designe muros, carpinterías, pilares, forjados, cubiertas, escaleras
o muebles y elija Existente, Demoler, Nuevo o Quitar. El cambio del dato, el
de la capa de la entidad propia (pilar, forjado, cubierta, escalera, mueble) y
la regeneración de contornos y símbolos forman un solo paso de Deshacer.

VISTAFASESARQ: Comparativa (todo), Actual (oculta lo nuevo) o Reformado
(oculta lo que se demuele). Solo cambia el estado nativo de las capas de fase,
con Deshacer.
"""
from core.commands import Command, CompositeCommand
from tools.base import Tool

from . import fases
from .architectural import metadata
from .compat import require_document

OPCIONES_FASE = {"existente": "existente", "e": "existente", "demoler": "demoler",
                 "d": "demoler", "nuevo": "nuevo", "n": "nuevo", "quitar": None, "q": None}
OPCIONES_VISTA = {"comparativa": "comparativa", "c": "comparativa", "actual": "actual",
                  "a": "actual", "reformado": "reformado", "r": "reformado"}


class CapaPropia(Command):
    """Mueve la entidad propia de un elemento a la capa de su fase. La capa de
    destino puede llevar sufijo de nivel y no existir aún: se crea con las
    propiedades de su capa base (si existe) y Deshacer la retira si queda vacía."""

    name = "ARQ capa de fase"

    def __init__(self, entidad, capa):
        self.entidad = entidad
        self.capa = capa
        self.anterior = entidad.dxf.layer
        self.creada = False

    def do(self, document):
        capas = document.doc.layers
        if self.capa not in capas:
            nombre_base = self.capa.partition("@")[0]
            base = capas.get(nombre_base) if nombre_base in capas else None
            capas.new(self.capa, dxfattribs={} if base is None else {
                "color": abs(base.dxf.color), "linetype": base.dxf.linetype})
            self.creada = True
        self.entidad.dxf.layer = self.capa
        document.dirty = True

    def undo(self, document):
        self.entidad.dxf.layer = self.anterior
        capas = document.doc.layers
        if self.creada and self.capa in capas and not any(
                e.dxf.layer == self.capa for e in document.doc.modelspace()):
            capas.remove(self.capa)
        self.creada = False
        document.dirty = True


def fuentes(documento, entidades):
    """``{id: entidad}`` de los elementos con fase de la selección, y avisos.

    Un contorno o un símbolo designa a su propietario; un tramo compartido por
    varios muros no designa a ninguno (el grupo del muro ya trae su eje)."""
    from .arq_properties import resolve_arch_entity

    resultado, avisos = {}, []
    for entidad in entidades:
        datos = metadata(entidad) or {}
        if datos.get("kind") in fases.KINDS:
            fuente = entidad
        elif datos.get("kind") == "junction_edge":
            continue
        else:
            fuente, motivo = resolve_arch_entity(documento, entidad)
            if fuente is None:
                avisos.append(motivo)
                continue
        registro = metadata(fuente) or {}
        if registro.get("kind") not in fases.KINDS:
            avisos.append(f"{registro.get('name') or registro.get('kind')}: no admite fase")
            continue
        if registro.get("cabinet_mode") == "tabique" or registro.get("_cabinet_front"):
            avisos.append("Frente de armario: la fase la lleva el armario")
            continue
        resultado[registro["id"]] = fuente
    return resultado, avisos


def ordenes(documento, entidades_por_id, fase):
    """Las órdenes que dejan ``fase`` (None: sin fase) en cada elemento, y
    cuántos elementos cambian."""
    from core.layers import NewLayerCommand
    from .architectural_v10 import EditArchitecturalCommand
    from .level_layers import require_unlocked

    if fase is not None and fase not in fases.FASES:
        raise ValueError(f"fase {fase!r}: se admite {', '.join(fases.FASES)}")
    pasos, cambios = [], 0
    capa_fase = fases.CAPAS.get(fase)
    if capa_fase is not None and capa_fase not in documento.doc.layers:
        tipo = fases.TIPOS_LINEA[fase]
        if tipo not in documento.doc.linetypes:
            tipo = "Continuous"
        pasos.append(NewLayerCommand(capa_fase, color=fases.COLORES[fase], linetype=tipo))
        pasos.append(_Descripcion(capa_fase, fases.DESCRIPCIONES[fase]))
    for entidad in entidades_por_id.values():
        require_unlocked(documento, entidad)
        registro = metadata(entidad)
        nuevo = {k: v for k, v in registro.items() if k != "fase"}
        if fase is not None:
            nuevo["fase"] = fase
        if nuevo == registro:
            continue
        pasos.append(EditArchitecturalCommand(entidad, nuevo))
        cambios += 1
        if registro["kind"] in fases.CAPAS_PROPIAS:
            destino = fases.capa_propia(entidad.dxf.layer, nuevo)
            if destino != entidad.dxf.layer:
                pasos.append(CapaPropia(entidad, destino))
    return pasos, cambios


class _Descripcion(Command):
    """Descripción de la capa de fase recién creada (se retira con ella)."""

    name = "ARQ descripción de capa"

    def __init__(self, capa, texto):
        self.capa, self.texto = capa, texto

    def do(self, document):
        from .capas_dxf import capa
        if capa(document.doc, self.capa) is not None:
            capa(document.doc, self.capa).description = self.texto

    def undo(self, document):
        from .capas_dxf import capa
        if capa(document.doc, self.capa) is not None:
            capa(document.doc, self.capa).description = ""


def asignar(ctx, entidades, fase):
    """Fase, capas y regeneración en un solo Deshacer. Devuelve cuántos cambian."""
    from .transactions import ArchitecturalRegeneration, SafeArchitecturalCommand

    documento = require_document(ctx)
    por_id, avisos = fuentes(documento, entidades)
    for aviso in avisos:
        ctx.echo("FASEARQ: " + aviso)
    pasos, cambios = ordenes(documento, por_id, fase)
    if not cambios:
        return 0
    ctx.execute(SafeArchitecturalCommand("ARQ fase de reforma",
                                         [*pasos, ArchitecturalRegeneration()]))
    return cambios


def cambiar_vista(ctx, vista):
    """Enciende y apaga las capas de fase. Devuelve ``{capa: encendida}``."""
    from core.layers import LayerPropertyCommand

    documento = require_document(ctx)
    capas = documento.doc.layers
    estados = fases.capas_por_estado([c.dxf.name for c in capas], vista)
    pasos = [LayerPropertyCommand(nombre, "on", encendida)
             for nombre, encendida in sorted(estados.items())
             if capas.get(nombre).is_on() != encendida]
    if pasos:
        ctx.execute(CompositeCommand("ARQ vista de fases: " + fases.NOMBRES_VISTA[vista], pasos))
    return estados


def informe(documento):
    """Una línea con cuántos elementos hay de cada fase."""
    registros = [m for e in documento.doc.modelspace()
                 if (m := metadata(e) or {}).get("kind") in fases.KINDS]
    cuenta = fases.resumen(registros)
    if not cuenta:
        return "Ningún elemento tiene fase de reforma"
    return ", ".join(f"{fases.NOMBRES[f]}: {cuenta[f]}" for f in fases.FASES if f in cuenta)


class FaseTool(Tool):
    name = "FASEARQ"
    wants_selection = True

    def start(self):
        self.name = type(self).name
        self.seleccion = None

    def on_selection(self, entidades):
        self.seleccion = list(entidades)
        if not self.seleccion:
            self.ctx.finish()
            return
        self.ctx.prompt("Fase de reforma [Existente/Demoler/Nuevo/Quitar]:")

    def on_option(self, texto):
        clave = texto.strip().lower()
        if self.seleccion is None or clave not in OPCIONES_FASE:
            return False
        fase = OPCIONES_FASE[clave]
        try:
            cambios = asignar(self.ctx, self.seleccion, fase)
        except ValueError as error:
            self.ctx.echo("FASEARQ: " + str(error))
        else:
            nombre = fases.NOMBRES[fase] if fase else "sin fase"
            self.ctx.echo(f"FASEARQ: {cambios} elemento(s) → {nombre}. "
                          + informe(require_document(self.ctx)))
        self.ctx.finish()
        return True

    def on_enter(self):
        self.ctx.finish()


class VistaFasesTool(Tool):
    name = "VISTAFASESARQ"

    def start(self):
        self.name = type(self).name
        documento = require_document(self.ctx)
        capas = {c.dxf.name: c.is_on() for c in documento.doc.layers}
        actual = fases.vista_actual(capas)
        self.ctx.echo("VISTAFASESARQ: " + informe(documento)
                      + (f"; vista: {fases.NOMBRES_VISTA[actual]}" if actual else ""))
        self.ctx.prompt("Vista de fases [Comparativa/Actual/Reformado]:")

    def on_option(self, texto):
        vista = OPCIONES_VISTA.get(texto.strip().lower())
        if vista is None:
            return False
        estados = cambiar_vista(self.ctx, vista)
        if estados:
            self.ctx.echo(f"VISTAFASESARQ: {fases.NOMBRES_VISTA[vista]}")
        else:
            self.ctx.echo("VISTAFASESARQ: no hay capas de fase en el dibujo")
        self.ctx.finish()
        return True

    def on_enter(self):
        self.ctx.finish()
