# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: COTASVISTA: pone, cambia o quita las cotas de alturas de los alzados y las secciones ya dibujados.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
from __future__ import annotations

from tools.base import Tool

from . import vistas_cotas as VC
from .architectural import metadata
from .compat import require_document
from .incidencias_ejecucion import ERRORES_ORDEN, registrar


def aplicar(contexto, anclas, elegidas):
    """Rehace esas vistas con las filas elegidas, en un solo Deshacer. Devuelve cuántas cambian."""
    from .transactions import SafeArchitecturalCommand
    from .vistas_arq import VistaArq
    from .vistas_edicion import comprobar_edicion, normalizar

    dibujo = require_document(contexto).doc
    elegidas, cambios, comun = VC.leer(elegidas), [], {}
    for ancla in anclas:
        if list((metadata(ancla) or {}).get(VC.CLAVE) or ()) == elegidas:
            continue
        comprobar_edicion(dibujo, ancla)
        cambios.append(VistaArq(normalizar(ancla, {"accion": "editar", VC.CLAVE: elegidas}), ancla, comun))
    if cambios:
        contexto.execute(SafeArchitecturalCommand("ARQ cotas de alturas", cambios))
    return len(cambios)


class CotasVistaTool(Tool):
    name = "COTASVISTA"
    entity_picker = True

    def start(self):
        self.name = type(self).name
        self.elegidas = list(VC.FILAS)
        self._pedir()

    def _pedir(self):
        estado = "/".join(f"{titulo}={'Sí' if fila in self.elegidas else 'No'}"
                          for fila, titulo in (("huecos", "Huecos"), ("niveles", "Niveles"), ("total", "Total")))
        self.prompt(f"{self.name}: designe un alzado o una sección [{estado}/toDas/Quitar]:")

    def on_option(self, texto):
        clave = str(texto).strip().casefold().split("=")[0]
        fila = {"h": "huecos", "huecos": "huecos", "n": "niveles", "niveles": "niveles", "t": "total", "total": "total"}.get(clave)
        if fila:
            self.elegidas = VC.leer([f for f in VC.FILAS if (f in self.elegidas) != (f == fila)])
            self._pedir()
            return True
        if clave in ("q", "quitar"):
            self.elegidas = []
            self.ctx.echo(f"{self.name}: se quitarán las cotas de la vista que designe.")
            self._pedir()
            return True
        if clave in ("d", "todas"):
            from .vistas_arq import vistas

            self._aplicar([e for e, m in vistas(require_document(self.ctx).doc) if m["tipo"] != "perspectiva"])
            return True
        return False

    def on_point(self, punto):
        from .vistas_edicion import fuente

        try:
            designada = self.ctx.services.pick_entity(punto)
            datos = metadata(designada) or {} if designada is not None else {}
            if datos.get("kind") not in ("arq_view", "arq_view_detail"):
                raise ValueError("designe una línea de un alzado o de una sección")
            ancla = fuente(require_document(self.ctx).doc, designada)
            if metadata(ancla)["tipo"] == "perspectiva":
                raise ValueError("una perspectiva no tiene escala: no se puede acotar")
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"{self.name}: {error}")
            self._pedir()
            return
        self._aplicar([ancla])

    def _aplicar(self, anclas):
        try:
            cuantas = aplicar(self.ctx, anclas, self.elegidas)
        except ERRORES_ORDEN as error:
            registrar(self.name, error)
            self.ctx.echo(f"{self.name}: {error}")
            self._pedir()
            return
        self.ctx.echo(f"{self.name}: {cuantas} vistas cambiadas." if cuantas else f"{self.name}: no hay nada que cambiar.")
        self.ctx.finish()

    def on_enter(self):
        self.ctx.finish()
