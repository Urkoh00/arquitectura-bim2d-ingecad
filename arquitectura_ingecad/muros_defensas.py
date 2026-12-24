# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: muros defensas; conserva las operaciones y el único paso de Deshacer.
from __future__ import annotations
import copy
import math
from core.commands import DeferredCommand
from .transactions import SafeArchitecturalCommand as CompositeCommand
from tools.base import Tool
from .architectural import metadata
from .architectural_v10 import EditArchitecturalCommand, conservar_declarados, create_wall, edit_opening, _find_openings
from .geom import curved_drafting as CD
from .geom import drafting as D
from .tools_v10 import MuroTool as _MuroV10
from .incidencias_ejecucion import primero
from .wall_operaciones import (
    walls_in, wall_from_pick, refuse_curved, line_of, _dist_seg, spec_of, sub_wall, specs_in, reshape_wall, apply, _document,
)
from .esquemas_modelo import propiedades_clonado_muro as _props
from .incidencias_ejecucion import ERRORES_ORDEN
from .muros_trazado import (MuroCarasTool)


class DefensaTool(MuroCarasTool):
    """DEFENSA: barandilla, balaustrada o antepecho a lo largo de una línea.

    Es la orden MURO con la categoría «defensa» ya puesta (véase
    defensas.py): se dibuja igual, por puntos y por una de sus caras o su
    eje, forma encuentros con los muros y cierra recintos, como el borde de
    una terraza. Lo que cambia son sus valores de partida (espesor 0,05 m y
    altura 1,10 m para una barandilla) y sus opciones:

        Barandilla / baLaustrada / VIdrio /
        LIstones / antePecho / MAlla           cambia el tipo (MAlla: vallado)
        Huecos                                 proporción de huecos, en %
        ALbardilla                             del antepecho: Ninguna/Plana/Izquierda/Derecha
        VUelo                                  de la albardilla a cada lado (m)
        Altura, Espesor, Cota, Referencia      como en MURO

    No abre la ficha de muro: no tiene capas ni admite carpinterías. Al
    cambiar la altura avisa si no llega a lo que pide el DB-SUA 1.
    """
    name = "DEFENSA"
    sheet = False                        # tools_v10.MuroTool.start: sin ficha
    admite_rectangulo = False

    def start(self):
        from . import defensas as DF
        super().start()
        self.bim["wall_category"] = "defensa"
        self.bim.pop("layers", None)
        self.bim["type_name"] = ""
        from .double_click import preset
        taken = preset("DEFENSA")
        kind = DF.defense_type(taken) if taken else DF.DEFAULT_TYPE
        self._set_defense(kind)
        if taken:
            # Crear similar sobre una defensa: sus medidas y propiedades
            self.thickness, self.height = float(taken["thickness"]), float(taken["height"])
            self.base = float(taken.get("base", 0.0))
            self.bim["void_ratio"] = DF.void_ratio(taken)
            for k in ("name", "material", "level"):
                if taken.get(k):
                    self.bim[k] = taken[k]
            self._status()
            self._reprompt()

    # --- tipo y valores --------------------------------------------------------------------
    def _set_defense(self, kind):
        """Pone el tipo y sus valores de partida, y lo dice."""
        from . import defensas as DF
        d = DF.defaults(kind)
        self.thickness, self.height = d["thickness"], d["height"]
        self.bim["defense_type"], self.bim["void_ratio"] = kind, d["void_ratio"]
        # el nombre visible sigue al tipo, salvo que el usuario le haya dado otro
        if self.bim.get("name") in (None, "", "Muro", *[v[0] for v in DF.TYPES.values()]):
            self.bim["name"] = DF.TYPES[kind][0]
        self._status()
        self._reprompt()

    def _set_thickness(self, value):
        # una defensa no elige tipos de muro del catálogo: el espesor es el escrito
        self.thickness = float(value)
        return False

    def _type_label(self):
        from . import defensas as DF
        kind = self.bim.get("defense_type") or DF.DEFAULT_TYPE
        txt = f"{DF.TYPES[kind][0].lower()} {self.thickness:g} × {self.height:g} m"
        if kind not in DF.FIXED_VOIDS:
            txt += f", {round(float(self.bim.get('void_ratio') or 0) * 100):g} % de huecos"
        if kind == "antepecho" and self.bim.get("coping", "ninguna") != "ninguna":
            txt += ", " + DF.COPINGS[self.bim["coping"]].lower()
            txt += f" con {DF.overhang(self.bim):g} m de vuelo"
        return txt.replace(".", ",")

    def _reprompt(self):
        lab = self._type_label()
        if self.startpoint is not None:
            self.prompt(f"DEFENSA ({lab}): siguiente punto o longitud; [Altura/Espesor/Huecos/Invertir/Fin]:")
        else:
            self.prompt(f"DEFENSA ({lab}): primer punto o "
                        "[Barandilla/baLaustrada/VIdrio/LIstones/antePecho/MAlla/ALbardilla/VUelo/Altura/Espesor/"
                        "Huecos/Cota/Referencia/Fin]:")

    def _status(self):
        self.ctx.echo(f"DEFENSA: {self._type_label()}")

    def wants_raw_text(self):
        # «0,05» es un número escrito, no las coordenadas (0, 5)
        return getattr(self, "pending", None) in ("overhang", "coping", "voids") or super().wants_raw_text()

    # --- opciones ---------------------------------------------------------------------
    def on_option(self, text):
        from . import defensas as DF
        txt = str(text).strip().lower()
        if getattr(self, "pending", None) == "coping":
            self.pending = None
            elegida = {"": "plana", "n": "ninguna", "ninguna": "ninguna", "p": "plana", "plana": "plana",
                       "i": "izquierda", "izquierda": "izquierda", "d": "derecha", "derecha": "derecha"}.get(txt)
            if elegida is None:
                self.ctx.echo("DEFENSA: escriba Ninguna, Plana, Izquierda o Derecha.")
            else:
                self.bim["coping"] = elegida
                self._status()
            self._reprompt()
            return True
        if getattr(self, "pending", None) == "overhang":
            self.pending = None
            try:
                v = float(txt.replace(",", "."))
                DF.overhang({"coping_overhang": v})
            except ValueError as exc:
                self.ctx.echo(f"DEFENSA: {exc}")
            else:
                self.bim["coping_overhang"] = v
                self._status()
            self._reprompt()
            return True
        if getattr(self, "pending", None) == "voids":
            self.pending = None
            try:
                v = float(txt.replace(",", ".").rstrip("%")) / 100.0
                DF.void_ratio({"defense_type": self.bim["defense_type"], "void_ratio": v})
            except ValueError as exc:
                self.ctx.echo(f"DEFENSA: {exc}")
            else:
                self.bim["void_ratio"] = v
                self._status()
            self._reprompt()
            return True
        kinds = {"b": "barandilla", "barandilla": "barandilla",
                 "l": "balaustrada", "balaustrada": "balaustrada",
                 "p": "antepecho", "antepecho": "antepecho", "peto": "antepecho",
                 "vi": "vidrio", "vidrio": "vidrio", "cristal": "vidrio",
                 "ma": "malla", "malla": "malla", "vallado": "malla",
                 "li": "listones", "listones": "listones"}
        if not getattr(self, "pending", None) and txt in kinds:
            self._set_defense(kinds[txt])
            if kinds[txt] != "antepecho":
                self.bim.pop("coping", None)
                self.bim.pop("coping_overhang", None)
            return True
        if not getattr(self, "pending", None) and txt in ("al", "albardilla"):
            if self.bim.get("defense_type") != "antepecho":
                self.ctx.echo("DEFENSA: la albardilla corona un antepecho; elija antePecho.")
                return True
            self.pending = "coping"
            self.prompt("DEFENSA: albardilla [Ninguna/Plana/Izquierda/Derecha] <Plana> "
                        "(hacia dónde vierte, en el sentido de dibujo):")
            return True
        if not getattr(self, "pending", None) and txt in ("vu", "vuelo"):
            if self.bim.get("coping", "ninguna") == "ninguna":
                self.ctx.echo("DEFENSA: el vuelo es de la albardilla; póngala antes con ALbardilla.")
                return True
            self.pending = "overhang"
            self.prompt("DEFENSA: vuelo de la albardilla a cada lado (m):")
            return True
        if not getattr(self, "pending", None) and txt in ("h", "huecos"):
            if self.bim.get("defense_type") in DF.FIXED_VOIDS:
                self.ctx.echo("DEFENSA: un antepecho es macizo y una barandilla de vidrio no tiene huecos; "
                              "elija Barandilla, baLaustrada o MAlla.")
                return True
            self.pending = "voids"
            self.prompt("DEFENSA: proporción de huecos del alzado (%):")
            return True
        from .wall_categories import CATEGORIES
        ajenas = {k for _n, k in CATEGORIES} | {"sótano", "partición", "tabique"}
        if not getattr(self, "pending", None) and txt in (ajenas - {"defensa"}) | {"t", "tipo", "g", "igual"}:
            # heredadas de MURO: convertirían la defensa en un muro corriente
            self.ctx.echo("DEFENSA: una defensa no cambia de categoría ni toma tipos o propiedades de muro.")
            self._reprompt()
            return True
        before = self.height
        handled = super().on_option(text)
        if abs(self.height - before) > 1e-12:
            note = DF.sua_warning(self.height, self.bim.get("defense_type") or DF.DEFAULT_TYPE)
            if note:
                self.ctx.echo("DEFENSA: " + note + ".")
        return handled


class ParticionVirtualTool(Tool):
    """PARTICIONVIRTUAL: una línea sin espesor que separa dos recintos.

    Se dibuja por puntos, como una polilínea: cada clic añade un vértice e
    Intro la termina. Conviene que empiece y acabe en una cara o en el eje de
    un muro (o más allá): si queda corta, no separa nada. Al terminar, los
    recintos de los dos lados se rehacen y cada uno toma su parte."""
    name = "PARTICIONVIRTUAL"

    def start(self):
        self.name = type(self).name
        self.points = []
        self.last_point = None            # ancla de ORTO/POLAR de IngeCAD
        self.prompt("PARTICIONVIRTUAL: primer punto (en un muro o más allá):")

    def on_point(self, p):
        p = (float(p[0]), float(p[1]))
        if self.points and math.dist(p, self.points[-1]) < 1e-6:
            self.ctx.echo("Seleccione un punto distinto del anterior.")
            return
        self.points.append(p)
        self.last_point = p
        self.prompt("PARTICIONVIRTUAL: siguiente punto (Intro: terminar; Deshacer: quitar el último):"
                    if len(self.points) > 1 else "PARTICIONVIRTUAL: siguiente punto:")

    def preview_segments(self, cursor):
        pts = self.points + [tuple(cursor[:2])]
        return list(zip(pts, pts[1:])) if self.points else []

    def on_option(self, text):
        txt = str(text).strip().lower()
        if txt in ("d", "deshacer", "u") and self.points:
            self.points.pop()
            self.last_point = self.points[-1] if self.points else None
            return True
        if txt in ("f", "fin"):
            self.on_enter()
            return True
        return False

    def on_enter(self):
        if len(self.points) < 2:
            self.ctx.finish()
            return
        try:
            from .transactions import apply_architectural_change
            from .particiones_virtuales import KIND, create
            apply_architectural_change(self.ctx, create(self.points), kind=KIND)
        except ERRORES_ORDEN as exc:  # se informa y se puede repetir
            self.ctx.echo(f"PARTICIONVIRTUAL: no se pudo crear ({type(exc).__name__}: {exc}).")
            return
        self.ctx.echo("PARTICIONVIRTUAL: creada; los recintos se han actualizado.")
        self.points, self.last_point = [], None
        self.prompt("PARTICIONVIRTUAL: primer punto de otra partición (Intro: terminar):")
