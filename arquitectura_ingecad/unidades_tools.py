# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: UNIDADUSO (a qué vivienda o zona pertenece cada recinto) y VENTILACIONARQ (caudales del DB-HS 3).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Dos órdenes por línea que guardan datos en los recintos.

UNIDADUSO: designe los rótulos de los recintos, o pulse Intro y haga clic
dentro de ellos; elija Vivienda, Comun, Otro o Quitar, y el nombre de la unidad.
De ahí salen las comprobaciones del DB-HE 1 (3.2), DB-SI y DB-SUA 9.

VENTILACIONARQ: calcula los caudales de cada vivienda (tabla 2.1) ya
equilibrados y, si los adopta, los guarda en sus recintos.

Cada una es un solo paso de Deshacer. Las cuentas están en ``ventilacion_hs3``.
"""
from tools.base import Tool

from .architectural import metadata
from .compat import require_document
from .planta_recintos import UNIDADES

CAMPOS = ("unidad_uso", "unidad_tipo", "unidad_accesible")
OPCIONES = {"vivienda": "vivienda", "v": "vivienda", "comun": "comun", "común": "comun", "c": "comun",
            "otro": "otro", "o": "otro", "quitar": None, "q": None}
NOMBRE_COMUN = "Zonas comunes"
SI = {"si": True, "sí": True, "s": True, "no": False, "n": False}


def recintos(documento):
    """[(entidad, registro)] de los recintos del dibujo."""
    return [(e, m) for e in documento.doc.modelspace() if (m := metadata(e) or {}).get("kind") == "space"]


def unidades(documento):
    """{nombre: tipo} de las unidades ya asignadas."""
    return {m["unidad_uso"]: m.get("unidad_tipo") for _e, m in recintos(documento) if m.get("unidad_uso")}


def nombre_libre(documento, tipo):
    """Nombre que se propone: «Zonas comunes» o el primer «Vivienda N» sin usar."""
    if tipo == "comun":
        return NOMBRE_COMUN
    usados, n = unidades(documento), 1
    while f"{UNIDADES[tipo]} {n}" in usados:
        n += 1
    return f"{UNIDADES[tipo]} {n}"


def asignar(ctx, entidades, tipo, nombre="", accesible=False):
    """Deja la unidad en los recintos, en un solo Deshacer. Devuelve cuántos cambian.

    ``tipo`` None la quita. Una unidad tiene un solo tipo y toda ella es
    accesible o no: al cambiarlo en un recinto cambia en los demás."""
    from .architectural_v10 import EditArchitecturalCommand
    from .level_layers import require_unlocked
    from .transactions import SafeArchitecturalCommand

    documento, nombre = require_document(ctx), str(nombre).strip()
    if tipo is not None and tipo not in UNIDADES:
        raise ValueError(f"tipo de unidad {tipo!r}: se admite {', '.join(UNIDADES)}")
    if tipo is not None and not nombre:
        raise ValueError("la unidad necesita un nombre")
    elegidos = {m["id"] for e in entidades if (m := metadata(e) or {}).get("kind") == "space"}
    if not elegidos:
        raise ValueError("la selección no contiene recintos; designe su rótulo")
    pasos = []
    for entidad, registro in recintos(documento):
        hermano = tipo is not None and registro.get("unidad_uso") == nombre
        if registro["id"] not in elegidos and not hermano:
            continue
        nuevo = {k: v for k, v in registro.items() if k not in CAMPOS}
        if tipo is not None:
            nuevo.update(unidad_uso=nombre, unidad_tipo=tipo)
            if accesible and tipo == "vivienda":
                nuevo["unidad_accesible"] = True
        if nuevo != registro:
            require_unlocked(documento, entidad)
            pasos.append(EditArchitecturalCommand(entidad, nuevo))
    if pasos:
        ctx.execute(SafeArchitecturalCommand("ARQ unidad de uso", pasos))
    return len(pasos)


def informe(documento):
    """Una línea por unidad con sus recintos."""
    grupos = {}
    for _e, m in recintos(documento):
        grupos.setdefault((m.get("unidad_uso") or "", m.get("unidad_tipo") or ""), []).append(m)
    lineas = []
    for (nombre, tipo), lista in sorted(grupos.items()):
        rotulo = f"{nombre} ({UNIDADES[tipo].lower()}" + (", accesible" if any(
            m.get("unidad_accesible") for m in lista) else "") + ")" if nombre else "Sin asignar"
        lineas.append(f"{rotulo}: {', '.join(m.get('name') or 'Recinto' for m in lista)}")
    return lineas


class UnidadUsoTool(Tool):
    name = "UNIDADUSO"
    wants_selection = True

    def start(self):
        self.name = type(self).name
        self.elegidos, self.paso, self.tipo, self.nombre = [], "seleccion", None, ""
        for linea in informe(require_document(self.ctx)):
            self.ctx.echo("UNIDADUSO: " + linea)

    def on_selection(self, entidades):
        self.elegidos = [e for e in entidades if (metadata(e) or {}).get("kind") == "space"]
        if self.elegidos:
            self._pide_tipo()
            return
        self.paso = "clic"
        self.ctx.prompt("Haga clic dentro de cada recinto; Intro para seguir [Todos]:")

    def _pide_tipo(self):
        self.paso = "tipo"
        self.ctx.prompt(f"{len(self.elegidos)} recinto(s). Unidad de uso [Vivienda/Comun/Otro/Quitar]:")

    def on_point(self, punto):
        if self.paso != "clic":
            return
        encontrado = _en_punto(require_document(self.ctx), punto[:2])
        if encontrado is None:
            self.ctx.echo("UNIDADUSO: ahí no hay ningún recinto de la planta activa")
        elif encontrado not in self.elegidos:
            self.elegidos.append(encontrado)
            self.ctx.echo(f"UNIDADUSO: {metadata(encontrado).get('name') or 'Recinto'} añadido")

    def on_option(self, texto):
        texto = texto.strip()
        clave = texto.lower()
        if self.paso == "clic" and clave in ("todos", "t"):
            self.elegidos = [e for e, _m in recintos(require_document(self.ctx))]
            self._pide_tipo()
            return True
        if self.paso == "tipo" and clave in OPCIONES:
            self.tipo = OPCIONES[clave]
            if self.tipo is None:
                self._termina()
                return True
            self.paso, self.nombre = "nombre", nombre_libre(require_document(self.ctx), self.tipo)
            self.ctx.prompt(f"Nombre de la unidad <{self.nombre}>:")
            return True
        if self.paso == "nombre" and texto:
            self.nombre = texto
            self._tras_nombre()
            return True
        if self.paso == "accesible" and clave in SI:
            self._termina(SI[clave])
            return True
        return False

    def on_enter(self):
        if self.paso == "clic" and self.elegidos:
            self._pide_tipo()
        elif self.paso == "nombre":
            self._tras_nombre()
        elif self.paso == "accesible":
            self._termina(self._accesible())
        else:
            self.ctx.finish()

    def _accesible(self):
        return any(m.get("unidad_accesible") for _e, m in recintos(require_document(self.ctx))
                   if m.get("unidad_uso") == self.nombre)

    def _tras_nombre(self):
        if self.tipo != "vivienda":
            self._termina()
            return
        self.paso = "accesible"
        self.ctx.prompt(f"¿Debe ser vivienda accesible (DB-SUA 9)? [Si/No] <{'Si' if self._accesible() else 'No'}>:")

    def _termina(self, accesible=False):
        try:
            cambios = asignar(self.ctx, self.elegidos, self.tipo, self.nombre, accesible)
        except ValueError as error:
            self.ctx.echo("UNIDADUSO: " + str(error))
        else:
            self.ctx.echo(f"UNIDADUSO: {cambios} recinto(s) cambiados")
            for linea in informe(require_document(self.ctx)):
                self.ctx.echo("  " + linea)
        self.ctx.finish()


def recinto_en_punto(documento, punto):
    """Recinto de la planta activa que contiene el punto, o None."""
    from . import planta_recintos as PR
    from .geom import polygon as P
    from .levels import load

    activo = load(documento.doc)["active"]
    dentro = [r for r in PR.leer(documento.doc)["recintos"]
              if P.point_in_polygon(punto, r["sala"]["outer"])
              and not any(P.point_in_polygon(punto, h) for h in r["sala"]["holes"])]
    if not dentro:
        return None
    propio = next((r for r in dentro if r["registro"].get("level_id") == activo), None)
    if propio is None and len(dentro) > 1:
        return None
    return documento.doc.entitydb.get((propio or dentro[0])["handle"])

# Alias interno conservado para los módulos que aún usan este nombre.
_en_punto = recinto_en_punto


# --- VENTILACIONARQ ----------------------------------------------------------


def propuesta(documento):
    """([(vivienda, resumen, [(recinto, caudales)])], avisos) del dibujo."""
    from . import planta_recintos as PR
    from . import ventilacion_hs3 as V
    from .parameters_arq import load_defaults

    modelo = PR.leer(documento.doc)
    viviendas = {k: u for k, u in PR.unidades(modelo, load_defaults(documento)["usos"]["tipo_edificio_cee"]).items()
                 if u["tipo"] == "vivienda"}
    salida, avisos = [], list(modelo["avisos"])
    for nombre, unidad in viviendas.items():
        q, _minimos, total = V.caudales(unidad["recintos"])
        if not total["admision"] or not total["extraccion"]:
            avisos.append(f"{nombre}: hacen falta al menos un local seco y uno húmedo, con su uso en la ficha")
            continue
        salida.append((nombre, total, [(r, q.get(r["id"], {})) for r in unidad["recintos"]]))
    return salida, avisos


def adoptar(ctx, viviendas, quitar=False):
    """Guarda (o quita) los caudales en los recintos, en un solo Deshacer. Devuelve cuántos cambian."""
    from .architectural_v10 import EditArchitecturalCommand
    from .level_layers import require_unlocked
    from .transactions import SafeArchitecturalCommand

    documento = require_document(ctx)
    caudales = {r["id"]: q for _n, _t, lista in viviendas for r, q in lista}
    pasos = []
    for entidad, registro in recintos(documento):
        if not quitar and registro["id"] not in caudales:
            continue
        nuevo = {k: v for k, v in registro.items() if k != "ventilacion"}
        if not quitar and caudales[registro["id"]]:
            nuevo["ventilacion"] = {k: round(v, 3) for k, v in caudales[registro["id"]].items()}
        if nuevo != registro:
            require_unlocked(documento, entidad)
            pasos.append(EditArchitecturalCommand(entidad, nuevo))
    if pasos:
        ctx.execute(SafeArchitecturalCommand("ARQ caudales de ventilación", pasos))
    return len(pasos)


class VentilacionTool(Tool):
    name = "VENTILACIONARQ"

    def start(self):
        from .cumplimiento import numero_comprobado as _num
        from .ventilacion_hs3 import texto_recinto

        self.name = type(self).name
        self.viviendas, avisos = propuesta(require_document(self.ctx))
        for aviso in avisos:
            self.ctx.echo("VENTILACIONARQ: " + aviso)
        if not self.viviendas:
            self.ctx.echo("VENTILACIONARQ: no hay viviendas que calcular. Asigne los recintos con UNIDADUSO")
            self.ctx.finish()
            return
        for nombre, total, lista in self.viviendas:
            self.ctx.echo(f"{nombre}: {total['dormitorios']} dormitorios; admisión {_num(total['admision'], 0)} y "
                          f"extracción {_num(total['extraccion'], 0)} l/s; caudal {_num(total['caudal'], 0)} l/s")
            for recinto, q in lista:
                if q:
                    self.ctx.echo("  " + texto_recinto(recinto["nombre"], q))
        self.ctx.prompt("Caudales del DB-HS 3 [Adoptar/Quitar/Salir] <Adoptar>:")

    def on_option(self, texto):
        clave = texto.strip().lower()
        if clave in ("salir", "s"):
            self.ctx.finish()
        elif clave in ("adoptar", "a", "quitar", "q"):
            quitar = clave.startswith("q")
            try:
                cambios = adoptar(self.ctx, self.viviendas, quitar)
            except ValueError as error:
                self.ctx.echo("VENTILACIONARQ: " + str(error))
            else:
                self.ctx.echo(f"VENTILACIONARQ: {cambios} recinto(s) " + ("sin caudal" if quitar else "con su caudal"))
            self.ctx.finish()
        else:
            return False
        return True

    def on_enter(self):
        self.on_option("Adoptar")
