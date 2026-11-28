# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CUBIERTAARQ y su variante de texto comparten fuente, validación y transacción.
from tools.base import Tool

from . import cubiertas as C
from . import cubiertas_cad as CAD
from . import cubiertas_ficha as F
from .architectural import metadata
from .compat import require_document
from .linea_campos import Campo, PreguntasTexto


class CubiertaTool(Tool):
    name = "CUBIERTAARQ"
    wants_selection = True
    sin_dialogos = False

    def start(self):
        self.name = type(self).name

    def selection_prompt(self):
        return "Designe una polilínea cerrada o una cubierta para crear o editar:"

    def _preparar_fuente(self, documento, entidades):
        """Clasifica la designación y deja lista la fuente de la cubierta.

        Prefiere una cubierta o una polilínea cerrada dibujada; el muro es el
        anfitrión, no el contorno (M5-a, parte 1). Si solo se designan muros,
        construye el contorno desde su cara exterior (M5-a, parte 2). Lanza
        ``ValueError`` si la designación no es válida."""
        from .arq_properties import resolve_arch_entity
        from .levels import load

        self.desde_muros = False
        cubiertas = {}
        contornos = {}
        muros = []
        for entidad in entidades:
            original, _motivo = resolve_arch_entity(documento, entidad)
            if original is not None and (metadata(original) or {}).get("kind") == "roof":
                cubiertas[original.dxf.handle] = original
            elif entidad.dxftype() == "LWPOLYLINE" and entidad.closed and not metadata(entidad):
                contornos[entidad.dxf.handle] = entidad
            elif (metadata(entidad) or {}).get("kind") == "wall":
                muros.append(entidad)
        candidatas = cubiertas or contornos
        catalogo = load(documento)
        if len(candidatas) == 1:
            self.entidad = next(iter(candidatas.values()))
            self.existente = (metadata(self.entidad) or {}).get("kind") == "roof"
            if self.existente:
                self.modelo = CAD.leer(self.entidad)
                return
            if any(abs(p[2]) > 1e-14 for p in self.entidad.get_points("xyb")):
                raise ValueError("El contorno no puede tener tramos curvos.")
            puntos = [tuple(p) for p in self.entidad.get_points("xy")]
            if C.D.area(puntos) < 0:
                puntos.reverse()
            origen = puntos[0]
            locales = [[p[i] - origen[i] for i in range(2)] for p in puntos]
            self.modelo = C.crear_fuente(
                locales, nivel_id=catalogo["active"], origen=origen, desfase=3.0
            )
            return
        if not candidatas and muros:
            puntos = C.contorno_desde_muros(documento, muros)
            if C.D.area(puntos) < 0:
                puntos.reverse()
            origen = puntos[0]
            locales = [[p[i] - origen[i] for i in range(2)] for p in puntos]
            self.modelo = C.crear_fuente(
                locales, nivel_id=catalogo["active"], origen=origen, desfase=3.0
            )
            self.entidad = None
            self.existente = False
            self.desde_muros = True
            return
        raise ValueError(
            "Designe un único contorno cerrado, una cubierta o los muros exteriores.")

    def on_selection(self, entidades):
        documento = require_document(self.ctx)
        try:
            self._preparar_fuente(documento, entidades)
        except ValueError as error:
            self.ctx.echo(f"CUBIERTAARQ: {error}")
            self.ctx.finish()
            return
        from .levels import load

        catalogo = load(documento)
        if self.sin_dialogos:
            lista, datos = F.campos(self.modelo, catalogo)
            self.preguntar(lista, datos, self._aceptar_basicos)
            return
        ficha, leer = F.formulario(self.ctx, self.modelo)
        if ficha.exec() == 1:
            self._aplicar(leer())
        else:
            self.ctx.finish()

    def _aceptar_basicos(self, valores):
        self.preparado = F.aplicar_campos(self.modelo, valores)
        if self.preparado["mode"] != "manual":
            self._aplicar(C.resolver(self.preparado))
            return
        facetas = self.preparado.get("manual_facets") or []
        self.preguntar(
            [Campo("cantidad", "Número de paños manuales", "entero", minimo=1, maximo=100)],
            {"cantidad": max(1, len(facetas))},
            self._preguntar_manuales,
        )

    def _preguntar_manuales(self, valores):
        campos, datos, self.facetas = F.campos_manuales(self.preparado, valores["cantidad"])
        self.preguntar(campos, datos, self._aceptar_manuales)

    def _aceptar_manuales(self, valores):
        preparado = F.aplicar_manuales(self.preparado, valores, self.facetas)
        self._aplicar(C.resolver(preparado))

    def _aplicar(self, modelo):
        from core.actions import EraseCommand
        from .transactions import SafeArchitecturalCommand as CompositeCommand

        from .transactions import apply_architectural_change

        if self.existente:
            cambio = CAD.editar(self.entidad, modelo)
        elif self.entidad is not None:
            cambio = CompositeCommand(
                "ARQ convertir contorno en cubierta",
                [EraseCommand([self.entidad]), CAD.crear(modelo)],
            )
        else:
            # Contorno construido desde los muros exteriores: no hay polilínea
            # dibujada que retirar; solo se crea la cubierta.
            cambio = CAD.crear(modelo)
        apply_architectural_change(self.ctx, cambio, kind="roof")
        self.ctx.echo("Cubierta creada o editada: planta y sólido comparten la solución.")
        self.ctx.finish()


class CubiertaTexto(PreguntasTexto, CubiertaTool):
    name = "-CUBIERTAARQ"
    sin_dialogos = True
