# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: inserción deshacible de una pieza de mobiliario como bloque CAD nativo.
"""La referencia INSERT es el portador único; sus trazos no son objetos BIM.

Las órdenes nativas editan ese INSERT. No hay un segundo editor ni un modelo
3D persistido aparte: las piezas y los sólidos se derivan de los mismos datos ARQ.
"""

import hashlib
import json
import math
import uuid

from core.actions import AddEntityCommand

from . import muebles_catalogo
from .architectural import guardar_datos_bim as _xdata, metadata
from .geom.soldadura import TOLERANCIA
from .incidencias_ejecucion import primero

CAPA = "ARQ-MOBILIARIO"
KIND = "furniture"


def posicion(valores):
    """Punto XY finito; la cota pertenece a la definición y no al clic de planta."""
    try:
        punto = [float(valores[0]), float(valores[1])]
    except (IndexError, TypeError, ValueError, OverflowError):
        raise ValueError("Punto de mobiliario no válido") from None
    if not all(math.isfinite(valor) for valor in punto):
        raise ValueError("Punto de mobiliario no finito")
    return punto


def puntos_planta(datos, puntos):
    """Lleva trazos locales a planta con los parámetros guardados en la pieza."""
    angulo = math.radians(datos["rotation"])
    coseno = math.cos(angulo)
    seno = math.sin(angulo)
    signo = -1 if datos.get("mirrored") else 1
    x, y = datos["position"]
    return [
        (x + a * coseno - signo * b * seno, y + a * seno + signo * b * coseno)
        for a, b in puntos
    ]


def recinto_anfitrion(dibujo, datos):
    """Asocia una huella contenida y su altura a un recinto de su misma planta."""
    from .amueblado_limites import nivel_id
    from .geom import polygon
    from .levels import load

    catalogo = load(dibujo)
    planta = nivel_id(dibujo, datos, catalogo)
    if planta is None:
        return None
    contorno = muebles_catalogo.contorno(datos)
    huella = puntos_planta(datos, contorno)
    piezas = polygon.convex_parts(huella)
    superficie = sum(abs(polygon.area(pieza)) for pieza in piezas)
    candidatos = []
    for entidad in dibujo.modelspace():
        registro = metadata(entidad) or {}
        if registro.get("kind") != "space" or entidad.dxftype() != "LWPOLYLINE":
            continue
        if nivel_id(dibujo, registro, catalogo) != planta:
            continue
        suelo = float(registro.get("base", 0))
        techo = suelo + float(registro.get("height", 0))
        if (
            datos["base"] < suelo - TOLERANCIA
            or datos["base"] + datos["height"] > techo + TOLERANCIA
        ):
            continue
        contorno = [tuple(p[:2]) for p in entidad.get_points("xy")]
        interiores = polygon.convex_parts(contorno)
        for isla in registro.get("islands", ()):
            interiores = polygon.subtract(interiores, isla)
        contenida = polygon.overlap_area(piezas, interiores)
        if abs(superficie - contenida) <= TOLERANCIA * max(1, superficie):
            candidatos.append(registro["id"])
    # Un recinto duplicado o una pieza entre dos recintos no recibe un anfitrión arbitrario.
    return candidatos[0] if len(candidatos) == 1 else None


def nombre_bloque(datos):
    """El recurso se comparte por su geometría, sin confundirlo con la identidad BIM."""
    contenido = json.dumps(muebles_catalogo.simbolo(datos), sort_keys=True,
                           separators=(",", ":"), allow_nan=False).encode('utf-8')
    return 'ARQ_MOB_' + hashlib.sha256(contenido).hexdigest()


def dibujar_bloque(bloque, datos):
    """Inserción y edición usan exactamente los mismos trazos del catálogo."""
    for trazo in muebles_catalogo.simbolo(datos):
        bloque.add_lwpolyline(trazo['points'], close=trazo['closed'],
                             dxfattribs={'layer': '0', 'color': 0})


class CrearMueble(AddEntityCommand):
    """El diario nativo conserva la entidad; el bloque se retira si deja de usarse."""

    def __init__(self, punto, datos):
        self.datos = muebles_catalogo.validar(datos)
        self.datos.pop("auto_recinto", None)
        self.datos.update(
            kind=KIND,
            schema=1,
            id=uuid.uuid4().hex,
            position=posicion(punto),
            mirrored=bool(self.datos.get("mirrored", False)),
        )
        # ESCALA cambia el tamaño de lo dibujado, no añade componentes. Guardar
        # esta decisión permite reconstruir exactamente la misma pieza después.
        if self.datos["furniture_type"] in (
            "mesa_comedor",
            "mesa_redonda",
            "mesa_ovalada",
        ):
            self.datos["chairs"] = muebles_catalogo.sillas_mesa(self.datos)
        if self.datos["furniture_type"] in (
            "encimera_recta",
            "modulo_bajo",
            "modulo_alto",
            "isla_cocina",
            "libreria",
            "estanteria",
        ):
            self.datos["modules"] = muebles_catalogo.modulos_encimera(self.datos)
        from .muebles_frentes import TIPOS, cantidad, lateral

        if self.datos["furniture_type"] in TIPOS:
            self.datos["modules"] = cantidad(self.datos)
        if self.datos["furniture_type"] == "encimera_l":
            self.datos["side_modules"] = lateral(self.datos)
        # La identidad de la pieza sigue siendo un UUID. Esta huella exacta
        # solo comparte un recurso de dibujo; no identifica objetos ni aproxima
        # puntos. Posición, giro, cota y alto no duplican una geometría 2D igual.
        self.nombre_bloque = nombre_bloque(self.datos)
        self.bloque_creado = False
        super().__init__("ARQ insertar mobiliario", self._crear_referencia, layer=CAPA)

    def _crear_bloque(self, dibujo):
        if self.nombre_bloque in dibujo.blocks:
            return
        bloque = dibujo.blocks.new(self.nombre_bloque)
        self.bloque_creado = True
        dibujar_bloque(bloque, self.datos)

    def _crear_referencia(self, espacio):
        from .levels import load

        catalogo = load(espacio.doc)
        nivel = primero((
            nivel
            for nivel in catalogo["levels"]
            if nivel["id"] == self.datos.get("level_id", catalogo["active"])
        ), "el nivel no figura en el catálogo de niveles")
        self.datos.update(
            level=nivel["name"],
            level_id=nivel["id"],
            level_offset=self.datos["base"] - nivel["elevation"],
        )
        self.datos["space_id"] = recinto_anfitrion(espacio.doc, self.datos)
        atributos = {'rotation': self.datos['rotation']}
        if self.datos.get('mirrored'):
            atributos['yscale'] = -1
        entidad = espacio.add_blockref(
            self.nombre_bloque,
            (*self.datos["position"], nivel["elevation"]),
            dxfattribs=atributos,
        )
        return _xdata(espacio, entidad, self.datos)

    def do(self, document):
        from .level_layers import require_new

        from .levels import load

        catalogo = load(document.doc)
        identidad = self.datos.get("level_id", catalogo["active"])
        nivel = next((n for n in catalogo["levels"] if n["id"] == identidad), None)
        if nivel is None:
            raise ValueError("La planta elegida ya no existe")
        self.datos.update(
            level_id=identidad,
            level=nivel["name"],
            level_offset=self.datos["base"] - nivel["elevation"],
        )
        require_new(document.doc, self.datos)
        if CAPA in document.doc.layers and document.doc.layers.get(CAPA).is_locked():
            raise ValueError("La capa de mobiliario está bloqueada")
        self._crear_bloque(document.doc)
        super().do(document)

    def undo(self, document):
        super().undo(document)
        if self.bloque_creado and self.nombre_bloque in document.doc.blocks:
            # Otra referencia CAD podría compartirlo. Nunca se purga un bloque en uso.
            from ezdxf.lldxf.const import DXFBlockInUseError

            try:
                document.doc.blocks.delete_block(self.nombre_bloque, safe=True)
            except DXFBlockInUseError:  # el bloque compartido sigue en uso y no debe purgarse
                pass


def insertar(ctx, punto, datos):
    """Valida antes de mutar y añade capa, definición y referencia en un Deshacer."""
    from core.layers import NewLayerCommand
    from .compat import require_document
    from .level_layers import RouteLevels
    from .transactions import SafeArchitecturalCommand

    documento = require_document(ctx)
    orden = CrearMueble(punto, datos)
    pasos = []
    if CAPA not in documento.doc.layers:
        pasos.append(NewLayerCommand(CAPA, color=6))
    pasos.extend((orden, RouteLevels()))
    ctx.execute(SafeArchitecturalCommand("ARQ mobiliario 2D", pasos))
    return orden

guardar_datos_bim = _xdata
