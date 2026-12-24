# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: muros trazado; conserva las operaciones y el único paso de Deshacer.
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
from .muros_interaccion import (FACE_TOL, WallTypeChoice, _typed_thickness)
from .validacion_muros import (_is_number_text, _is_tab_value)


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
