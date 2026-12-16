# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: FUEGOARQ declara la resistencia al fuego de la selección o de sus tipologías.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Orden FUEGOARQ: designe muros, puertas, pilares, forjados o ascensores y escriba su clase.

``Tipo`` la guarda en las tipologías de lo designado: vale para todos sus
elementos, también los que se dibujen después. Un solo Deshacer.
"""
from __future__ import annotations

from tools.base import Tool

from . import fuego
from .architectural import metadata
from .compat import require_document

NOMBRES = {"wall": "muros", "opening": "puertas y ventanas", "column": "pilares", "slab": "forjados",
           "elevator": "ascensores"}


def fuentes(documento, entidades):
    """{id: entidad} de los elementos que admiten clase, sin repetir."""
    from .arq_properties import resolve_arch_entity

    salida = {}
    for entidad in entidades:
        datos = metadata(entidad) or {}
        fuente = entidad if datos.get("kind") in fuego.KINDS else resolve_arch_entity(documento, entidad)[0]
        registro = (metadata(fuente) or {}) if fuente is not None else {}
        if registro.get("kind") in fuego.KINDS and not registro.get("cabinet") and not registro.get("_cabinet_front"):
            salida[registro["id"]] = fuente
    return salida


def en_tipologias(documento, por_id, clase, campo=fuego.CAMPO, leer=fuego.normalizar):
    """(parámetros nuevos, nombres de las tipologías cambiadas, elementos sin tipología)."""
    from copy import deepcopy

    from . import tipologias as T
    from .parameters_arq import load_defaults

    valores = load_defaults(documento)
    elegidas, sueltos = {}, 0
    for entidad in por_id.values():
        registro = metadata(entidad)
        familia = T.FAMILIA_DE_KIND.get(registro["kind"])
        tipo = T.tipologia_de(valores, familia, registro)[0] if familia else None
        if tipo is None:
            sueltos += 1
        else:
            elegidas[familia, tipo["id"]] = (registro["kind"], tipo["name"])
    nuevos = deepcopy(valores)
    for (familia, ident), (kind, _nombre) in elegidas.items():
        clave = T.FAMILIAS[familia][1]
        tipos = T.lista(valores, familia)
        for tipo in tipos:
            if tipo["id"] == ident:
                tipo.pop(campo, None)
                if clase:
                    tipo[campo] = leer(clase, kind)
        nuevos[clave] = tipos
    return nuevos, sorted(nombre for _k, nombre in elegidas.values()), sueltos


def asignar(ctx, entidades, clase, en_tipo=False):
    """Declara ``clase`` ("" la quita). Devuelve (cambios, avisos)."""
    from .architectural_v10 import EditArchitecturalCommand
    from .level_layers import require_unlocked
    from .parameters_arq import SetArchitecturalDefaults, load_defaults
    from .transactions import SafeArchitecturalCommand

    documento = require_document(ctx)
    por_id = fuentes(documento, entidades)
    if not por_id:
        raise ValueError("la selección no tiene muros, puertas, pilares, forjados ni ascensores")
    if en_tipo:
        nuevos, nombres, sueltos = en_tipologias(documento, por_id, clase)
        avisos = [f"{sueltos} elemento(s) sin tipología: declárelos sin la opción Tipo"] if sueltos else []
        if not nombres or nuevos == load_defaults(documento):
            return 0, avisos
        ctx.execute(SafeArchitecturalCommand("ARQ resistencia al fuego", [SetArchitecturalDefaults(nuevos)]))
        return len(nombres), [*avisos, "Tipologías: " + ", ".join(nombres)]
    pasos = []
    for entidad in por_id.values():
        registro = metadata(entidad)
        nuevo = {k: v for k, v in registro.items() if k != fuego.CAMPO}
        if clase:
            nuevo[fuego.CAMPO] = fuego.normalizar(clase, registro["kind"])
        if nuevo != registro:
            require_unlocked(documento, entidad)
            pasos.append(EditArchitecturalCommand(entidad, nuevo))
    if pasos:
        ctx.execute(SafeArchitecturalCommand("ARQ resistencia al fuego", pasos))
    return len(pasos), []


def informe(documento, por_id):
    """Una línea por clase de elemento con lo que tiene declarado."""
    from .parameters_arq import load_defaults

    declaradas, grupos = fuego.Declaradas(load_defaults(documento)), {}
    for entidad in por_id.values():
        registro = metadata(entidad)
        clase, origen = declaradas.de(registro)
        texto = f"{clase} (de su tipo)" if origen == "tipo" else clase or "sin declarar"
        cuenta = grupos.setdefault(registro["kind"], {})
        cuenta[texto] = cuenta.get(texto, 0) + 1
    return [f"{NOMBRES[k]}: " + ", ".join(f"{n} {t}" for t, n in sorted(c.items())) for k, c in grupos.items()]


class FuegoTool(Tool):
    name = "FUEGOARQ"
    wants_selection = True

    def start(self):
        self.name = type(self).name
        self.seleccion, self.en_tipo = None, False

    def on_selection(self, entidades):
        documento = require_document(self.ctx)
        self.seleccion = list(entidades)
        por_id = fuentes(documento, self.seleccion)
        if not por_id:
            if self.seleccion:
                self.ctx.echo("FUEGOARQ: la selección no tiene muros, puertas, pilares, forjados ni ascensores")
            self.ctx.finish()
            return
        for linea in informe(documento, por_id):
            self.ctx.echo("FUEGOARQ: " + linea)
        self._pide()

    def _pide(self):
        donde = "sus tipologías" if self.en_tipo else "los elementos designados"
        self.ctx.prompt(f"Resistencia al fuego para {donde} (p. ej. EI 60) "
                        f"[{'Elementos' if self.en_tipo else 'Tipo'}/Quitar]:")

    def on_option(self, texto):
        if self.seleccion is None:
            return False
        clave = texto.strip().lower()
        if clave in ("tipo", "t", "elementos", "el"):
            self.en_tipo = clave in ("tipo", "t")
            self._pide()
            return True
        clase = "" if clave in ("quitar", "q") else texto.strip()
        try:
            if clase:
                fuego.leer(clase)
            cambios, avisos = asignar(self.ctx, self.seleccion, clase, self.en_tipo)
        except ValueError as error:
            self.ctx.echo("FUEGOARQ: " + str(error))
            self._pide()
            return True
        for aviso in avisos:
            self.ctx.echo("FUEGOARQ: " + aviso)
        self.ctx.echo(f"FUEGOARQ: {cambios} {'tipología(s)' if self.en_tipo else 'elemento(s)'} cambiados")
        self.ctx.finish()
        return True

    def on_enter(self):
        self.ctx.finish()
