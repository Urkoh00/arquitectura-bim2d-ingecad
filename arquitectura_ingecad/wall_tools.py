# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Órdenes de muros: MURO, DEFENSA, MUROPARALELO, ESTIRAMURO, PIVOTAMURO, BORRATRAMO,
#   PARTEMURO, UNIRMURO, DIVIDEMURO y RECINTO. Solo interacción; la geometría está en geom/.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Phase 2 wall drawing tools (interaction only; geometry in geom/drafting.py).

* ``MURO`` (extends the v1.0 tool):
  - ``I`` / ``F5`` swaps the face being drawn (left/right) while drawing;
  - ``G`` (iGual) takes thickness, height, level, type and material from an
    existing wall picked on screen;
  - ending a wall on the NEAR face of another wall makes a T; on the FAR
    face, an L that cuts the other wall and keeps its longer part.
* ``MUROPARALELO``: wall parallel to a picked face at a typed distance, on
  the clicked side; repeatable.
* ``ESTIRAMURO``: extend or trim the picked end of a wall to a boundary line.
* ``PIVOTAMURO``: move one end of a wall, the other end stays.

Every edit is one undoable step with the regenerated plan (transactions.
apply_architectural_change); a wall keeps its BIM identity when edited.
"""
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

FACE_TOL = 1e-3          # m: a click snapped on a face line


# --- shared helpers ------------------------------------------------------------

from .wall_operaciones import (
    walls_in, wall_from_pick, refuse_curved, line_of, _dist_seg, spec_of, sub_wall, specs_in, reshape_wall, apply, _document,
)

# --- total thickness first, then the type -------------------------------------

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
        from .parameters_arq import _num
        self.thickness = float(thickness)
        self.bim["type_name"] = f"Muro {_num(self.thickness)}"
        self.bim["name"] = "Muro"
        self.bim.pop("layers", None)
        self.bim.pop("orden_capas", None)

    def _set_thickness(self, value):
        """True when a choice among several types is pending."""
        from .parameters_arq import _num, types_with_thickness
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
        from .parameters_arq import _num
        return f"{self.bim.get('type_name') or 'Muro'} — {_num(self.thickness)} m"


MAX_THICKNESS = 1.5      # m: above this a typed value is read as cm or mm
MIN_THICKNESS = 0.02     # m


def read_thickness(text):
    """A typed wall thickness in metres, with how it was read.

    IngeCAD reads «x,y» as a point and takes decimals with a dot; Spanish
    users write «0,25» for a quarter of a metre. So a comma is a decimal
    comma only when the result is a plausible thickness, and a point
    otherwise («3,4» goes to IngeCAD as the point 3,4). A bare number
    above 1,5 is read in cm up to 100 and in mm up to 1500, and the
    reading is reported: «25» was a 25 m wall before v1.28.

    Returns (value, note), or None when the text is not a thickness and
    should be left to IngeCAD (a point). ValueError: a number out of range."""
    t = str(text).strip()
    import re
    if re.fullmatch(r"\d+,\d+", t):
        v = float(t.replace(",", "."))
        if MIN_THICKNESS <= v <= MAX_THICKNESS:
            return v, ""
        return None                      # «3,4»: a point
    if not re.fullmatch(r"\d+(\.\d*)?|\.\d+", t):
        return None
    v = float(t)
    if MIN_THICKNESS <= v <= MAX_THICKNESS:
        return v, ""
    if MAX_THICKNESS < v <= 100:
        cm = v / 100.0
        if cm >= MIN_THICKNESS:
            return cm, f"{_fmt_num(v)} se toma en centímetros: {_fmt_num(cm)} m"
    if 100 < v <= 1500:
        return v / 1000.0, f"{_fmt_num(v)} se toma en milímetros: {_fmt_num(v / 1000.0)} m"
    raise ValueError(f"espesor fuera de rango ({_fmt_num(v)}): escriba metros (0,25), "
                     f"centímetros (25) o milímetros (250); máximo {_fmt_num(MAX_THICKNESS)} m")


def _fmt_num(v):
    return f"{float(v):g}".replace(".", ",")


def _typed_thickness(tool, text):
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


def _is_tab_value(txt):
    t = str(txt).strip().lower().lstrip("<").rstrip("°º").replace(" ", "")
    for unit in ("cm", "m"):
        if t.endswith(unit):
            t = t[:-len(unit)]
            break
    try:
        return math.isfinite(float(t.replace(",", ".")))
    except ValueError:
        return False


def _is_thickness(txt):
    t = str(txt).strip().replace(",", ".")
    if not t or ("." not in t and not t.startswith("0")):
        return False          # «2» is a list number, «0,24» / «0.24» a thickness
    try:
        v = float(t)
        return math.isfinite(v) and 0 < v < 3
    except ValueError:
        return False


# --- MURO ------------------------------------------------------------------------

class MuroCarasTool(WallTypeChoice, _MuroV10):
    """MURO with face swap, property capture and the T/L end gesture."""
    name = "MURO"
    #: opción «cUatro muros» en curso (muros_rectangulo.py), o None
    rectangulo = None
    admite_rectangulo = True

    #: the single F5 shortcut of the main window while MURO is active
    _shortcut = None

    # F5 swaps the face, as typed "I"/"F5" does. IngeCAD 0.8 gives the free
    # function keys to the running tool (Tool.on_key), which is used when
    # present. Older IngeCAD offered no key hook: there a window shortcut
    # lives only while MURO is the active tool; any Qt problem leaves the
    # typed option as the way to do it.
    def _install_f5(self):
        from tools.base import Tool as _HostTool
        if "F5" in getattr(_HostTool, "FREE_KEYS", ()):
            # IngeCAD 0.8+ hands the free function keys to the running tool
            # (Tool.on_key): the official way; no window shortcut of ours
            MuroCarasTool._drop_f5()
            return
        try:
            from PySide6.QtCore import Qt
            from PySide6.QtGui import QKeySequence, QShortcut
            from PySide6.QtWidgets import QWidget
            window = getattr(getattr(self.ctx, "services", None), "window", None)
            if not isinstance(window, QWidget):
                return
            MuroCarasTool._drop_f5()
            sc = QShortcut(QKeySequence(Qt.Key_F5), window)
            sc.setContext(Qt.WindowShortcut)
            sc.activated.connect(self._on_f5)
            MuroCarasTool._shortcut = sc
        except ERRORES_ORDEN as error:
            from .incidencias_ejecucion import registrar

            registrar('muro.instalar_f5', error)

    @classmethod
    def _drop_f5(cls):
        sc, cls._shortcut = cls._shortcut, None
        if sc is not None:
            try:
                sc.setEnabled(False)
                sc.deleteLater()
            except ERRORES_ORDEN as error:
                from .incidencias_ejecucion import registrar

                registrar('muro.retirar_f5', error)

    def on_key(self, key):
        """IngeCAD 0.8+: F5 pressed while MURO runs swaps the face."""
        if key == "F5":
            self.on_option("F5")
            return True
        return False

    def _on_f5(self):
        services = getattr(self.ctx, "services", None)
        if getattr(services, "tool", None) is not self:
            MuroCarasTool._drop_f5()
            return
        self.on_option("F5")
        changed = getattr(services, "changed", None)
        if changed is not None:
            changed.emit()

    def on_cancel(self):
        MuroCarasTool._drop_f5()
        self._tab_reset()
        super().on_cancel()

    def on_enter(self):
        if getattr(self, "type_candidates", None) is not None or getattr(self, "choosing_type", False):
            self.type_candidates, self.choosing_type = None, False      # Intro: generic wall
            self._status()
            self._reprompt()
            return
        if self.rectangulo is not None and not self.pending:
            if not self.rectangulo.intro():
                self.rectangulo = None
                self._reprompt()
            return
        if self._tab_place():
            return
        super().on_enter()

    # --- Tab: length and angle of the segment, fixed one by one ----------------------
    def _tab_reset(self):
        self.tab_field = None
        self.tab_locks = {}

    def tab_ready(self):
        return (getattr(self, "startpoint", None) is not None and self.pending is None
                and not getattr(self, "capturing", False)
                and getattr(self, "type_candidates", None) is None
                and not getattr(self, "choosing_type", False))

    def _tab_value(self, field, text):
        from . import temp_dims as TD
        if field == "angle":
            return TD.parse_angle(text)
        v = TD.parse_length(text)
        if v <= 1e-6:
            raise ValueError("la longitud debe ser positiva")
        return v

    def _tab_lock(self, text):
        """Fix the active field to the typed value. False if it is not valid."""
        from . import temp_dims as TD
        field = self.tab_field or "length"
        try:
            value = self._tab_value(field, text)
        except ValueError:
            self.ctx.echo(f"MURO: «{text}» no es un valor de {TD.FIELD_NAMES[field]} válido.")
            return False
        self.tab_field = field
        self.tab_locks[field] = value
        return True

    def on_tab(self, text="", backwards=False):
        """Tab: fix the active dimension to the typed value (if any) and go
        to the next one (Shift+Tab: the previous one). True if used (the
        contract of IngeCAD's Tool.on_tab)."""
        from . import temp_dims as TD
        if not hasattr(self, "tab_locks"):
            self._tab_reset()
        if not self.tab_ready():
            return False                      # Tab does what it always did
        if str(text).strip():
            if self.tab_field is None:
                self.tab_field = "length"
            if not self._tab_lock(text):
                return True
            done = self.tab_field
            self.tab_field = TD.next_field(TD.WALL_FIELDS, self.tab_field, backwards)
            self.ctx.echo(f"MURO: {TD.FIELD_NAMES[done]} fijada en "
                          f"{self._tab_text(done)}; cota activa: {TD.FIELD_NAMES[self.tab_field]}.")
        else:
            self.tab_field = TD.next_field(TD.WALL_FIELDS, self.tab_field, backwards)
            self.ctx.echo(f"MURO: cota activa: {TD.FIELD_NAMES[self.tab_field]} "
                          "(escriba su valor y pulse Tab para fijarlo, o Intro para colocar).")
        return True

    def _tab_text(self, field):
        from . import temp_dims as TD
        v = self.tab_locks[field]
        return f"{v:.1f}°".replace(".", ",") if field == "angle" else f"{TD.fmt(v)} m"

    def _tab_point(self, cursor):
        """The end the fixed values give with this cursor (the cursor
        itself when nothing is fixed); None when it gives no end."""
        locks = getattr(self, "tab_locks", None)
        if not locks or self.startpoint is None or cursor is None:
            return cursor
        from . import temp_dims as TD
        return TD.wall_end(self.startpoint, cursor, locks.get("length"), locks.get("angle"))

    def _tab_place(self, cursor=None):
        """Enter with fixed values: the segment ends where they say."""
        if not getattr(self, "tab_locks", None) or not self.tab_ready():
            return False
        cursor = cursor if cursor is not None else getattr(self, "_last_cursor", None)
        if cursor is None:
            if "length" in self.tab_locks:      # no pointer yet: along the angle or +X
                import math as _m
                a = _m.radians(self.tab_locks.get("angle", 0.0))
                cursor = (self.startpoint[0] + _m.cos(a), self.startpoint[1] + _m.sin(a))
            else:
                return False
        end = self._tab_point(cursor)
        if end is None:
            self.ctx.echo("MURO: mueva el cursor hacia donde debe ir el muro.")
            return True
        self.on_point(end)
        return True

    def _reprompt(self):
        if self.rectangulo is not None:
            self.rectangulo.pedir()
            return
        lab = self._type_label()
        self.prompt(f"MURO ({lab}): siguiente punto o longitud; [Tipo/Espesor/Altura/Cota/Referencia/Invertir/iGual/Fin]:"
                    if self.startpoint is not None else
                    f"MURO ({lab}): espesor total o primer punto; [Tipo/Fachada/Partición/Medianera/Sótano/Altura/Cota/Referencia/Invertir/iGual/cUatro muros/Fin]:")

    def _status(self):
        side = {"izquierda": "cara derecha (cuerpo a la izquierda)",
                "derecha": "cara izquierda (cuerpo a la derecha)", "eje": "eje"}[self.reference]
        self.ctx.echo(f"MURO: {self._type_label()}, altura {self.height:g} m, se dibuja por: {side}")

    def start(self):
        self.capturing = False
        self.rectangulo = None
        super().start()
        if getattr(self, "bim", None) is not None and "layers" not in self.bim:
            # defaults: the type with the default thickness, if exactly one
            from .parameters_arq import types_with_thickness
            hits = types_with_thickness(self._types(), self.thickness)
            if len(hits) == 1 and self.bim.get("type_name") in ("", "Muro genérico", None):
                self._apply_type(hits[0])
        self._install_f5()
        self._tab_reset()
        from . import tabulador
        tabulador.install(self.ctx)
        if getattr(self, "startpoint", None) is None:
            self._reprompt()

    def on_option(self, text):
        txt = str(text).strip().lower()
        if (getattr(self, "tab_field", None) is not None and self.tab_ready()
                and _is_tab_value(txt)):
            # a value with a dimension chosen by Tab: fix it and place
            if self._tab_lock(txt):
                self._tab_place()
            return True
        if not self.pending and not getattr(self, "choosing_type", False) and getattr(
                self, "type_candidates", None) is None:
            if self.rectangulo is not None:
                if self.rectangulo.opcion(text):
                    return True
                if txt in ("s", "salir"):
                    self.rectangulo = None
                    self._reprompt()
                    return True
            elif self.admite_rectangulo and txt in ("u", "cuatro") and self.startpoint is None:
                from .muros_rectangulo import CuatroMuros
                self.rectangulo = CuatroMuros(self)
                self._reprompt()
                return True
        from .wall_categories import CATEGORIES
        choices={k:k for _,k in CATEGORIES}
        choices.update({'fachada':'fachada','sótano':'sotano','partición':'particion','tabique':'particion'})
        if txt in choices and not getattr(self,'pending',None) and not getattr(self,'choosing_type',False) and getattr(self,'type_candidates',None)is None:
            self.bim['wall_category']=choices[txt];self._reprompt();return True
        if self._type_answer(text):
            self._status()
            self._reprompt()
            return True
        if self.pending == "thickness":
            self.pending = None
            v = _typed_thickness(self, txt)
            if v is None:
                self.ctx.echo("Debe introducir un espesor (0,25 m; 25 cm; 250 mm).")
            if not v:
                self._reprompt()
                return True
            if not self._set_thickness(v):
                self._status()
                self._reprompt()
            return True
        if not self.pending and txt in ("i", "invertir", "f5", "cara"):
            self.reference = {"izquierda": "derecha", "derecha": "izquierda"}.get(
                self.reference, "izquierda")
            self._status()
            if self.rectangulo is not None:
                self._reprompt()
            return True
        if not self.pending and self.startpoint is None and _is_number_text(txt):
            # before the first point a number is the TOTAL thickness (after
            # it, IngeCAD takes a number as the length along the cursor);
            # «3,4» that cannot be a thickness is IngeCAD's point 3,4
            v = _typed_thickness(self, txt)
            if v is None:
                return False
            if v is False:
                self._reprompt()
                return True
            if not self._set_thickness(v):
                self._status()
                self._reprompt()
            return True
        if not self.pending and txt in ("t", "tipo"):
            self._ask_type()
            return True
        if not self.pending and txt in ("g", "igual"):
            self.capturing = True
            self.prompt("MURO: designe el muro cuyas propiedades quiere usar:")
            return True
        return super().on_option(text)

    # --- automatic face at the start ---------------------------------------
    # A wall started on another wall's face or in an inner corner may lie
    # on the wrong side (its body inside the existing wall). As with the
    # reference program's "cambio automático de cara en esquina", the face
    # is swapped when the other side overlaps less; F5 still overrides.
    auto_face = True

    def _auto_reference(self, end):
        if not (self.auto_face and getattr(self, "chain_first", False)
                and self.reference in ("izquierda", "derecha") and self.startpoint is not None):
            return self.reference
        try:
            geo, _ents = walls_in(_document(self.ctx).doc)
        except (ValueError, KeyError, TypeError) as exc:
            # Decide la geometría creada: se avisa en vez de caer en silencio (TAREA 4, B4).
            self.ctx.echo(f"MURO: cara automática no disponible ({exc}); se usa la referencia «{self.reference}».")
            return self.reference
        if not D.face_at(geo, self.startpoint, FACE_TOL):
            return self.reference
        return D.best_side(self.startpoint, end, self.thickness, self.reference, geo)

    def preview_segments(self, cursor):
        if self.rectangulo is not None:
            return self.rectangulo.contorno(cursor)
        if self.startpoint is None or self.pending is not None:
            return []
        self._last_cursor = cursor
        cursor = self._tab_point(cursor)
        if cursor is None:
            return []
        try:
            from .architectural_v10 import wall_corners
            c = wall_corners(self.startpoint, cursor, self.thickness, self._auto_reference(cursor))
            segs = list(zip(c, c[1:] + c[:1]))
        except ValueError:
            return []
        from tools.base import Tool as _HostTool
        if not hasattr(_HostTool, "preview_entities"):
            from . import temp_dims as TD
            segs += TD.segments(self._temp_dims(cursor), TD.world_per_px(self.ctx))
        return segs

    # --- temporary dimensions: length, angle and nearest parallel walls -------------
    def _existing_walls(self):
        cache = getattr(self, "_walls_cache", None)
        if cache is None:
            from .exchange import read_model
            from .geom import junctions as J
            try:
                records, _c, _o, _i = read_model(_document(self.ctx).doc, strict=False)
                cache = J.walls_from_records(records)
            except ERRORES_ORDEN:
                cache = []
            self._walls_cache = cache
        return cache

    def _temp_dims(self, cursor):
        if self.startpoint is None or self.pending is not None or cursor is None:
            return []
        self._last_cursor = cursor
        cursor = self._tab_point(cursor)
        if cursor is None:
            return []
        from . import temp_dims as TD
        from .geom.junctions import offsets
        try:
            lo, hi = offsets(self.thickness, self._auto_reference(cursor))
            return TD.wall_dims(self.startpoint, (float(cursor[0]), float(cursor[1])), self.thickness,
                                lo, hi, self._existing_walls(), TD.world_per_px(self.ctx),
                                active=getattr(self, "tab_field", None) or "length",
                                locked=tuple(getattr(self, "tab_locks", {})), documento=_document(self.ctx))
        except ERRORES_ORDEN:
            return []

    def preview_entities(self, cursor):
        """IngeCAD 0.8: length and angle of the wall being drawn and its
        distance to the nearest parallel walls, with real text. A typed
        number is the length (IngeCAD's direct distance)."""
        from . import temp_dims as TD
        if self.rectangulo is not None:
            self.rectangulo.contorno(cursor)
            dims = self.rectangulo.cotas(TD.world_per_px(self.ctx))
        else:
            dims = self._temp_dims(cursor)
        if not dims:
            return []
        try:
            return TD.entities(_document(self.ctx).doc, dims, TD.world_per_px(self.ctx))
        except ERRORES_ORDEN:
            return []

    def _snap_tol(self):
        """Tolerancia de enganche (M2), unos píxeles en unidades de mundo."""
        try:
            from . import temp_dims as TD
            wpp = TD.world_per_px(self.ctx)
            if wpp and math.isfinite(wpp) and wpp > 0:
                return max(0.02, 10.0 * wpp)
        except ERRORES_ORDEN as error:
            from .incidencias_ejecucion import registrar

            registrar('muro.tolerancia_enganche', error)
        return 0.05

    def _snap_axis_endpoint(self, p):
        """M2 — engancha el punto al EXTREMO DEL EJE del muro más próximo (o al
        inicio de la cadena en curso), para cerrar un muro sobre el extremo real
        del eje y no sobre la esquina de cara. Devuelve el punto sin cambios si
        no hay ningún extremo dentro de la tolerancia."""
        if p is None:
            return p
        px, py = float(p[0]), float(p[1])
        mejor, mejor_d = None, self._snap_tol()
        candidatos = []
        try:
            for w in self._existing_walls():
                candidatos.append((float(w.a[0]), float(w.a[1])))
                candidatos.append((float(w.b[0]), float(w.b[1])))
        except ERRORES_ORDEN:
            candidatos = []
        if getattr(self, "startpoint", None) is not None:
            candidatos.append((float(self.startpoint[0]), float(self.startpoint[1])))
        for cx, cy in candidatos:
            d = math.hypot(cx - px, cy - py)
            if d < mejor_d:
                mejor, mejor_d = (cx, cy), d
        return mejor if mejor is not None else p

    def on_point(self, p):
        self._walls_cache = None
        if self.rectangulo is not None and not self.pending and not self.capturing:
            self.rectangulo.punto(p)
            return
        engancha_tab = False
        if getattr(self, "tab_locks", None) and self.tab_ready():
            end = self._tab_point(p)          # a click with fixed values: they rule
            if end is not None:
                p = end
                engancha_tab = True
        if not engancha_tab:
            # M2: rastreo al extremo del eje de muro (no si manda el tabulador).
            p = self._snap_axis_endpoint(p)
        if hasattr(self, "tab_locks"):
            self._tab_reset()                 # each segment starts afresh
        if self.startpoint is None and not self.capturing and not self.pending:
            self.chain_first = True
        elif (self.startpoint is not None and not self.capturing and not self.pending
              and math.dist(self.startpoint, p) > 1e-6):
            ref = self._auto_reference(p)
            if ref != self.reference:
                self.reference = ref
                self.ctx.echo("MURO: cara cambiada automáticamente para no invadir el muro existente (F5 la invierte).")
            self.chain_first = False
        if self.capturing:
            self.capturing = False
            entity, _line = wall_from_pick(self.ctx, p)
            if entity is None:
                self.ctx.echo("MURO: no se ha designado un muro.")
            else:
                m = metadata(entity)
                self.thickness, self.height = float(m["thickness"]), float(m["height"])
                self.base = float(m.get("base", 0.0))
                self.reference = m.get("reference", self.reference)
                self.bim = {k: m.get(k, self.bim.get(k, ""))
                            for k in ("name", "type_name", "material", "level", "wall_category")}
                for campo in ("orden_capas", "cara_exterior"):
                    if campo in m:
                        self.bim[campo] = m[campo]
                from .wall_constraints import KEYS
                self.bim.update({clave: m[clave] for clave in KEYS if clave in m})
                if m.get("layers"):
                    self.bim["layers"] = [list(l) for l in m["layers"]]
                self.ctx.echo("MURO: propiedades tomadas de " + (m.get("name") or "muro")
                              + f" ({m['id'][:8]}).")
                self._status()
            self._reprompt()
            return
        if self.pending or self.startpoint is None or math.dist(self.startpoint, p) < 1e-6:
            return super().on_point(p)
        gesture = self._gesture(p)
        if gesture is None or gesture["kind"] == "T":
            return super().on_point(p)
        # L: cut the other wall and finish this one on the shared corner
        try:
            host_entity = gesture["host_entity"]
            end_moved = 1 if gesture["kept"] == "start" else 0
            commands = reshape_wall(host_entity, gesture["host_a"], gesture["host_b"], end_moved,
                                    gesture.get("host_bulge"))          # None: a straight host
            new = create_wall(self.startpoint, gesture["new_end"], self.thickness, self.height,
                              self.base, self.reference, **self.bim)
            apply(self.ctx, "ARQ MURO en esquina", commands + [new])
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"MURO: no se pudo hacer la esquina ({type(exc).__name__}: {exc}).")
            return
        self.ctx.echo("MURO: esquina (L) con el muro existente, recortado por su parte más corta.")
        self.last_wall = new.entity
        self.startpoint = tuple(gesture["new_end"])
        self.last_point = self.startpoint
        self.prompt("MURO trazado. Siguiente punto o [E/A/C/R/I/G/Fin]:")

    def _gesture(self, p):
        """T/L decision for an end clicked on another wall's face."""
        geo, ents = walls_in(_document(self.ctx).doc)
        hits = D.face_at(geo, p, FACE_TOL)
        for wid, side, _s in hits:
            try:
                g = D.end_gesture(self.startpoint, p, self.thickness, self.reference,
                                  geo[wid], side)
            except ValueError as exc:
                self.ctx.echo(f"MURO: {exc}")
                continue
            g["host_entity"] = ents[wid]
            return g
        # a CURVED wall under the click: the same rule, on its circle (geom/curved_drafting.py)
        specs, cents = specs_in(_document(self.ctx).doc)
        for wid, side, _s in CD.face_at(specs, p, FACE_TOL):
            try:
                g = CD.end_gesture(self.startpoint, p, self.thickness, self.reference,
                                   specs[wid], side, click=p)
            except ValueError as exc:
                self.ctx.echo(f"MURO: {exc}")
                continue
            g["host_entity"] = cents[wid]
            return g
        return None


# --- MUROPARALELO ----------------------------------------------------------------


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

def _max_paralelos():
    from .bim_dialogs import MAX_PARALELOS
    return MAX_PARALELOS


def parallel_wall_lines(p, q, distance, side_point, thickness, body_point, count=1):
    """Líneas de referencia de ``count`` muros paralelos a p-q (sin Qt).

    El primero es ``D.parallel_wall``; cada siguiente se traslada
    ``distance + thickness`` hacia el lado de ``side_point``, de modo que entre
    caras de muros consecutivos queda siempre ``distance``."""
    a, b, ref = D.parallel_wall(p, q, distance, side_point, thickness, body_point=body_point)
    ux, uy = q[0] - p[0], q[1] - p[1]
    largo = math.hypot(ux, uy)
    nx, ny = -uy / largo, ux / largo
    if (side_point[0] - p[0]) * nx + (side_point[1] - p[1]) * ny < 0:
        nx, ny = -nx, -ny
    paso = distance + thickness
    return [((a[0] + nx * paso * i, a[1] + ny * paso * i),
             (b[0] + nx * paso * i, b[1] + ny * paso * i), ref) for i in range(int(count))]


class MuroParaleloTool(WallTypeChoice, Tool):
    """Wall parallel to a line: distance, base line, side, thickness side.
    After a wall, a click on empty space (no line) is the side of the next
    parallel, measured from the far face of the wall just made."""
    name = "MUROPARALELO"
    _last_distance = None

    @property
    def entity_picker(self):
        fase = getattr(self, 'stage', 'face')
        # Elegir la referencia es selección; el lado y el cuerpo necesitan rastreo.
        return (self.wants_raw_text() or fase in ("thickness", "count")
                or (fase == 'face' and getattr(self, 'last', None) is None))

    def start(self):
        self.name = type(self).name
        from .parameters_arq import load_defaults
        d = load_defaults(_document(self.ctx))["wall"]
        self.thickness, self.height, self.base = d["thickness"], d["height"], d["base"]
        self.bim = {k: d[k] for k in ("name", "type_name", "material", "level", "wall_category", "orden_capas", "cara_exterior") if k in d}
        self.distance = type(self)._last_distance if type(self)._last_distance is not None else 1.0
        self.face = None
        self.side = None
        self.last = None            # (a, b, ref) of the last wall made
        self.last_spec = None       # the same wall as a junctions.Wall (curved or not)
        self.count = 1              # muros a la vez (ficha o opción N)
        self.stage = "face"
        if not self._ficha(inicio=True):
            return
        self._ask_face()

    def _ficha(self, inicio=False):
        """Ficha «Muros paralelos» (tipo, espesor, distancia, número, altura y cota).
        Sin interfaz gráfica no hace nada; cancelar al empezar termina la orden."""
        from . import bim_dialogs
        if not bim_dialogs.available(self.ctx):
            return True
        valores = {'type_name': self.bim.get('type_name') if self.bim.get('layers') else None,
                   'thickness': self.thickness, 'distancia': self.distance, 'numero': self.count,
                   'height': self.height, 'base': self.base}
        try:
            v = bim_dialogs.parallel_walls_dialog(self.ctx, valores, self._types())
        except ValueError as exc:
            self.ctx.echo(f"MUROPARALELO: {exc}")
            v = None
        if v is None:
            if inicio:
                self.ctx.finish()
            return False
        if v['tipo'] is not None:
            self._apply_type(v['tipo'])
        else:
            self._generic(v['thickness'])
        self.height, self.base = v['height'], v['base']
        self.distance = type(self)._last_distance = v['distancia']
        self.count = v['numero']
        return True

    def _ask_face(self):
        self.stage = "face"
        txt = "línea base o lado de paralela" if self.last else "línea base (cara, eje, línea o arco)"
        n = f"; {self.count} muros" if self.count > 1 else ""
        self.prompt(f"MUROPARALELO ({self._type_label()}; distancia {self.distance:g} m{n}): "
                    f"indique {txt}; o teclee [distancia/Espesor/Tipo/Número/Ficha]:")

    def on_option(self, text):
        raw = str(text).strip()
        txt = raw.lower().replace(",", ".")
        if self._type_answer(raw):
            self._ask_face()
            return True
        if self.stage == "thickness":
            self.stage = "face"
            v = _typed_thickness(self, raw)
            if not v:
                if v is None:
                    self.ctx.echo("Espesor no válido.")
                self._ask_face()
                return True
            if not self._set_thickness(v):
                self._ask_face()
            return True
        if txt in ("e", "espesor"):
            self.stage = "thickness"
            self.prompt(f"Espesor total del muro nuevo (m) <{self.thickness:g}>:")
            return True
        if txt in ("t", "tipo"):
            self._ask_type()
            return True
        if self.stage == "count":
            self.stage = "face"
            try:
                n = int(txt)
                if not 1 <= n <= _max_paralelos():
                    raise ValueError
                self.count = n
            except ValueError:
                self.ctx.echo(f"Número de muros entre 1 y {_max_paralelos()}.")
            self._ask_face()
            return True
        if txt in ("n", "numero", "número"):
            self.stage = "count"
            self.prompt(f"Número de muros paralelos (1 a {_max_paralelos()}) <{self.count}>:")
            return True
        if txt in ("f", "ficha"):
            self._ficha()
            self._ask_face()
            return True
        try:
            v = float(txt)
            if not (math.isfinite(v) and v >= 0):
                raise ValueError
        except ValueError:
            return False
        self.distance = type(self)._last_distance = v
        self.ctx.echo(f"MUROPARALELO: nueva distancia {v:g} m.")
        self._ask_face()
        return True

    def on_enter(self):
        if getattr(self, "type_candidates", None) is not None or getattr(self, "choosing_type", False):
            self.type_candidates, self.choosing_type = None, False
            self._ask_face()
            return
        if self.stage in ("side", "body", "thickness", "count"):
            self._ask_face()
            return
        self.ctx.finish()

    def _picked_line(self, p):
        services = getattr(self.ctx, "services", None)
        picked = services.pick_entity(p) if services else None
        line = line_of(picked, p)
        if line is None or math.dist(*line) < 1e-6:
            return None
        return line

    def _picked_curve(self, p):
        """A curve under the click: a curved wall (its face or axis, along the whole
        wall), or an ARC or CIRCLE of the drawing. A straight line or wall: None."""
        services = getattr(self.ctx, "services", None)
        picked = services.pick_entity(p) if services else None
        if picked is None:
            return None
        from .arq_properties import resolve_arch_entity
        from .compat import require_document
        entity, _err = resolve_arch_entity(require_document(self.ctx), picked)
        if entity is not None and (metadata(entity) or {}).get("kind") == "wall":
            m = metadata(entity)
            return CD.base_from_wall(spec_of(m), p) if float(m.get("bulge") or 0.0) else None
        kind = picked.dxftype()
        if kind in ("ARC", "CIRCLE"):
            c = picked.dxf.center
            start, end = ((picked.dxf.start_angle, picked.dxf.end_angle) if kind == "ARC"
                          else (0.0, 360.0))
            return CD.base_from_arc((float(c[0]), float(c[1])), float(picked.dxf.radius), start, end)
        return None

    def _make_arcs(self, p):
        """The parallel wall(s) to a curved base: concentric, same angles. A full circle
        is two half circles (like MUROCURVO, O); otherwise the ends go to the faces
        of the neighbouring walls, as with a straight base."""
        from .geom import junctions as J
        try:
            base = self.face["base"]
            walls = CD.parallel_arcs(base, self.distance, self.side, p)
            specs, _ents = specs_in(_document(self.ctx).doc)
            cmds, made = [], []
            for a, b, bulge, ref in walls:
                if len(walls) == 1:
                    a, b, bulge = CD.extend_arc_to_faces(a, b, bulge, specs,
                                                         self.distance + self.thickness + 0.5)
                cmds.append(create_wall(a, b, self.thickness, self.height, self.base, ref,
                                        bulge=bulge, **self.bim))
                made.append((a, b, ref, bulge))
            apply(self.ctx, "ARQ MURO PARALELO", cmds)
            a, b, ref, bulge = made[-1]
            if len(made) == 1:
                self.last, self.last_thickness = (a, b, ref), self.thickness
                self.last_spec = J.Wall("ultimo", a, b, self.thickness, ref, bulge=bulge)
            else:
                self.last = self.last_spec = None
            w = J.Wall("nuevo", a, b, self.thickness, ref, bulge=bulge)
            self.ctx.echo(f"MUROPARALELO: muro curvo de {self.thickness:g} m a {self.distance:g} m "
                          f"de la línea base (radio {w.r:.3f} m, desarrollo {w.length:.3f} m).")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"MUROPARALELO: {type(exc).__name__}: {exc}")
        self._ask_face()

    def _arc_preview(self, cursor):
        from .curve_tools import outline
        from .geom import junctions as J
        base = self.face["base"]
        if self.stage == "side":                  # the reference arc(s) at the distance, on the cursor's side
            segs = []
            for a, b, bulge, _ref in CD.parallel_arcs(base, self.distance, cursor, cursor):
                w = J.Wall("v", a, b, 0.01, "eje", bulge=bulge)
                pts = [w.point(w.length * k / 48.0, 0.0) for k in range(49)]
                segs += list(zip(pts, pts[1:]))
            return segs
        segs = []
        for a, b, bulge, ref in CD.parallel_arcs(base, self.distance, self.side, cursor):
            segs += outline(a, b, bulge, self.thickness, ref)
        return segs

    def on_point(self, p):
        if self.stage == "face":
            base = self._picked_curve(p)
            if base is not None:                   # a curved wall, an ARC or a CIRCLE
                self.face = {"base": base}
                self.stage = "side"
                self.prompt("MUROPARALELO: lado de la paralela (dentro o fuera del arco):")
                return
            line = self._picked_line(p)
            if line is not None:
                self.face = line
                self.stage = "side"
                self.prompt("MUROPARALELO: lado de la paralela:")
                return
            if self.last is None:
                self.ctx.echo("Designe una línea recta (cara de muro, eje o línea) o un arco.")
                return
            if self.last_spec is not None and self.last_spec.curved:
                # chained after a curved wall: base = its far face, side = this click
                self.face = {"base": CD.far_face_base(self.last_spec, p)}
                self.side = p
                self.stage = "body"
                self.prompt("MUROPARALELO: lado del espesor:")
                return
            # chained: base = far face of the last wall, side = this click
            a, b, ref = self.last
            f = D.Frame(a, b, self.last_thickness, ref)
            o_click = f.local(p)[1]
            off = f.hi if abs(o_click - f.hi) < abs(o_click - f.lo) else f.lo
            self.face = (f.point(0.0, off), f.point(f.length, off))
            self.side = p
            self.stage = "body"
            self.prompt("MUROPARALELO: lado del espesor:")
            return
        if self.stage == "side":
            self.side = p
            self.stage = "body"
            self.prompt("MUROPARALELO: lado del espesor:")
            return
        if self.stage == "body" and isinstance(self.face, dict):
            self._make_arcs(p)
            return
        if self.stage == "body":
            try:
                lineas = parallel_wall_lines(self.face[0], self.face[1], self.distance, self.side,
                                             self.thickness, p, self.count)
                specs, _ents = specs_in(_document(self.ctx).doc)     # straight AND curved neighbours
                cmds, a, b, ref = [], None, None, None
                for i, (a, b, ref) in enumerate(lineas):
                    a, b = CD.extend_line_to_faces(
                        a, b, specs, max_gap=(i + 1) * (self.distance + self.thickness) + 0.5)
                    cmds.append(create_wall(a, b, self.thickness, self.height, self.base, ref, **self.bim))
                apply(self.ctx, "ARQ MURO PARALELO", cmds)
                self.last, self.last_thickness = (a, b, ref), self.thickness
                self.last_spec = None
                cuantos = f"{len(cmds)} muros" if len(cmds) > 1 else "muro"
                self.ctx.echo(f"MUROPARALELO: {cuantos} de {self.thickness:g} m a {self.distance:g} m "
                              f"de la línea base ({math.dist(a, b):.3f} m de longitud).")
            except ERRORES_ORDEN as exc:
                self.ctx.echo(f"MUROPARALELO: {type(exc).__name__}: {exc}")
            self._ask_face()

    def preview_segments(self, cursor):
        from .architectural_v10 import wall_corners
        try:
            if isinstance(self.face, dict) and self.stage in ("side", "body"):
                return self._arc_preview(cursor)
            if self.stage == "side" and self.face is not None:
                return [D.parallel_line(self.face[0], self.face[1], self.distance, cursor)]
            if self.stage == "body" and self.face is not None:
                segs = []
                for a, b, ref in parallel_wall_lines(self.face[0], self.face[1], self.distance,
                                                     self.side, self.thickness, cursor, self.count):
                    c = wall_corners(a, b, self.thickness, ref)
                    segs += list(zip(c, c[1:] + c[:1]))
                return segs
        except ValueError:
            return []
        return []


# --- ESTIRAMURO / PIVOTAMURO -----------------------------------------------------

class _EndTool(Tool):
    verb = ""

    @property
    def entity_picker(self):
        # Después de designar el muro, se pide un extremo geométrico.
        return getattr(self, 'wall', None) is None

    def start(self):
        self.name = type(self).name
        self.wall = None
        self.end = None
        self.prompt(f"{self.name}: designe el muro cerca del extremo que quiere {self.verb}:")

    def _pick_wall(self, p):
        entity, _line = wall_from_pick(self.ctx, p)
        if entity is None:
            self.ctx.echo(f"{self.name}: designe un muro (su contorno).")
            return False
        m = metadata(entity)
        self.wall = entity
        self.end = D.nearest_end(m["a"], m["b"], p)
        self.last_point = tuple(m["b"] if self.end == 0 else m["a"])     # fixed end
        return True

    def _apply(self, a, b):
        try:
            apply(self.ctx, f"ARQ {self.name}", reshape_wall(self.wall, a, b, self.end))
            self.ctx.echo(f"{self.name}: muro modificado; conserva su identidad BIM.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"{self.name}: {type(exc).__name__}: {exc}")


class EstiraMuroTool(_EndTool):
    """Extend or shorten a wall from its picked end: to a free point
    (projected on the wall's direction), to a picked line, or to another
    wall's face (near face: T; far face: L, which cuts that wall). A typed
    length goes along the cursor direction from the moving end."""
    name = "ESTIRAMURO"
    verb = "alargar o acortar"

    def _pick_wall(self, p):
        ok = super()._pick_wall(p)
        if ok:
            m = metadata(self.wall)
            self.last_point = tuple(m["a"] if self.end == 0 else m["b"])     # moving end
        return ok

    def _target(self, p):
        """(new reference line a, b, extra host commands, message)."""
        m = metadata(self.wall)
        a, b = tuple(m["a"]), tuple(m["b"])
        fixed = b if self.end == 0 else a
        if float(m.get("bulge") or 0.0):
            return self._target_curved(m, p)
        services = getattr(self.ctx, "services", None)
        picked = services.pick_entity(p) if services else None
        own = picked is not None and (picked is self.wall or
                                      m["id"] in ((metadata(picked) or {}).get("wall_ids") or []))
        line = None if (picked is None or own) else line_of(picked, p)
        if line is None:
            # free point: projected on the wall's own direction
            f = D.Frame(a, b, float(m["thickness"]), m.get("reference", "eje"))
            s, _o = f.local(p)
            x = f.point(s)
            na, nb = (x, b) if self.end == 0 else (a, x)
            if math.dist(na, nb) < 1e-6 or (self.end == 1 and s <= 0) or (self.end == 0 and s >= f.length):
                raise ValueError("El punto queda al otro lado del extremo que se conserva")
            return na, nb, [], "hasta el punto indicado"
        na, nb = D.extend_to_line(a, b, self.end, *line)
        x = na if self.end == 0 else nb
        geo, ents = walls_in(_document(self.ctx).doc)
        geo.pop(m["id"], None)
        for wid, side, _s in D.face_at(geo, x, FACE_TOL):
            g = D.end_gesture(fixed, x, float(m["thickness"]), m.get("reference", "eje"),
                              geo[wid], side)
            if g["kind"] == "L":
                host_end = 1 if g["kept"] == "start" else 0
                extra = reshape_wall(ents[wid], g["host_a"], g["host_b"], host_end)
                ne = g["new_end"]
                na, nb = (ne, b) if self.end == 0 else (a, ne)
                return na, nb, extra, "en esquina (L) con el muro designado"
            return na, nb, [], "en T contra el muro designado"
        return na, nb, [], "hasta la línea designada"

    def _target_curved(self, m, p):
        """A curved wall goes on (or back) along its own circle: to the point
        (seen from its centre) or to the crossing with the picked line."""
        w = spec_of(m)
        services = getattr(self.ctx, "services", None)
        picked = services.pick_entity(p) if services else None
        own = picked is not None and (picked is self.wall or
                                      m["id"] in ((metadata(picked) or {}).get("wall_ids") or []))
        line = None if (picked is None or own) else line_of(picked, p)
        moving = w.point(0.0 if self.end == 0 else w.length, 0.0)
        if line is None:
            s = w.local(p)[0]
            how = "hasta el punto indicado"
        else:
            from .geom import curves as CV
            q0, q1 = line
            d = (q1[0] - q0[0], q1[1] - q0[1])
            ln = math.hypot(*d)
            hits = CV.intersect(w.face(0.0), ("line", q0, (d[0] / ln, d[1] / ln)))
            x = CV.nearest(hits, moving)
            if x is None:
                raise ValueError("La línea no corta la circunferencia del muro")
            s = w.local(x)[0]
            how = "hasta la línea designada"
        s0, s1 = (s, w.length) if self.end == 0 else (0.0, s)
        if s1 - s0 < 1e-6:
            raise ValueError("El punto queda al otro lado del extremo que se conserva")
        a, b, bulge = sub_wall(m, s0, s1)
        return a, b, [], how, bulge

    def on_point(self, p):
        if self.wall is None:
            if self._pick_wall(p):
                self.prompt("ESTIRAMURO: nuevo extremo (punto, línea o cara de otro muro) o longitud:")
            return
        try:
            a, b, extra, how, *bulge = self._target(p)
            apply(self.ctx, "ARQ ESTIRAMURO", extra + reshape_wall(self.wall, a, b, self.end, *bulge))
            self.ctx.echo(f"ESTIRAMURO: muro modificado {how}; conserva su identidad BIM.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"ESTIRAMURO: {exc}")
            return
        self.wall = None
        self.last_point = None
        self.prompt("ESTIRAMURO: designe otro muro cerca del extremo o Intro para terminar:")

    def preview_segments(self, cursor):
        if self.wall is None:
            return []
        m = metadata(self.wall)
        try:
            if float(m.get("bulge") or 0.0):
                from .curve_tools import outline
                a, b, _x, _how, bulge = self._target_curved(m, cursor)
                return outline(a, b, bulge, float(m["thickness"]), m.get("reference", "eje"))
            f = D.Frame(m["a"], m["b"], float(m["thickness"]), m.get("reference", "eje"))
            s, _o = f.local(cursor)
            x = f.point(s)
            a, b = (x, tuple(m["b"])) if self.end == 0 else (tuple(m["a"]), x)
            from .architectural_v10 import wall_corners
            c = wall_corners(a, b, float(m["thickness"]), m.get("reference", "eje"))
            return list(zip(c, c[1:] + c[:1]))
        except ValueError:
            return []


class PivotaMuroTool(_EndTool):
    name = "PIVOTAMURO"
    verb = "mover"

    def on_point(self, p):
        if self.wall is None:
            if self._pick_wall(p):
                self.prompt("PIVOTAMURO: nueva posición del extremo:")
            return
        m = metadata(self.wall)
        try:
            a, b = D.move_end(tuple(m["a"]), tuple(m["b"]), self.end, p)
        except ValueError as exc:
            self.ctx.echo(f"PIVOTAMURO: {exc}")
            return
        self._apply(a, b)
        self.wall = None
        self.last_point = None
        self.prompt("PIVOTAMURO: designe otro muro o Intro para terminar:")

    def preview_segments(self, cursor):
        if self.wall is None:
            return []
        m = metadata(self.wall)
        try:
            a, b = D.move_end(tuple(m["a"]), tuple(m["b"]), self.end, cursor)
            if float(m.get("bulge") or 0.0):
                from .curve_tools import outline
                return outline(a, b, float(m["bulge"]), float(m["thickness"]), m.get("reference", "eje"))
            from .architectural_v10 import wall_corners
            c = wall_corners(a, b, float(m["thickness"]), m.get("reference", "eje"))
            return list(zip(c, c[1:] + c[:1]))
        except ValueError:
            return []


TOOLS = (MuroCarasTool, MuroParaleloTool, EstiraMuroTool, PivotaMuroTool)


# --- split / delete a stretch / join ------------------------------------------------

_EPS = 1e-6


def _wall_frame(m):
    return D.Frame(m["a"], m["b"], float(m["thickness"]), m.get("reference", "eje"))


# El clonado pertenece al esquema, no a cada orden que parte un muro.
from .esquemas_modelo import propiedades_clonado_muro as _props
from .incidencias_ejecucion import ERRORES_ORDEN


def _rehost(opening, new_wall_cmd, offset, reversed_=False):
    """Deferred: the opening now belongs to the wall created by
    ``new_wall_cmd`` (known only after it runs), at ``offset`` from its start.
    ``reversed_``: the new wall runs against the old one (UNIRMURO of two
    walls drawn in opposite directions), so the opening keeps its place in
    space with its side and hinge mirrored in the new wall's frame."""
    from .architectural_v10 import opening_record, opening_symbol
    from . import openings as OP

    def factory(_doc):
        d = metadata(opening)
        wall = new_wall_cmd.entity
        v3 = {k: d[k] for k in OP.V3_KEYS if k in d and k != "operation"}
        if reversed_:
            v3["side"] = -int(d.get("side") or 1)
            v3["hinge"] = 0 if int(d.get("hinge") or 0) else 1
        rec, pt = opening_record(wall, offset, d["width"], d["sill"], d["height"], d["type"],
                                 existing=d["id"], **{k: d.get(k, "") for k in
                                                      ("name", "type_name", "material", "operation")},
                                 **v3)
        conservar_declarados(rec, d)
        if opening.dxftype() == "LWPOLYLINE":
            return EditArchitecturalCommand(opening, rec, points=opening_symbol(wall, rec))
        return EditArchitecturalCommand(opening, rec, position=(pt[0], pt[1], 0.0))
    return DeferredCommand("ARQ hueco", factory)


def _openings_of(entity, wall_id):
    return [e for e in entity.doc.modelspace()
            if (metadata(e) or {}).get("kind") == "opening" and metadata(e).get("wall_id") == wall_id]


def split_wall(entity, s1, s2):
    """Commands removing the stretch [s1, s2] (metres along the reference
    line) of a wall. The part before keeps the identity; the part after, if
    any, is a new wall that takes the openings lying on it. An opening in
    the removed stretch stops the operation."""
    from core.actions import EraseCommand
    from .architectural_v10 import axis_points
    m = copy.deepcopy(metadata(entity))
    f = spec_of(m)
    L = f.length
    s1, s2 = max(0.0, min(s1, s2)), min(L, max(s1, s2))
    if s2 - s1 < _EPS:
        raise ValueError("El tramo indicado no tiene longitud")
    ops = _openings_of(entity, m["id"])
    for o in ops:
        d = metadata(o)
        lo, hi = float(d["offset"]), float(d["offset"]) + float(d["width"])
        if hi > s1 + 1e-9 and lo < s2 - 1e-9:
            raise ValueError("Hay una carpintería en el tramo que se quiere quitar")
    keep_before, keep_after = s1 > _EPS, s2 < L - _EPS
    if not keep_before and not keep_after:
        from .sync import DropGroupsCommand
        return [DropGroupsCommand([entity]), EraseCommand([entity, *ops])], "muro completo borrado"
    if not keep_after:
        a, b, bulge = sub_wall(m, 0.0, s1)
        return reshape_wall(entity, a, b, 1, bulge), "tramo final quitado"
    if not keep_before:
        a, b, bulge = sub_wall(m, s2, L)
        return reshape_wall(entity, a, b, 0, bulge), "tramo inicial quitado"
    a1, b1, bulge1 = sub_wall(m, 0.0, s1)
    a2, b2, bulge2 = sub_wall(m, s2, L)
    m["b"] = list(b1)
    if abs(bulge1) > 1e-9:
        m["bulge"] = bulge1
    else:
        m.pop('bulge', None)
    cmds = [EditArchitecturalCommand(entity, m, points=axis_points(m))]
    new = create_wall(a2, b2, float(m["thickness"]), float(m["height"]),
                      float(m.get("base", 0.0)), m.get("reference", "eje"), bulge=bulge2, **_props(m))
    cmds.append(new)
    for o in ops:
        d = metadata(o)
        if float(d["offset"]) >= s2 - 1e-9:
            cmds.append(_rehost(o, new, float(d["offset"]) - s2))
    return cmds, "muro partido en dos"


def crossing_params(entity, drawing):
    """Positions (m along the wall) where other walls cross it or end on it."""
    from .geom import curves as CV
    m = metadata(entity)
    f = spec_of(m)
    out = []
    for e in drawing.modelspace():
        mg = metadata(e) or {}
        if mg.get("kind") != "wall" or mg.get("id") == m["id"] or e.dxftype() != "LWPOLYLINE":
            continue
        try:
            g = spec_of(mg)
        except (ValueError, KeyError):
            continue
        reach = f.thickness / 2.0 + 1e-6
        for x in CV.intersect(f.face((f.lo + f.hi) / 2), g.face((g.lo + g.hi) / 2)):
            s = f.local(x)[0]
            sg = g.local(x)[0]
            if _EPS < s < f.length - _EPS and -reach <= sg <= g.length + reach:
                out.append(s)
    return sorted(out)


class BorraTramoTool(Tool):
    """Delete the stretch of a wall between the crossings (or crossing and
    end) around the picked point; the junctions are rebuilt."""
    name = "BORRATRAMO"
    entity_picker = True

    def start(self):
        self.name = type(self).name
        self.prompt("BORRATRAMO: designe el tramo de muro que quiere borrar:")

    def on_point(self, p):
        entity, _line = wall_from_pick(self.ctx, p)
        if entity is None:
            self.ctx.echo("BORRATRAMO: designe un muro por su contorno.")
            return
        f = spec_of(metadata(entity))
        sp, _o = f.local(p)
        cuts = crossing_params(entity, _document(self.ctx).doc)
        s1 = max([c for c in cuts if c < sp], default=0.0)
        s2 = min([c for c in cuts if c > sp], default=f.length)
        try:
            cmds, how = split_wall(entity, s1, s2)
            apply(self.ctx, "ARQ BORRATRAMO", cmds)
            self.ctx.echo(f"BORRATRAMO: {how} ({s2 - s1:.3f} m).")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"BORRATRAMO: {exc}")
        self.prompt("BORRATRAMO: designe otro tramo o Intro para terminar:")


class ParteMuroTool(Tool):
    """Open a gap (a full-height void) in a wall between two points: the wall
    becomes two walls."""
    name = "PARTEMURO"
    entity_picker = True

    def start(self):
        self.name = type(self).name
        self.wall = None
        self.p1 = None
        self.prompt("PARTEMURO: designe el muro:")

    def on_point(self, p):
        if self.wall is None:
            entity, _line = wall_from_pick(self.ctx, p)
            if entity is None:
                self.ctx.echo("PARTEMURO: designe un muro por su contorno.")
                return
            self.wall = entity
            self.prompt("PARTEMURO: primer punto del vano:")
            return
        if self.p1 is None:
            self.p1 = tuple(p)
            self.last_point = self.p1
            self.prompt("PARTEMURO: segundo punto del vano (o longitud):")
            return
        f = spec_of(metadata(self.wall))
        s1, s2 = f.local(self.p1)[0], f.local(p)[0]
        try:
            cmds, how = split_wall(self.wall, s1, s2)
            apply(self.ctx, "ARQ PARTEMURO", cmds)
            self.ctx.echo(f"PARTEMURO: vano de {abs(s2 - s1):.3f} m; {how}.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"PARTEMURO: {exc}")
        self.wall = self.p1 = self.last_point = None
        self.prompt("PARTEMURO: designe otro muro o Intro para terminar:")


def _exigir_mismas_propiedades(m1, m2):
    """UNIRMURO deja un solo muro con los datos del primero: si el segundo tiene
    otra altura, base, nivel, restricción, tipo o capas, se perderían sin avisar
    (TAREA 4, M4). Se pide igualarlos antes."""
    from .esquemas_modelo import propiedades_clonado_muro as propiedades
    claves = (set(propiedades(m1)) | set(propiedades(m2)) | {"height", "base", "reference"}) - {"name"}
    distintas = sorted(k for k in claves if m1.get(k) != m2.get(k))
    if distintas:
        raise ValueError("Los muros difieren en " + ", ".join(distintas)
                         + "; iguale sus propiedades antes de unirlos")


class UnirMuroTool(Tool):
    """Join two walls lying on the same axis with the same thickness into
    one (closing the gap between them). The first keeps its identity and
    receives the openings of the second."""
    name = "UNIRMURO"
    entity_picker = True

    def start(self):
        self.name = type(self).name
        self.first = None
        self.prompt("UNIRMURO: designe el primer muro (conserva su identidad):")

    def on_point(self, p):
        from core.actions import EraseCommand
        entity, _line = wall_from_pick(self.ctx, p)
        if entity is None:
            self.ctx.echo("UNIRMURO: designe un muro por su contorno.")
            return
        if self.first is None:
            self.first = entity
            self.prompt("UNIRMURO: designe el segundo muro:")
            return
        first, self.first = self.first, None
        try:
            m1, m2 = copy.deepcopy(metadata(first)), metadata(entity)
            if m1["id"] == m2["id"]:
                raise ValueError("Designe dos muros distintos")
            if float(m1.get("bulge") or 0.0) or float(m2.get("bulge") or 0.0):
                self._join_curved(first, entity, m1, m2)
                self.prompt("UNIRMURO: designe el primer muro de otra pareja o Intro para terminar:")
                return
            _exigir_mismas_propiedades(m1, m2)
            f1, f2 = _wall_frame(m1), _wall_frame(m2)
            if abs(f1.t - f2.t) > 1e-6:
                raise ValueError("Los muros tienen distinto espesor")
            if abs(D._cross(f1.u, f2.u)) > 1e-6:
                raise ValueError("Los muros no son paralelos")
            for q in (f2.axis_point(0.0), f2.axis_point(f2.length)):
                if abs(f1.local(q)[1] - f1.mid) > 1e-3:
                    raise ValueError("Los muros no están sobre el mismo eje")
            ss = [0.0, f1.length] + [f1.local(f1.reference_point_from_axis(q))[0]
                                     for q in (f2.axis_point(0.0), f2.axis_point(f2.length))]
            smin, smax = min(ss), max(ss)
            ops1 = _openings_of(first, m1["id"])
            m1["a"], m1["b"] = list(f1.point(smin)), list(f1.point(smax))
            cmds = [EditArchitecturalCommand(first, m1, points=[f1.point(smin), f1.point(smax)])]
            for o in ops1:
                if abs(smin) > 1e-12:
                    cmds.append(DeferredCommand("ARQ hueco", lambda _d, o=o, ds=smin: edit_opening(
                        o, offset=float(metadata(o)["offset"]) - ds)))
            class _Done:                       # the first wall plays "the new wall" for _rehost
                entity = first
            for o in _openings_of(entity, m2["id"]):
                d = metadata(o)
                ends = [f1.local(f2.point(float(d["offset"]) + k))[0] - smin
                        for k in (0.0, float(d["width"]))]
                cmds.append(_rehost(o, _Done, min(ends), reversed_=ends[1] < ends[0]))
            from .sync import DropGroupsCommand
            cmds += [DropGroupsCommand([entity]), EraseCommand([entity])]
            apply(self.ctx, "ARQ UNIRMURO", cmds)
            self.ctx.echo(f"UNIRMURO: un solo muro de {smax - smin:.3f} m.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"UNIRMURO: {exc}")
        self.prompt("UNIRMURO: designe el primer muro de otra pareja o Intro para terminar:")

    def _join_curved(self, first, entity, m1, m2):
        """Two curved walls on the same circle (same centre, axis radius and
        thickness) become one arc, if it is not more than ``curves.MAX_SWEEP``."""
        from core.actions import EraseCommand
        from .architectural_v10 import axis_points
        try:
            _exigir_mismas_propiedades(m1, m2)
            f1, f2 = spec_of(m1), spec_of(m2)
            if not (f1.curved and f2.curved):
                raise ValueError("Un muro recto y uno curvo no se pueden unir")
            if abs(f1.thickness - f2.thickness) > 1e-6:
                raise ValueError("Los muros tienen distinto espesor")
            r1 = f1.r - f1.d * (f1.lo + f1.hi) / 2
            r2 = f2.r - f2.d * (f2.lo + f2.hi) / 2
            if math.dist(f1.c, f2.c) > 1e-3 or abs(r1 - r2) > 1e-3:
                raise ValueError("Los muros no están sobre la misma circunferencia")
            smin, smax = CD.joined_span(f1, f2)       # also when the result is over half a circle
            a, b, bulge = sub_wall(m1, smin, smax)
            m1["a"], m1["b"], m1["bulge"] = list(a), list(b), bulge
            cmds = [EditArchitecturalCommand(first, m1, points=axis_points(m1))]
            for o in _openings_of(first, m1["id"]):
                if abs(smin) > 1e-12:
                    cmds.append(DeferredCommand("ARQ hueco", lambda _d, o=o, ds=smin: edit_opening(
                        o, offset=float(metadata(o)["offset"]) - ds)))

            class _Done:
                entity = first
            for o in _openings_of(entity, m2["id"]):
                d = metadata(o)
                ends = [f1.local(f2.point(float(d["offset"]) + k, 0.0))[0] - smin
                        for k in (0.0, float(d["width"]))]
                cmds.append(_rehost(o, _Done, min(ends), reversed_=ends[1] < ends[0]))
            from .sync import DropGroupsCommand
            cmds += [DropGroupsCommand([entity]), EraseCommand([entity])]
            apply(self.ctx, "ARQ UNIRMURO", cmds)
            self.ctx.echo(f"UNIRMURO: un solo muro curvo de {smax - smin:.3f} m de desarrollo.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"UNIRMURO: {exc}")


# --- DIVIDEMURO ------------------------------------------------------------------

class DivideMuroTool(WallTypeChoice, Tool):
    """Divide the span between two points into N equal clear spans with
    walls perpendicular to it (to the left of the first->second direction).
    Length: typed with L; without it, each wall reaches the facing wall."""
    name = "DIVIDEMURO"

    def start(self):
        self.name = type(self).name
        from .parameters_arq import load_defaults
        d = load_defaults(_document(self.ctx))["wall"]
        self.thickness, self.height, self.base = d["thickness"], d["height"], d["base"]
        self.bim = {k: d[k] for k in ("name", "type_name", "material", "level", "wall_category", "orden_capas", "cara_exterior") if k in d}
        self.parts = getattr(type(self), "_last_parts", 2)
        self.length = None
        self.p1 = None
        self.specs = {}             # every wall (straight and curved), read at the first point
        self.pending = None
        self._prompt()

    def _prompt(self):
        ln = f"{self.length:g} m" if self.length else "hasta el muro de enfrente"
        self.prompt(f"DIVIDEMURO ({self.parts} partes, {self._type_label()}, longitud {ln}): "
                    "primer punto o [número de partes/Longitud/Espesor/Tipo]:")

    def on_option(self, text):
        raw = str(text).strip()
        txt = raw.lower().replace(",", ".")
        if self._type_answer(raw):
            self._prompt()
            return True
        if self.pending:
            key, self.pending = self.pending, None
            try:
                v = float(txt)
                if not (math.isfinite(v) and v >= 0):
                    raise ValueError
            except ValueError:
                self.ctx.echo("Valor no válido.")
                self._prompt()
                return True
            if key == "length":
                self.length = v or None
            elif v > 0:
                v = _typed_thickness(self, raw)
                if v is None:
                    self.ctx.echo("Espesor no válido.")
                if v and self._set_thickness(v):
                    return True
            self._prompt()
            return True
        if txt in ("l", "longitud"):
            self.pending = "length"
            self.prompt("Longitud de los muros (m; 0 = hasta el muro de enfrente):")
            return True
        if txt in ("e", "espesor"):
            self.pending = "thickness"
            self.prompt(f"Espesor total (m) <{self.thickness:g}>:")
            return True
        if txt in ("t", "tipo"):
            self._ask_type()
            return True
        if txt.isdigit() and self.p1 is None:
            n = int(txt)
            if n < 2:
                self.ctx.echo("Indique al menos 2 partes.")
            else:
                self.parts = type(self)._last_parts = n
            self._prompt()
            return True
        return False

    def on_enter(self):
        if self.pending or getattr(self, "type_candidates", None) is not None \
                or getattr(self, "choosing_type", False):
            self.pending, self.type_candidates, self.choosing_type = None, None, False
            self._prompt()
            return
        self.ctx.finish()

    def _arc_span(self, p1, p2):
        """(centre, +1 | -1) when both points lie on the same face (or axis) of ONE curved
        wall: the span is then the ARC between them along that wall (+1: counter-clockwise
        from the first point to the second), and the dividing walls are radial."""
        for w in self.specs.values():
            if not w.curved:
                continue
            (s1, o1), (s2, o2) = w.local(p1), w.local(p2)
            mid = (w.lo + w.hi) / 2
            if abs(o1 - o2) > FACE_TOL or min(abs(o1 - off) for off in (w.lo, mid, w.hi)) > FACE_TOL:
                continue
            if not all(-FACE_TOL <= s <= w.length + FACE_TOL for s in (s1, s2)) or abs(s2 - s1) < 1e-6:
                continue
            return w.c, (w.d if s2 > s1 else -w.d)
        return None

    def _lines(self, p1, p2, length, specs):
        arc = self._arc_span(p1, p2)
        if arc is not None:
            return CD.divide_arc_walls(arc[0], p1, p2, arc[1], self.parts, self.thickness, length, specs)
        return CD.divide_walls(p1, p2, self.parts, self.thickness, length, specs)

    def on_point(self, p):
        if self.p1 is None:
            self.p1 = tuple(p)
            self.last_point = self.p1
            try:
                self.specs, _ents = specs_in(_document(self.ctx).doc)
            except ERRORES_ORDEN:
                self.specs = {}
            self.prompt("DIVIDEMURO: segundo punto (los muros se dibujan a la izquierda del sentido; "
                        "con los dos puntos sobre un muro curvo, se divide su arco):")
            return
        p1, self.p1, self.last_point = self.p1, None, None
        try:
            lines = self._lines(p1, p, self.length, self.specs)
            cmds = [create_wall(a, b, self.thickness, self.height, self.base, ref, **_props(self.bim))
                    for a, b, ref in lines]
            apply(self.ctx, "ARQ DIVIDEMURO", cmds)
            self.ctx.echo(f"DIVIDEMURO: {len(cmds)} muro(s); {self.parts} partes iguales.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"DIVIDEMURO: {exc}")
        self._prompt()

    def preview_segments(self, cursor):
        if self.p1 is None or math.dist(self.p1, cursor) < 1e-6:
            return []
        try:
            lines = self._lines(self.p1, tuple(cursor), self.length or 1.0, None)
        except ValueError:
            return [(self.p1, tuple(cursor))]
        from .architectural_v10 import wall_corners
        segs = [(self.p1, tuple(cursor))]
        for a, b, ref in lines:
            c = wall_corners(a, b, self.thickness, ref)
            segs += list(zip(c, c[1:] + c[:1]))
        return segs


# --- RECINTO -----------------------------------------------------------------------

SPACE_LAYER = "ARQ-RECINTOS"


def create_space(seed, room, *, name, number, height, base=0.0, level="Planta baja", use="",
                 ceiling=False, enclosure="interior", cte=None, height_mode="manual",
                 boundary_mode="walls", level_id=None):
    """AddEntityCommand of a space: closed outline + its BIM record (seed)."""
    import uuid
    from core.actions import AddEntityCommand
    from .architectural import _xdata
    rec = {"kind": "space", "schema": 1, "id": uuid.uuid4().hex, "ifc_class": "IfcSpace",
           "seed": [float(seed[0]), float(seed[1])], "ref_vertex": list(room["outer"][0]),
           "name": name, "number": str(number), "use": use, "level": level,
           "base": float(base), "height": float(height), "ceiling": bool(ceiling), "enclosure": enclosure,
           "cte": dict(cte or {}), "area": room["area"],
           "perimeter": room["perimeter"], "islands": [[list(q) for q in h] for h in room["holes"]]}
    rec.update(height_mode=height_mode, boundary_mode=boundary_mode)
    if level_id:
        rec['level_id'] = level_id
    if boundary_mode == 'polyline':
        rec['boundary'] = [list(q) for q in room['outer']]

    def factory(msp):
        e = msp.add_lwpolyline([tuple(q) for q in room["outer"]], close=True)
        return _xdata(msp, e, rec)
    from .level_layers import tagged
    return tagged(AddEntityCommand("ARQ RECINTO", factory, layer=SPACE_LAYER),rec), rec


class RecintoTool(Tool):
    """Space (room) by a click inside it; associative to the walls."""
    name = "RECINTO"

    def wants_raw_text(self):
        from .linea_campos import entrada_con_prefijo
        return (getattr(self, 'pending', None) in ('name', 'use', 'enclosure')
                or entrada_con_prefijo(self.ctx, ('falso',)))

    @property
    def entity_picker(self):
        return self.wants_raw_text()

    def start(self):
        self.name = type(self).name
        from .parameters_arq import load_defaults
        d = load_defaults(_document(self.ctx))["wall"]
        self.slab_height = self.height = float(d["height"])
        self.ceiling = False
        self.height_mode = 'auto'
        self.boundary_mode = 'walls'
        self.points = []
        self.enclosure = "interior"
        self.level = d.get("level") or "Planta baja"
        self.use = ""
        self.cte = {}
        self.next_name = None
        self.number = None
        self.pending = None
        if not self._sheet(first=True):
            return
        self._prompt()

    def _sheet(self, first=False):
        """The space sheet for the next rooms; False if cancelled at the start."""
        from . import bim_dialogs
        try:
            if not bim_dialogs.available(self.ctx):
                return True
            values = bim_dialogs.space_properties(self.ctx, {
                "name": self.next_name or "", "use": self.use, "enclosure": self.enclosure, "cte": self.cte,
                "height": self.height, "height_mode": self.height_mode, "ceiling": self.ceiling, "level": self.level})
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"RECINTO: ficha no disponible ({type(exc).__name__}: {exc}).")
            return True
        if values is None:
            if first:
                self.ctx.echo("RECINTO: cancelado.")
                self.ctx.finish()
                return False
            return True
        self.apply_sheet(values)
        return True

    def apply_sheet(self, values):
        self.next_name = values.get("name") or None
        self.number = values.get("number") or None
        self.use = values.get("use") or ""
        self.cte = dict(values.get("cte") or {})
        self.enclosure = values.get("enclosure") or "interior"
        self.height = float(values.get("height") or self.height)
        self.ceiling = bool(values.get("ceiling"))
        self.height_mode = values.get("height_mode", self.height_mode)
        if not self.ceiling:
            self.slab_height = self.height
        self.level = values.get("level") or self.level

    def _prompt(self):
        mode = 'envolvente automática' if self.height_mode == 'auto' else 'altura manual'
        if self.boundary_mode == 'polyline':
            self.prompt(f'RECINTO ({mode}): puntos de la polilínea; Intro para cerrar [Retroceder/Clic]:')
        else:
            self.prompt(f'RECINTO ({mode}, altura de reserva {self.height:g} m): clic interior '
                        '[Polilínea/Nombre/Altura/Envolvente/Falso techo/Tipo/Uso/D ficha]:')

    def _count(self):
        return sum(1 for e in _document(self.ctx).doc.modelspace()
                   if (metadata(e) or {}).get("kind") == "space")

    def on_option(self, text):
        raw = str(text).strip()
        txt = raw.lower()
        if not self.pending:
            if txt in ('p', 'polilínea', 'polilinea'):
                self.boundary_mode = 'polyline'; self.points = []; self.last_point = None
                self._prompt(); return True
            if txt in ('clic',):
                self.boundary_mode = 'walls'; self.points = []; self.last_point = None
                self._prompt(); return True
            if txt in ('retroceder', 'r') and self.points:
                self.points.pop(); self.last_point = self.points[-1] if self.points else None
                self._prompt(); return True
            if txt in ('envolvente', 'e'):
                self.height_mode = 'auto'; self._prompt(); return True
        if self.pending:
            key, self.pending = self.pending, None
            if key == "name":
                self.next_name = raw
            elif key == "use":
                self.use = raw
            elif key == "enclosure":
                if txt.startswith(("d", "patio")):
                    self.enclosure = "exterior_descubierto"
                else:
                    self.enclosure = "exterior_cubierto" if txt.startswith(("e", "c")) else "interior"
            elif key == "ceiling":
                try:
                    v = float(txt.replace(",", ".")) if txt else 0.0
                    if not (math.isfinite(v) and v >= 0):
                        raise ValueError
                    if v > 0:
                        self.height, self.ceiling = v, True
                        self.height_mode = "auto"
                    else:
                        self.height, self.ceiling = self.slab_height, False
                except ValueError:
                    self.ctx.echo("Altura no válida.")
            else:
                try:
                    v = float(txt.replace(",", "."))
                    if not (math.isfinite(v) and v > 0):
                        raise ValueError
                    self.height = v
                    self.height_mode = "manual"
                except ValueError:
                    self.ctx.echo("Altura no válida.")
            self._prompt()
            return True
        if txt in ("n", "nombre"):
            self.pending = "name"
            self.prompt("Nombre del recinto:")
            return True
        if txt in ("a", "altura"):
            self.pending = "height"
            self.prompt(f"Altura libre del recinto (m) <{self.height:g}>:")
            return True
        if txt in ("t", "tipo"):
            self.pending = "enclosure"
            self.prompt("Tipo de recinto [Interior/Cubierto (terraza, balcón, porche)/Descubierto (patio)]:")
            return True
        if txt in ("f", "falso techo", "falsotecho", "techo"):
            self.pending = "ceiling"
            self.prompt("Altura libre bajo el falso techo (m; 0 = sin falso techo, hasta el forjado):")
            return True
        if txt in ("d", "ficha", "dialogo", "diálogo"):
            self._sheet()
            self._prompt()
            return True
        if txt in ("u", "uso"):
            self.pending = "use"
            self.prompt("Uso del recinto (p. ej. habitable, no habitable):")
            return True
        return False

    def on_enter(self):
        if self.pending:
            self.pending = None
            self._prompt()
            return
        if self.boundary_mode == 'polyline':
            from .slabs import region
            from .geom import spaces as SP, polygon as P
            try:
                room = region(self.points)
                room['perimeter'] = SP._perimeter(room['outer'])
                piece = max(room['pieces'], key=P.area)
                seed = tuple(sum(q[i] for q in piece)/len(piece) for i in (0, 1))
                if not self._create(seed, room):
                    return
            except ValueError as exc:
                self.ctx.echo('RECINTO: '+str(exc)); return
            self.points = []; self.last_point = None; self._prompt(); return
        self.ctx.finish()

    def preview_segments(self, cursor):
        if self.boundary_mode != 'polyline' or not self.points:
            return []
        pts = self.points + ([tuple(cursor[:2])] if cursor is not None else [])
        return list(zip(pts, pts[1:]+pts[:1]))

    def preview_entities(self, cursor):
        if self.boundary_mode != 'polyline' or not self.points or cursor is None:
            return []
        from ezdxf.entities import Text
        a, b = self.points[-1], tuple(cursor[:2])
        return [Text.new(dxfattribs={'text': f'{math.dist(a,b):.3f} m', 'height': .15,
                                    'insert': ((a[0]+b[0])/2, (a[1]+b[1])/2, 0)})]

    def on_point(self, p):
        if self.boundary_mode == 'polyline':
            self.points.append(tuple(map(float, p[:2])))
            self.last_point = self.points[-1]; self._prompt(); return
        from .exchange import read_model
        from .geom import spaces as SP
        doc = _document(self.ctx).doc
        records, columns, _ops, _issues = read_model(doc, strict=False)
        from .geom.bands import solve_records
        from .levels import load
        catalog = load(doc)
        lv = primero((v for v in catalog['levels'] if v['id'] == catalog['active']), "el nivel no figura en el catálogo de niveles")
        from . import particiones_virtuales as VP
        result = solve_records(records, columns, VP.read(doc))
        from .cabinets import red_recintos
        result = red_recintos(result, doc)
        room, why = SP.space_at(SP.network_at(result, lv['elevation']), p,
                                partitions=VP.segments_at(result.virtual_partitions, lv['elevation']))
        if room is None:
            self.ctx.echo("RECINTO: " + ("el punto está dentro de un muro o pilar."
                                         if why == "muro" else
                                         "la estancia no está cerrada (falta un muro o una separación)."))
            return
        for e in doc.modelspace():
            m = metadata(e) or {}
            if m.get("kind") == "space" and m.get("seed"):
                if abs(float(m.get('base', 0))-lv['elevation']) > 1e-7:
                    continue
                if m.get('level_id') and m['level_id'] != lv['id']:
                    continue
                from .space_envelope import outline
                other, _w = outline(m, result, e)
                if other is not None and other["outer"] == room["outer"]:
                    self.ctx.echo(f"RECINTO: esa estancia ya es el recinto {m.get('name')}.")
                    return
        self._create(p, room)

    def _create(self, p, room):
        from . import space_envelope as SE
        from .levels import load, catalog_steps
        from .transactions import SafeArchitecturalCommand
        doc = _document(self.ctx)
        if int(doc.doc.header.get('$INSUNITS', 0)) not in (0, 6):
            self.ctx.echo('RECINTO exige metros; convierta las unidades explícitamente')
            return False
        catalog = load(doc)
        lv = primero((v for v in catalog['levels'] if v['id'] == catalog['active']), "el nivel no figura en el catálogo de niveles")
        n = self._count() + 1
        name = self.next_name or f"Recinto {n}"
        number = self.number or n
        self.next_name = self.number = None
        cmd, rec = create_space(p, room, name=name, number=number, height=self.height,
                                level=self.level, use=self.use, ceiling=self.ceiling,
                                enclosure=self.enclosure, cte=self.cte,
                                base=lv['elevation'], level_id=lv['id'],
                                height_mode=self.height_mode, boundary_mode=self.boundary_mode)
        try:
            envelope = SE.resolve(rec, room, SE.boundaries(doc.doc))
            rec['level'] = lv['name']
            steps = [*catalog_steps(doc, catalog), cmd]
            apply(self.ctx, "ARQ RECINTO", [SafeArchitecturalCommand('ARQ recinto y nivel', steps)], kind="space")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"RECINTO: {type(exc).__name__}: {exc}")
            return False
        islas = f", {len(room['holes'])} isla(s) descontada(s)" if room["holes"] else ""
        num = lambda v: f"{v:.2f}".replace(".", ",")  # noqa: E731
        self.ctx.echo(f"RECINTO: {name}: {num(room['area'])} m², perímetro {num(room['perimeter'])} m"
                      f"{islas}; altura libre máxima {num(envelope['height'])} m, límite {envelope['upper_limit']}"
                      f"{' hasta el falso techo' if self.ceiling else ''}.")
        self._prompt()
        return True


TOOLS = TOOLS + (RecintoTool, DivideMuroTool, BorraTramoTool, ParteMuroTool, UnirMuroTool)


def _is_number_text(txt):
    try:
        v = float(str(txt).replace(",", "."))
        return math.isfinite(v) and v > 0
    except ValueError:
        return False

# Reexportaciones deliberadas: conservan las referencias de las órdenes existentes.
__all__ = [
    'CD',
    'FACE_TOL',
    'MAX_THICKNESS',
    'MIN_THICKNESS',
    'SPACE_LAYER',
    'TOOLS',
    '_EPS',
    'BorraTramoTool',
    'CompositeCommand',
    'D',
    'DefensaTool',
    'DeferredCommand',
    'DivideMuroTool',
    'EditArchitecturalCommand',
    'EstiraMuroTool',
    'MuroCarasTool',
    'MuroParaleloTool',
    'ParteMuroTool',
    'ParticionVirtualTool',
    'PivotaMuroTool',
    'RecintoTool',
    'Tool',
    'UnirMuroTool',
    'WallTypeChoice',
    '_EndTool',
    '_MuroV10',
    '_dist_seg',
    '_document',
    '_find_openings',
    '_fmt_num',
    '_is_number_text',
    '_is_tab_value',
    '_is_thickness',
    '_openings_of',
    '_props',
    '_rehost',
    '_typed_thickness',
    '_wall_frame',
    'apply',
    'copy',
    'create_space',
    'create_wall',
    'crossing_params',
    'edit_opening',
    'line_of',
    'math',
    'metadata',
    'read_thickness',
    'refuse_curved',
    'reshape_wall',
    'spec_of',
    'specs_in',
    'split_wall',
    'sub_wall',
    'wall_from_pick',
    'walls_in',
]
