# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: COTAVECINO, la cota de un muro a su vecino paralelo por la línea de órdenes, con su candado.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Orden COTAVECINO: lo mismo que las cotas a vecinos de la selección, sin ventana.

Designe un muro recto; la orden dice la distancia libre hasta el muro paralelo de
cada lado (A, a la izquierda del sentido del muro; B, a la derecha). Elija el lado
si hay dos y escriba la distancia nueva para trasladarlo, ``Candado`` para que siga
a ese vecino o ``Quitar`` para soltarlo. Un solo Deshacer.
"""
from __future__ import annotations

from tools.base import Tool

from .architectural import metadata
from .compat import require_document
from .incidencias_ejecucion import primero

LETRAS = {"vecino_a": "A", "vecino_b": "B"}


def describir(datos, documento):
    from .temp_dims import fmt

    salida = []
    for rol, vecino in sorted(datos.get("vecinos", {}).items()):
        candado = " (con candado)" if datos["candados"].get(rol) else ""
        salida.append(f"{LETRAS[rol]}: {fmt(vecino['distancia'], documento)} m{candado}")
    return salida


class CotaVecinoTool(Tool):
    name = "COTAVECINO"
    wants_selection = True

    def start(self):
        self.name = type(self).name
        self.datos, self.rol = None, None

    def on_selection(self, entidades):
        from .arq_properties import resolve_arch_entity
        from .cotas_muro_modelo import medir

        documento = require_document(self.ctx)
        muros = {}
        for entidad in entidades:
            fuente = entidad if (metadata(entidad) or {}).get("kind") == "wall" else resolve_arch_entity(documento, entidad)[0]
            if fuente is not None and (metadata(fuente) or {}).get("kind") == "wall":
                muros[metadata(fuente)["id"]] = fuente
        if len(muros) != 1:
            self.ctx.echo(f"{self.name}: designe un solo muro recto")
            self.ctx.finish()
            return
        try:
            self.datos = medir(self.ctx, primero((iter(muros.values())), "no se encuentra el dato buscado"))
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return
        lineas = describir(self.datos, documento)
        if not lineas:
            self.ctx.echo(f"{self.name}: el muro no tiene ningún muro paralelo enfrente en su planta")
            self.ctx.finish()
            return
        self.ctx.echo(f"{self.name}: distancia libre a los vecinos: " + "; ".join(lineas))
        roles = sorted(self.datos["vecinos"])
        if len(roles) == 1:
            self.rol = roles[0]
            self._pide()
        else:
            self.ctx.prompt(f"{self.name}: lado [A/B]:")

    def _pide(self):
        self.ctx.prompt(f"{self.name}: distancia libre al vecino {LETRAS[self.rol]} (m o cm) [Candado/Quitar]:")

    def on_option(self, texto):
        from .cotas_muro_modelo import alternar_candado, aplicar

        if self.datos is None:
            return False
        clave = texto.strip().lower()
        if self.rol is None:
            rol = {"a": "vecino_a", "b": "vecino_b"}.get(clave)
            if rol not in self.datos["vecinos"]:
                self.ctx.prompt(f"{self.name}: lado [A/B]:")
                return True
            self.rol = rol
            self._pide()
            return True
        try:
            if clave in ("candado", "c", "quitar", "q"):
                quiere = clave in ("candado", "c")
                if quiere == bool(self.datos["candados"].get(self.rol)):
                    self.ctx.echo(f"{self.name}: la cota ya está {'con' if quiere else 'sin'} candado")
                else:
                    puesto = alternar_candado(self.ctx, self.datos, self.rol)
                    self.ctx.echo(f"{self.name}: " + ("con candado; el muro seguirá a su vecino" if puesto
                                                     else "sin candado"))
            elif aplicar(self.ctx, self.datos, self.rol, texto):
                self.ctx.echo(f"{self.name}: muro trasladado; sus encuentros le siguen")
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            self._pide()
            return True
        self.ctx.finish()
        return True

    def on_enter(self):
        self.ctx.finish()
