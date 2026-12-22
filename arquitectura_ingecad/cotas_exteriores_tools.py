# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la orden COTAEXTERIOR: Intro acota la planta activa; opciones por texto.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""COTAEXTERIOR no abre ficha: Intro basta, y sus tres opciones se escriben."""
import math

from tools.base import Tool

from . import cotas, cotas_exteriores as CE
from .compat import require_document
from .incidencias_ejecucion import primero


class CotaExteriorTool(Tool):
    name = "COTAEXTERIOR"

    def start(self):
        from .parameters_arq import load_defaults
        self.name = type(self).name
        self.documento = require_document(self.ctx)
        load_defaults(self.documento)
        previa = next((c[1] for c in CE.puestas(self.documento.doc)
                       if c[1].get("nivel") == cotas.nivel_de_trabajo(self.documento)), None) or {}
        self.distancia = float(previa.get("dist", CE.DISTANCIA))
        self.altura = float(previa.get("h", CE.TEXTO))
        self.huecos = bool(previa.get("huecos", True))
        self.pendiente = None
        self._pedir()

    def _planta(self):
        from .levels import load
        catalogo = load(self.documento)
        return primero((v["name"] for v in catalogo["levels"] if v["id"] == catalogo["active"]), "el nivel no figura en el catálogo de niveles")

    def _pedir(self):
        texto = (f"COTAEXTERIOR «{self._planta()}» (a {self.distancia:g} m, texto {self.altura:g} m, "
                 f"{'con' if self.huecos else 'sin'} huecos)").replace(".", ",")
        self.prompt(texto + ": Intro para acotar todo el exterior o [Distancia/Texto/Huecos/Fin]:")

    def wants_raw_text(self):
        return self.pendiente is not None

    def on_option(self, texto):
        clave = str(texto).strip().casefold()
        if self.pendiente is not None:
            try:
                valor = float(clave.replace(",", "."))
                if not (math.isfinite(valor) and valor > 0):
                    raise ValueError
                setattr(self, self.pendiente, valor)
            except ValueError:
                self.ctx.echo("COTAEXTERIOR: escriba una medida positiva, en metros.")
            self.pendiente = None
            self._pedir()
            return True
        if clave in ("d", "distancia"):
            self.pendiente = "distancia"
            self.prompt(f"Distancia de la fachada a la primera fila <{self.distancia:g}> m:".replace(".", ","))
            return True
        if clave in ("t", "texto"):
            self.pendiente = "altura"
            self.prompt(f"Altura del texto <{self.altura:g}> m (0,20 a escala 1:100):".replace(".", ","))
            return True
        if clave in ("h", "huecos"):
            self.huecos = not self.huecos
            self._pedir()
            return True
        if clave in ("f", "fin"):
            self.ctx.finish()
            return True
        return False

    def on_point(self, _punto):
        self.ctx.echo("COTAEXTERIOR: no hace falta designar nada; pulse Intro.")

    def on_enter(self):
        if self.pendiente is not None:
            self.pendiente = None
            self._pedir()
            return
        try:
            nuevas, viejas = CE.acotar(self.ctx, self.distancia, self.altura, self.huecos)
        except (ValueError, RuntimeError) as error:
            self.ctx.echo(f"COTAEXTERIOR: {error}.")
        else:
            capa = cotas.capa_de(self.documento.doc, cotas.nivel_de_trabajo(self.documento))
            self.ctx.echo(f"COTAEXTERIOR: {nuevas} cotas en la capa {capa}"
                          + (f"; sustituyen a {viejas} anteriores" if viejas else "")
                          + ". Siguen a los muros y los huecos.")
        self.ctx.finish()
