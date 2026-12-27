# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: muros interaccion; conserva las operaciones y el único paso de Deshacer.
from __future__ import annotations

from .geom.tolerancias import (
    DESIGNACION_CARA_MURO,
)
from .wall_operaciones import (
    documento_de_contexto as _document,
)
from .validacion_muros import (es_texto_espesor as _is_thickness, read_thickness)


FACE_TOL = DESIGNACION_CARA_MURO          # m: a click snapped on a face line


class WallTypeChoice:
    """Shared by MURO, MUROPARALELO and DIVIDEMURO. The TOTAL thickness comes
    first: the types with that thickness are offered (one: applied; several:
    the user picks; none: a generic wall). ``T`` lists every type. The
    chosen type's layers travel with the wall (IfcMaterialLayerSet later)."""

    def wants_raw_text(self):
        return bool(getattr(self, 'choosing_type', False)
                    or getattr(self, 'type_candidates', None) is not None)

    @property
    def entity_picker(self):
        return self.wants_raw_text()

    def _types(self):
        from .parameters_arq import load_defaults
        return load_defaults(_document(self.ctx))["wall_types"]

    def _apply_type(self, t):
        self.thickness = float(t["thickness"])
        self.bim["wall_category"] = t.get("wall_category", "fachada")
        self.bim["type_name"] = t["name"]
        self.bim["name"] = t["name"]
        if t.get("material"):
            self.bim["material"] = t["material"]
        self.bim["layers"] = [list(l) for l in t["layers"]]
        if "orden_capas" in t:
            self.bim["orden_capas"] = t["orden_capas"]
        else:
            self.bim.pop("orden_capas", None)

    def _generic(self, thickness):
        from .parameters_arq import texto_numero as _num
        self.thickness = float(thickness)
        self.bim["type_name"] = f"Muro {_num(self.thickness)}"
        self.bim["name"] = "Muro"
        self.bim.pop("layers", None)
        self.bim.pop("orden_capas", None)

    def _set_thickness(self, value):
        """True when a choice among several types is pending."""
        from .parameters_arq import texto_numero as _num, types_with_thickness
        hits = types_with_thickness(self._types(), value)
        if len(hits) == 1:
            self._apply_type(hits[0])
            return False
        self._generic(value)
        if not hits:
            return False
        self.type_candidates = hits
        self.prompt(f"{self.name}: hay {len(hits)} tipos de {_num(float(value))} m: "
                    + "  ".join(f"{i}) {t['name']}" for i, t in enumerate(hits, 1))
                    + "  (Intro: genérico)")
        return True

    def _ask_type(self):
        from .parameters_arq import wall_types_text
        self.type_candidates = None
        self.choosing_type = True
        self.prompt(f"{self.name}: tipo (número o nombre; o un espesor): " + wall_types_text(self._types()))

    def _type_answer(self, text):
        """Handle the answer to a type question. Returns True when consumed."""
        from .parameters_arq import find_wall_type
        cands = getattr(self, "type_candidates", None)
        if cands is not None:
            self.type_candidates = None
            txt = str(text).strip()
            if txt.isdigit() and 1 <= int(txt) <= len(cands):
                self._apply_type(cands[int(txt) - 1])
            elif txt:
                t = find_wall_type(cands, txt)
                if t is not None:
                    self._apply_type(t)
            return True
        if getattr(self, "choosing_type", False):
            self.choosing_type = False
            txt = str(text).strip()
            if _is_thickness(txt):
                return self._set_thickness(float(txt.replace(",", "."))) or True
            t = find_wall_type(self._types(), txt)
            if t is None:
                self.ctx.echo(f"{self.name}: tipo no reconocido; se mantiene el actual.")
            else:
                self._apply_type(t)
            return True
        return False

    def _type_label(self):
        from .parameters_arq import texto_numero as _num
        return f"{self.bim.get('type_name') or 'Muro'} — {_num(self.thickness)} m"


def leer_espesor_con_aviso(tool, text):
    """read_thickness with the message shown: the value, or None (not a
    thickness), or False (refused, already reported)."""
    try:
        got = read_thickness(text)
    except ValueError as exc:
        tool.ctx.echo(f"{tool.name}: {exc}.")
        return False
    if got is None:
        return None
    value, note = got
    if note:
        tool.ctx.echo(f"{tool.name}: {note}.")
    return value

# Alias interno conservado para los módulos que aún usan este nombre.
_typed_thickness = leer_espesor_con_aviso

documento_de_contexto = _document

es_texto_espesor = _is_thickness
