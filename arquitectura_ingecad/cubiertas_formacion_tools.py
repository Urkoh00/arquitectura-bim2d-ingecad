# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CAZOLETA pone o quita las cazoletas de una cubierta plana y da su formación de pendientes.
import math
import uuid
from copy import deepcopy

from tools.base import Tool

from . import cubiertas as C
from . import cubiertas_cad as CAD
from . import cubiertas_formacion as F
from .architectural import metadata
from .compat import require_document
from .geom import dominio_cubierta as D


def cubierta_en(documento, punto):
    """(entidad, modelo) de la cubierta plana bajo el punto; la del nivel activo primero."""
    from .levels import load

    activo = load(documento).get("active")
    candidatas = []
    for entidad in documento.modelspace():
        if (metadata(entidad) or {}).get("kind") != "roof":
            continue
        modelo = CAD.leer(entidad)
        local = [punto[i] - modelo["origin_xy"][i] for i in range(2)]
        if modelo["mode"] == "flat" and D.contiene(local, modelo["solution"]["outer"]):
            candidatas.append((modelo["level_id"] != activo, len(candidatas), entidad, modelo))
    if not candidatas:
        return None, None
    _otro, _orden, entidad, modelo = min(candidatas)
    return entidad, modelo


def con_cazoleta(modelo, punto, pendiente=F.PENDIENTE):
    """La cubierta con una cazoleta más en el punto (global)."""
    nuevo = deepcopy(modelo)
    formacion = nuevo.setdefault("formation", {"slope": pendiente, "drains": []})
    formacion["drains"].append({"id": uuid.uuid4().hex,
                                "xy": [punto[i] - nuevo["origin_xy"][i] for i in range(2)]})
    return nuevo


def sin_cazoleta(modelo, punto):
    """La cubierta sin la cazoleta más cercana al punto; sin ninguna, sin formación."""
    nuevo = deepcopy(modelo)
    cazoletas = (nuevo.get("formation") or {}).get("drains") or []
    if not cazoletas:
        raise ValueError("esta cubierta no tiene cazoletas")
    local = [punto[i] - nuevo["origin_xy"][i] for i in range(2)]
    cazoletas.remove(min(cazoletas, key=lambda c: math.dist(c["xy"], local)))
    if not cazoletas:
        nuevo.pop("formation")
    return nuevo


class CazoletaTool(Tool):
    """CAZOLETA: cada punto pone una cazoleta en la cubierta plana que hay debajo y rehace su
    formación de pendientes; Quitar retira la más cercana. Cada punto es un Deshacer."""
    name = "CAZOLETA"
    _valores = {"pendiente": F.PENDIENTE, "quitar": False}

    def start(self):
        self.name = type(self).name
        self.esperando = False
        self._pedir()

    def _pedir(self):
        v = type(self)._valores
        if self.esperando:
            self.prompt("CAZOLETA: pendiente de la formación (%):")
        elif v["quitar"]:
            self.prompt("CAZOLETA: designe la cazoleta que quita o [Poner]:")
        else:
            texto = f"{v['pendiente'] * 100:g}".replace(".", ",")
            self.prompt(f"CAZOLETA (pendiente {texto} %): punto de la cazoleta en una cubierta "
                        "plana o [Quitar/Pendiente]:")

    def wants_raw_text(self):
        return self.esperando

    def on_option(self, texto):
        clave = str(texto).strip().lower()
        valores = type(self)._valores
        if self.esperando:
            try:
                pendiente = float(clave.rstrip("%").replace(",", ".")) / 100
            except ValueError:
                self.ctx.echo("CAZOLETA: escriba la pendiente en %, por ejemplo 1,5.")
                return True
            if not 0 < pendiente <= F.PENDIENTE_LIMITE:
                self.ctx.echo("CAZOLETA: la pendiente debe estar entre 0 y el 15 %.")
                return True
            valores["pendiente"], self.esperando = pendiente, False
        elif clave in ("q", "quitar"):
            valores["quitar"] = True
        elif clave in ("p", "poner"):
            valores["quitar"] = False
        elif clave in ("e", "pe", "pendiente"):
            self.esperando = True
        else:
            return False
        self._pedir()
        return True

    def on_point(self, punto):
        from .transactions import apply_architectural_change

        if self.esperando:
            self.ctx.echo("CAZOLETA: responda antes a la pregunta.")
            return
        punto = (float(punto[0]), float(punto[1]))
        valores = type(self)._valores
        try:
            entidad, modelo = cubierta_en(require_document(self.ctx), punto)
            if entidad is None:
                self.ctx.echo("CAZOLETA: el punto no está sobre una cubierta plana.")
                return
            if valores["quitar"]:
                nuevo = sin_cazoleta(modelo, punto)
            else:
                nuevo = con_cazoleta(modelo, punto, valores["pendiente"])
            apply_architectural_change(self.ctx, CAD.editar(entidad, nuevo), kind="roof")
            numero = len((nuevo.get("formation") or {}).get("drains") or [])
            texto = f"CAZOLETA: {modelo['name']}, {numero} cazoleta(s)"
            if numero:
                subida = f"{F.espesor_maximo(C.resolver(nuevo)):.3f}".replace(".", ",")
                texto += f"; la formación sube {subida} m en su punto más alto"
            self.ctx.echo(texto + ".")
            for aviso in F.avisos(nuevo):
                self.ctx.echo(f"CAZOLETA: REVISAR {aviso}.")
        except ValueError as error:
            self.ctx.echo(f"CAZOLETA: {error}.")
        self._pedir()

    def on_enter(self):
        if self.esperando:
            self.esperando = False
            self._pedir()
            return
        self.ctx.finish()
