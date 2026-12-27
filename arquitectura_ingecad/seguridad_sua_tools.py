# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CLASESSUA declara la clase de los vidrios y de los suelos de lo designado.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Orden CLASESSUA: designe carpinterías, recintos o escaleras y escriba su clase.

Si la selección tiene de los dos, pregunta primero el suelo y después el vidrio;
Intro deja uno como está. Todo se guarda en un solo Deshacer.
"""
from __future__ import annotations

from tools.base import Tool

from . import seguridad_sua as S
from .architectural import metadata
from .compat import require_document

NOMBRES = {"opening": "carpinterías", "space": "recintos", "stair": "escaleras"}
#: qué se pregunta: (campo, clases de elemento, lectura, pregunta)
PREGUNTAS = {
    "suelo": (S.SUELO, ("space", "stair"), S.leer_suelo, "Clase del suelo de 0 a 3, o ensayo (p. ej. Rd 40)"),
    "vidrio": (S.VIDRIO, ("opening",), S.leer_vidrio, "Clase del vidrio (p. ej. 1(B)1, o barrera)"),
}


def fuentes(documento, entidades):
    """{id: entidad} de carpinterías con vidrio posible, recintos y escaleras, sin repetir."""
    from .arq_properties import resolve_arch_entity

    salida = {}
    for entidad in entidades:
        fuente = entidad if (metadata(entidad) or {}).get("kind") in NOMBRES else resolve_arch_entity(documento, entidad)[0]
        registro = (metadata(fuente) or {}) if fuente is not None else {}
        if registro.get("kind") not in NOMBRES or registro.get("cabinet") or registro.get("_cabinet_front"):
            continue
        if registro["kind"] == "opening" and registro.get("type") == "gap":
            continue
        salida[registro["id"]] = fuente
    return salida


def asignar(ctx, por_id, respuestas, en_tipo=False):
    """Guarda ``respuestas`` {"suelo"|"vidrio": texto; "" lo quita}. Devuelve (cambios, avisos)."""
    from .architectural_v10 import EditArchitecturalCommand
    from .fuego_tools import en_tipologias
    from .level_layers import require_unlocked
    from .parameters_arq import SetArchitecturalDefaults, load_defaults
    from .transactions import SafeArchitecturalCommand

    documento = require_document(ctx)
    pasos, avisos, cambios = [], [], 0
    nuevos = {ident: dict(metadata(e)) for ident, e in por_id.items()}
    for cual, texto in respuestas.items():
        campo, clases, leer, _pregunta = PREGUNTAS[cual]
        valor = leer(texto) if texto != "" else None
        elegidos = {i: e for i, e in por_id.items() if metadata(e)["kind"] in clases}
        if cual == "vidrio" and en_tipo:
            valores, nombres, sueltos = en_tipologias(documento, elegidos, texto, campo, leer)
            if sueltos:
                avisos.append(f"{sueltos} carpinterías sin tipología: declárelas sin la opción Tipo")
            if nombres and valores != load_defaults(documento):
                pasos.append(SetArchitecturalDefaults(valores))
                cambios += len(nombres)
                avisos.append("Tipologías: " + ", ".join(nombres))
            continue
        for ident in elegidos:
            nuevos[ident].pop(campo, None)
            if valor is not None:
                nuevos[ident][campo] = valor
    for ident, entidad in por_id.items():
        if nuevos[ident] != metadata(entidad):
            require_unlocked(documento, entidad)
            pasos.append(EditArchitecturalCommand(entidad, nuevos[ident]))
            cambios += 1
    if pasos:
        ctx.execute(SafeArchitecturalCommand("ARQ clases DB-SUA", pasos))
    return cambios, avisos


def informe(documento, por_id):
    """Una línea por clase de elemento con lo que tiene declarado."""
    from .fuego import Declaradas
    from .parameters_arq import load_defaults

    vidrios, grupos = Declaradas(load_defaults(documento), S.VIDRIO, S.leer_vidrio), {}
    for entidad in por_id.values():
        registro = metadata(entidad)
        if registro["kind"] == "opening":
            clase, origen = vidrios.de(registro)
            texto = f"{clase} (de su tipo)" if origen == "tipo" else clase or "sin declarar"
        else:
            clase = S.suelo_de(registro)
            texto = "sin declarar" if clase is None else f"clase {clase}"
        cuenta = grupos.setdefault(registro["kind"], {})
        cuenta[texto] = cuenta.get(texto, 0) + 1
    return [f"{NOMBRES[k]}: " + ", ".join(f"{n} {t}" for t, n in sorted(c.items())) for k, c in grupos.items()]


class ClasesSuaTool(Tool):
    name = "CLASESSUA"
    wants_selection = True

    def start(self):
        self.name = type(self).name
        self.paso, self.por_id = "seleccion", {}
        self.pendientes, self.respuestas, self.en_tipo = [], {}, False

    def on_selection(self, entidades):
        self.por_id = fuentes(require_document(self.ctx), entidades)
        if self.por_id:
            self._empieza()
        elif entidades:
            self.ctx.echo("CLASESSUA: la selección no tiene carpinterías, recintos ni escaleras")
            self.ctx.finish()
        else:
            self.paso = "clic"
            self.ctx.prompt("Haga clic dentro de cada recinto; Intro para seguir [Todos]:")

    def on_point(self, punto):
        from .unidades_tools import recinto_en_punto as _en_punto

        if self.paso != "clic":
            return
        encontrado = _en_punto(require_document(self.ctx), punto[:2])
        if encontrado is None:
            self.ctx.echo("CLASESSUA: ahí no hay ningún recinto de la planta activa")
            return
        registro = metadata(encontrado)
        self.por_id[registro["id"]] = encontrado
        self.ctx.echo(f"CLASESSUA: {registro.get('name') or 'Recinto'} añadido")

    def _empieza(self):
        self.paso = "clase"
        clases = {metadata(e)["kind"] for e in self.por_id.values()}
        self.pendientes = [c for c, (_campo, kinds, _l, _p) in PREGUNTAS.items() if clases & set(kinds)]
        for linea in informe(require_document(self.ctx), self.por_id):
            self.ctx.echo("CLASESSUA: " + linea)
        self._pide()

    def _pide(self):
        if not self.pendientes:
            self._termina()
            return
        cual = self.pendientes[0]
        opciones = "Quitar"
        if cual == "vidrio":
            opciones = ("Elementos" if self.en_tipo else "Tipo") + "/Quitar"
        donde = " para sus tipologías" if cual == "vidrio" and self.en_tipo else ""
        self.ctx.prompt(f"{PREGUNTAS[cual][3]}{donde} [{opciones}] <sin cambios>:")

    def on_option(self, texto):
        clave = texto.strip().lower()
        if self.paso == "clic" and clave in ("todos", "t"):
            from .unidades_tools import recintos

            self.por_id = {m["id"]: e for e, m in recintos(require_document(self.ctx))}
            if self.por_id:
                self._empieza()
            else:
                self.ctx.echo("CLASESSUA: no hay recintos en el dibujo")
                self.ctx.finish()
            return True
        if self.paso != "clase" or not self.pendientes:
            return False
        cual = self.pendientes[0]
        if cual == "vidrio" and clave in ("tipo", "t", "elementos", "el"):
            self.en_tipo = clave in ("tipo", "t")
            self._pide()
            return True
        if clave in ("quitar", "q"):
            self.respuestas[cual] = ""
        else:
            try:
                PREGUNTAS[cual][2](texto.strip())
            except ValueError as error:
                self.ctx.echo("CLASESSUA: " + str(error))
                self._pide()
                return True
            self.respuestas[cual] = texto.strip()
        self.pendientes.pop(0)
        self._pide()
        return True

    def on_enter(self):
        if self.paso == "clic" and self.por_id:
            self._empieza()
        elif self.paso == "clase" and self.pendientes:
            self.pendientes.pop(0)
            self._pide()
        else:
            self.ctx.finish()

    def _termina(self):
        if self.respuestas:
            try:
                cambios, avisos = asignar(self.ctx, self.por_id, self.respuestas, self.en_tipo)
            except ValueError as error:
                self.ctx.echo("CLASESSUA: " + str(error))
            else:
                for aviso in avisos:
                    self.ctx.echo("CLASESSUA: " + aviso)
                self.ctx.echo(f"CLASESSUA: {cambios} cambiados")
        self.ctx.finish()
