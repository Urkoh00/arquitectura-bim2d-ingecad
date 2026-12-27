# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: COPIARPLANTA: copia una planta, o los elementos elegidos, a otros niveles del edificio.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Copia de elementos BIM entre plantas, sin interfaz.

Cada copia es un elemento nuevo: identidad propia, mismo sitio en planta y la
misma altura sobre su nivel. Las referencias se rehacen dentro de la copia (una
carpintería pertenece al muro copiado, no al de origen).

Si las plantas no tienen la misma altura, lo que llega hasta el techo crece o
mengua lo mismo que la planta. Lo que no llega (antepechos, muretes) conserva
su altura.

No se copian cubiertas, ascensores ni bajantes: pertenecen a todo el edificio.
"""
from __future__ import annotations

import math
import uuid
from copy import deepcopy

from core.commands import Command

from .architectural import guardar_datos_bim as _xdata, metadata, reenlazar
from .geom.polygon import point_in_polygon
from .levels import load
from .incidencias_ejecucion import primero

CLASES = {"wall": "Muros y barandillas", "opening": "Carpinterías y armarios", "column": "Pilares",
          "slab": "Forjados", "space": "Recintos", "virtual_partition": "Particiones virtuales",
          "furniture": "Mobiliario", "stair": "Escaleras", "ramp": "Rampas"}
#: no se copian: un solo elemento atraviesa o remata el edificio
DEL_EDIFICIO = {"roof": "cubiertas", "elevator": "ascensores", "drain": "bajantes"}
#: un muro o un pilar llega al techo si le falta menos que esto (forjado incluido)
HASTA_EL_TECHO = 0.60
MISMO_SITIO = 1e-4
DE_LA_UNIDAD = ("unidad_uso", "unidad_tipo", "unidad_accesible")


def niveles(dibujo):
    """Los niveles, de abajo arriba. Error si los elementos aún no están repartidos por plantas."""
    catalogo = load(dibujo)
    orden = sorted(catalogo["levels"], key=lambda v: v["elevation"])
    if not catalogo.get("layer_managed"):
        raise ValueError("Defina antes las plantas del edificio con NIVELES")
    if len(orden) < 2:
        raise ValueError("El edificio tiene una sola planta; añada las demás con NIVELES")
    return orden


def inventario(dibujo, entidades=None):
    """{nivel: {clase: [entidad]}} del dibujo o de ``entidades``; las carpinterías van con su muro."""
    fuentes = {m["id"]: (e, m) for e in dibujo.modelspace() if (m := metadata(e) or {}).get("id")
               and m.get("kind") in (*CLASES, *DEL_EDIFICIO)}
    if entidades is None:
        ids = set(fuentes)
    else:
        ids = {i for e in entidades for i in _propietarios(metadata(e) or {}) if i in fuentes}
        # Un muro trae siempre sus carpinterías, aunque solo se haya designado una cara.
        ids |= {i for i, (_e, m) in fuentes.items() if m["kind"] == "opening" and m.get("wall_id") in ids}
    salida = {}
    for ident in ids:
        entidad, datos = fuentes[ident]
        if datos["kind"] == "opening":
            muro = fuentes.get(datos.get("wall_id"))
            if muro is None or datos["wall_id"] not in ids:
                continue
            nivel = muro[1].get("level_id")
        else:
            nivel = datos.get("level_id")
        salida.setdefault(nivel, {}).setdefault(datos["kind"], []).append(entidad)
    for clases in salida.values():
        for lista in clases.values():
            lista.sort(key=lambda e: int(e.dxf.handle, 16))
    return salida


def _propietarios(datos):
    """Identidades que designa una entidad: la suya o la del elemento que representa."""
    if datos.get("kind") in CLASES or datos.get("kind") in DEL_EDIFICIO:
        return [datos.get("id")]
    propias = [datos[k] for k in ("opening_id", "space_id", "column_id") if datos.get(k)]
    return propias or list(datos.get("wall_ids") or ())


def _altura(orden, ident):
    """Distancia del nivel al siguiente; None en el último."""
    i = primero((i for i, v in enumerate(orden) if v["id"] == ident), "no se encuentra el dato buscado")
    return orden[i + 1]["elevation"] - orden[i]["elevation"] if i + 1 < len(orden) else None


class _Plan:
    """Los registros nuevos de un nivel de destino, con los avisos que hay que dar."""

    def __init__(self, dibujo, orden, origen, destino, ajustar, avisos):
        self.dibujo, self.orden, self.avisos = dibujo, orden, avisos
        self.catalogo = load(dibujo)
        self.origen = primero((v for v in orden if v["id"] == origen), "no se encuentra el dato buscado")
        self.destino = primero((v for v in orden if v["id"] == destino), "no se encuentra el dato buscado")
        self.h0, self.h1 = _altura(orden, origen), _altura(orden, destino)
        self.ajustar = ajustar
        self.muros = {}

    def avisar(self, texto):
        if texto not in self.avisos:
            self.avisos.append(texto)

    def _altura_nueva(self, datos):
        """La altura de un elemento que arranca en el suelo, en la planta de destino."""
        altura = float(datos["height"])
        if not self.ajustar or self.h0 is None or self.h1 is None or abs(self.h0 - self.h1) < 1e-9:
            return altura
        desfase = float(datos["base"]) - self.origen["elevation"]
        if desfase + altura < self.h0 - HASTA_EL_TECHO or datos.get("wall_category") == "defensa":
            return altura
        return altura + self.h1 - self.h0

    def _restriccion(self, datos):
        """Coronación ligada a un nivel: sube o baja el mismo número de plantas."""
        modo = datos.get("height_constraint", "fixed")
        if modo == "level":
            posicion = {v["id"]: i for i, v in enumerate(self.orden)}
            arriba = posicion.get(datos.get("top_level_id"))
            nueva = (None if arriba is None else
                     arriba + posicion[self.destino["id"]] - posicion[self.origen["id"]])
            if nueva is not None and 0 <= nueva < len(self.orden):
                if datos.get("top_reference") == "slab_underside":
                    # El forjado de arriba es otro: se conserva su distancia al nivel.
                    cima = float(datos["base"]) + float(datos["height"])
                    datos["top_offset"] = cima - self.orden[arriba]["elevation"]
                    datos["top_reference"] = "level"
                datos.pop("top_slab_id", None)
                datos["top_level_id"] = self.orden[nueva]["id"]
                return True
            self.avisar("Sin planta superior en el destino: los muros y pilares ligados a ella quedan con altura fija")
        elif modo == "roof":
            self.avisar("Los muros hasta la cubierta se copian con altura fija")
        if modo != "fixed":
            datos["height_constraint"] = "fixed"
            for clave in ("top_level_id", "top_offset", "top_slab_id", "top_reference", "roof_id"):
                datos.pop(clave, None)
        return False

    def registro(self, entidad):
        datos = deepcopy(metadata(entidad))
        clase = datos["kind"]
        if clase == "slab":
            from .slabs import read
            datos = deepcopy(read(entidad))
        anterior = datos["id"]
        datos.update(id=uuid.uuid4().hex, copied_from=anterior)
        datos.pop("legacy_level", None)
        if clase == "opening":
            datos["wall_id"] = self.muros[datos["wall_id"]]
            return datos
        desfase = float(datos.get("base", 0.0)) - self.origen["elevation"]
        antes = deepcopy(datos)
        datos.update(level_id=self.destino["id"], level=self.destino["name"],
                     base=self.destino["elevation"] + desfase)
        if clase != "virtual_partition":
            datos["level_offset"] = desfase
        if clase in ("wall", "column"):
            if self._restriccion(datos):
                from .wall_constraints import resolve
                datos["base_offset"] = desfase
                datos = resolve(datos, self.catalogo, self.dibujo)
            else:
                datos["height"] = self._altura_nueva(antes)
            if clase == "wall":
                self.muros[anterior] = datos["id"]
        elif clase == "slab":
            antiguos = datos.get("hole_ids", ())
            datos["hole_ids"] = [uuid.uuid4().hex for _ in datos.get("holes", ())]
            if datos.get("stair_holes"):      # siguen siendo de escalera: se revisan al terminar la orden
                datos["stair_holes"] = {nuevo: datos["stair_holes"][viejo] for viejo, nuevo in
                                        zip(antiguos, datos["hole_ids"]) if viejo in datos["stair_holes"]}
        elif clase == "space":
            datos["height"] = self._altura_nueva(antes)
            if any(datos.get(k) for k in DE_LA_UNIDAD):
                self.avisar("Los recintos copiados no pertenecen a ninguna unidad de uso; asígnela con UNIDADUSO")
            for clave in DE_LA_UNIDAD:
                datos.pop(clave, None)
        elif clase == "virtual_partition":
            datos["height"] = self._altura_nueva(antes)
        elif clase == "furniture":
            datos["space_id"] = None
        elif clase == "stair":
            self._escalera(datos)
        return datos

    def _escalera(self, datos):
        from .escaleras import peldanos_recomendados

        if self.h1 is None:
            self.avisar(f"La escalera copiada en «{self.destino['name']}» no tiene planta a la que subir")
            return
        if not self.ajustar or abs(datos["rise"] - self.h1) < 1e-9 or self.h0 is None or abs(
                datos["rise"] - self.h0) > 1e-6:
            return
        datos["rise"] = self.h1
        if not 0.13 <= self.h1 / datos["risers"] <= 0.175:
            datos["risers"] = peldanos_recomendados(self.h1)
            self.avisar("La altura de planta cambia los peldaños de la escalera copiada; revise su planta")


def _sitio(entidad, datos):
    """Puntos que sitúan el elemento en planta, para saber si ya está en el destino."""
    if datos["kind"] == "slab":
        return [tuple(map(float, p[:2])) for p in datos.get("outer") or ()]
    if entidad.dxftype() == "LWPOLYLINE":
        return [(float(x), float(y)) for x, y in entidad.get_points("xy")]
    punto = entidad.ocs().to_wcs(entidad.dxf.insert)
    return [(float(punto.x), float(punto.y))]


def _mismo(uno, otro):
    if len(uno) != len(otro):
        return False
    return any(all(math.dist(a, b) <= MISMO_SITIO for a, b in zip(uno, orden))
               for orden in (otro, otro[::-1]))


def _ya_esta(entidad, datos, presentes):
    """¿Hay ya un elemento de esa clase en el mismo sitio de la planta de destino?"""
    if datos["kind"] == "space":
        semilla = datos.get("seed") or _sitio(entidad, datos)[0]
        return any(point_in_polygon(semilla, _sitio(e, m)) for e, m in presentes)
    return any(_mismo(_sitio(entidad, datos), _sitio(e, m)) for e, m in presentes)


class CopiarPlantas(Command):
    """Crea las copias. Deshacer las retira; Rehacer repone las mismas entidades."""

    name = "ARQ copiar a otras plantas"
    needs_regen = True

    def __init__(self, documento, grupos, destinos, ajustar=True):
        """``grupos``: {nivel de origen: {clase: [entidad]}}."""
        dibujo = documento.doc
        orden = niveles(dibujo)
        self.avisos, self.copias, self.entidades, self.omitidos = [], [], None, 0
        existentes = inventario(dibujo)
        numero = _ultimo_numero(dibujo)
        conocidos = {v["id"]: v["name"] for v in orden}
        for destino in destinos:
            if destino not in conocidos:
                raise ValueError("Nivel de destino inexistente")
            puestos = 0
            for origen, clases in sorted(grupos.items(), key=lambda g: str(g[0])):
                if origen not in conocidos:
                    raise ValueError("Hay elementos sin planta; asígnela antes con NIVELASIGNAR")
                if origen == destino:
                    continue
                plan = _Plan(dibujo, orden, origen, destino, ajustar, self.avisos)
                for clase in CLASES:                       # los muros, antes que sus carpinterías
                    presentes = [(e, metadata(e)) for e in existentes.get(destino, {}).get(clase, ())]
                    for entidad in clases.get(clase, ()):
                        datos = metadata(entidad)
                        if clase == "opening":
                            if datos["wall_id"] not in plan.muros:
                                self.omitidos += 1         # su muro ya estaba en el destino
                                continue
                        elif _ya_esta(entidad, datos, presentes):
                            self.omitidos += 1
                            continue
                        nuevo = plan.registro(entidad)
                        if clase == "space" and str(nuevo.get("number") or "").isdigit():
                            numero += 1
                            nuevo["number"] = str(numero)
                        self.copias.append((entidad, nuevo))
                        puestos += 1
            self._validar_huecos(destino, conocidos[destino])
            if not puestos:
                self.avisos.append(f"«{conocidos[destino]}» ya tenía esos elementos: no se ha copiado nada")
        if not self.copias:
            raise ValueError("No hay nada que copiar: " + ("; ".join(self.avisos) or
                                                         "elija elementos y una planta distinta de la suya"))
        fuera = sorted({DEL_EDIFICIO[c] for clases in grupos.values() for c in clases if c in DEL_EDIFICIO})
        if fuera:
            self.avisos.append("No se copian " + ", ".join(fuera) + ": son de todo el edificio")

    def _validar_huecos(self, destino, nombre):
        """Una planta más baja puede dejar sin sitio a una ventana: se dice antes de tocar el dibujo."""
        from .architectural import validate_wall

        por_muro = {}
        for _e, m in self.copias:
            if m["kind"] == "opening":
                por_muro.setdefault(m["wall_id"], []).append(m)
        for _e, m in self.copias:
            if m["kind"] == "wall" and m["level_id"] == destino and m["id"] in por_muro:
                try:
                    validate_wall({**m, "openings": sorted(por_muro[m["id"]], key=lambda o: o["offset"])})
                except ValueError as error:
                    raise ValueError(f"Una carpintería no cabe en «{nombre}»: {error}") from error

    def recuento(self):
        """{clase: copias}."""
        salida = {}
        for _e, m in self.copias:
            salida[m["kind"]] = salida.get(m["kind"], 0) + 1
        return salida

    def do(self, document):
        from .level_layers import require_new

        espacio = document.doc.modelspace()
        if self.entidades is not None:
            for entidad in self.entidades:
                reenlazar(espacio, entidad)
            document.dirty = True
            return
        for nivel in {m["level_id"]: m for _e, m in self.copias if m.get("level_id")}.values():
            require_new(document.doc, nivel)
        self.entidades, completo = [], False
        try:
            for origen, datos in self.copias:
                copia = origen.copy()
                espacio.add_entity(copia)
                self.entidades.append(copia)
                if datos["kind"] == "slab":
                    from .slabs import geometria_forjado as _geometry
                    _geometry(copia, datos)
                elif copia.dxftype() == "INSERT":
                    from ezdxf.math import Vec3
                    punto = copia.ocs().to_wcs(copia.dxf.insert)
                    copia.dxf.insert = copia.ocs().from_wcs(
                        Vec3(punto.x, punto.y, datos["base"] - datos["level_offset"]))
                _xdata(espacio, copia, datos)
            document.dirty = True
            completo = True
        finally:
            if not completo:
                self.undo(document)
                self.entidades = None

    def undo(self, document):
        espacio = document.doc.modelspace()
        for entidad in self.entidades or ():
            if entidad.is_alive and entidad.dxf.owner is not None:
                espacio.unlink_entity(entidad)
        document.dirty = True


def _ultimo_numero(dibujo):
    return max((int(m["number"]) for e in dibujo.modelspace() if (m := metadata(e) or {}).get("kind") == "space"
                and str(m.get("number") or "").isdigit()), default=0)


def copiar(ctx, grupos, destinos, ajustar=True):
    """Copia y regenera en un solo Deshacer. Devuelve la orden, con su recuento y sus avisos."""
    from .compat import require_document
    from .transactions import apply_architectural_change

    orden = CopiarPlantas(require_document(ctx), grupos, destinos, ajustar)
    apply_architectural_change(ctx, orden)
    return orden


def filtrar(grupos, origen=None, clases=None):
    """Parte de ``grupos``: un solo nivel y solo las clases elegidas."""
    return {nivel: elegidas for nivel, contenido in grupos.items() if origen in (None, nivel)
            if (elegidas := {c: lista for c, lista in contenido.items()
                             if clases is None or c in clases or c in DEL_EDIFICIO})}

guardar_datos_bim = _xdata
