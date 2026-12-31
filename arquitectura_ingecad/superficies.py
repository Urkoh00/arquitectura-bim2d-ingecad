# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: SUPERFICIES: superficie útil de los recintos según criterio normativo, y su tabla.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Useful floor area («superficie útil») of a room by a regulatory criterion.

The geometric room (``geom.spaces``) is the free floor between the faces of
walls and columns: it is what the 3D space and the IFC use, coplanar with
the elements around it. The USEFUL area applies a criterion on top of it.

Criterion ``extremadura_2019`` (Decreto 10/2019 de la Junta de Extremadura,
art. 2.3 y 2.4):

* useful area: closed by the inner face of the enclosures; deducted:
  partitions and other interior dividing elements, doors included (the room
  stops at the faces of its walls, so a door's threshold never counts);
  any vertical structural element, duct or conduit whose horizontal
  section exceeds 100 cm² (smaller ones are NOT deducted: they are given
  back to the room); floor with a free height under 1,50 m; the interior
  staircase, on the floor it starts from and on the one it reaches, and the
  holes of the slab (``huecos_planta``);
* half of the floor of covered private exterior spaces (terraces,
  galleries, balconies, drying areas, porches) at least 50 cm deep;
* useful habitable area: the useful area with the minimum free height the
  decree requires (``habitable_height``; the figure is in its annex and
  is a setting here, to be checked against the text in force).
"""
from __future__ import annotations

from . import superficies_calculo

criterion = superficies_calculo.criterion
small_columns = superficies_calculo.small_columns
useful_result = superficies_calculo.useful_result
depth = superficies_calculo.depth
_hull = superficies_calculo.envolvente_convexa
evaluate = superficies_calculo.evaluate
CRITERIA = superficies_calculo.CRITERIA
DEFAULT = superficies_calculo.DEFAULT
ENCLOSURES = superficies_calculo.ENCLOSURES


def table(drawing, crit=None):
    """Rows and totals of the drawing's rooms (for SUPERFICIES and the export)."""
    from .exchange import read_model, read_spaces
    from .geom import junctions as J
    from .geom import spaces as SP
    records, columns, _ops, _issues = read_model(drawing, strict=False)
    specs = J.walls_from_records(records)
    from .geom.bands import solve_records
    from . import particiones_virtuales as VP
    result = solve_records(records, columns, VP.read(drawing))
    res_u = useful_result(specs, columns, crit, records=records, partitions=result.virtual_partitions)
    from .parameters_arq import general_options
    by_use = general_options(drawing)["usar_usos"]
    rows, totals = [], {"useful_interior": 0.0, "exterior_computable": 0.0, "computable": 0.0,
                        "habitable": 0.0, "construida": 0.0, "construida_por_planta": {}}
    activo, medidos = _planta_activa(drawing), []
    from . import space_envelope as SE
    limits = SE.boundaries(drawing)
    from . import cabinets as C
    cabinet_items=C.placed(drawing)
    from . import huecos_planta as HP
    huecos = HP.leer(drawing)
    for _ident, m, _e in read_spaces(drawing):
        # La planta se toma de la metadata del recinto tal cual se leyó, antes
        # de resolver su envolvente: es presentación del cuadro, no geometría.
        lvl = m.get("level") or ""
        try:
            room, _why = SE.outline(m, result, _e)
        except ValueError as exc:
            # recinto por polilínea con una entidad dañada: fila con error,
            # el resto del cuadro sigue (revisión del 24-11)
            rows.append({"name": m.get("name") or "Recinto", "level": lvl, "error": str(exc)})
            continue
        if room is None:
            rows.append({"name": m.get("name") or "Recinto", "level": lvl, "error": "no está cerrado"})
            continue
        try:
            m = SE.effective(m, SE.resolve(m, room, limits))
        except ValueError as exc:
            # un recinto imposible no deja sin cuadro al resto (revisión 24-11)
            rows.append({"name": m.get("name") or "Recinto", "level": lvl, "error": str(exc)})
            continue
        room_u = (SE.outline(m, res_u, _e)[0]
                  if res_u is not None else None)
        from . import cabinets as C
        obstacles=C.obstacles(drawing,m,room,cabinet_items)
        from .parameters_arq import general_options
        room_u=C.useful_by_criterion(room_u or room,obstacles,
                                     general_options(drawing).get('armarios_superficie_util','computan'))
        room_u, escalera = HP.descontar(m, room_u, huecos)
        ev = evaluate(m, room, room_u, crit, by_use=by_use, documento=drawing, escalera=escalera)
        rows.append({"name": m.get("name") or "Recinto", "level": m.get("level") or lvl,
                     "use": m.get("use") or "",
                     "enclosure": m.get("enclosure") or "interior", "height": float(m.get("height") or 0),
                     "net": room["area"], **ev})
        medidos.append({"registro": {**m, "level": (lvl or "").strip() or activo}, "sala": room})
        if (m.get("enclosure") or "interior") == "interior":
            totals["useful_interior"] += ev["computable"]
        else:
            totals["exterior_computable"] += ev["computable"]
        totals["computable"] += ev["computable"]
        if ev["habitable"]:
            totals["habitable"] += ev["computable"]
    from .superficie_construida import medir
    for planta in medir(medidos, result, {ident: datos for ident, datos in records}):
        por_planta = totals["construida_por_planta"]
        por_planta[planta["planta"]] = por_planta.get(planta["planta"], 0.0) + planta["construida"]
    totals["construida"] = sum(totals["construida_por_planta"].values())
    return rows, totals


def _planta_activa(drawing):
    from .levels import load
    cat = load(getattr(drawing, "doc", drawing))
    return next((v for v in cat["levels"] if v["id"] == cat.get("active")), cat["levels"][0])["name"]


def _subtotales_vacios():
    return {"useful_interior": 0.0, "exterior_computable": 0.0,
            "computable": 0.0, "habitable": 0.0, "construida": 0.0}


def _acumular(dest, r):
    """Suma una fila al subtotal con el mismo criterio que ``table`` (los
    recintos con error no suman)."""
    if "error" in r:
        return
    if (r.get("enclosure") or "interior") == "interior":
        dest["useful_interior"] += r["computable"]
    else:
        dest["exterior_computable"] += r["computable"]
    dest["computable"] += r["computable"]
    if r.get("habitable"):
        dest["habitable"] += r["computable"]


def agrupar_por_planta(rows, totals, drawing):
    """Agrupa las filas del cuadro por planta, ordenadas por cota, con subtotal
    por planta y total de edificio.

    Devuelve ``(grupos, total_edificio)``: cada grupo es
    ``{'planta': nombre, 'filas': [...], 'subtotales': {...}}`` y los subtotales
    y el total tienen las mismas claves que ``totals`` (el total global de
    ``table``). Es presentación del mismo cuadro: no recalcula geometría ni
    redondea para decidir a qué planta pertenece un recinto."""
    from .levels import load
    cat = load(getattr(drawing, "doc", drawing))
    activo = _planta_activa(drawing)
    # orden por cota (y nombre a igualdad de cota, estable); las plantas que no
    # estén en el catálogo se colocan al final, en el orden en que aparecen.
    orden = [v["name"] for v in sorted(cat["levels"],
                                       key=lambda v: (float(v["elevation"]), v["name"]))]
    rango = {n: i for i, n in enumerate(orden)}

    grupos_por_nombre, aparicion = {}, []
    for r in rows:
        n = (r.get("level") or "").strip() or activo
        if n not in grupos_por_nombre:
            grupos_por_nombre[n] = {"planta": n, "filas": [], "subtotales": _subtotales_vacios()}
            aparicion.append(n)
        grupos_por_nombre[n]["filas"].append(r)
        _acumular(grupos_por_nombre[n]["subtotales"], r)

    nombres = sorted(aparicion,
                     key=lambda n: (rango.get(n, len(orden)), aparicion.index(n)))
    grupos = [grupos_por_nombre[n] for n in nombres]
    for g in grupos:
        g["subtotales"]["construida"] = totals.get("construida_por_planta", {}).get(g["planta"], 0.0)
    total = _subtotales_vacios()
    for g in grupos:
        for k in total:
            total[k] += g["subtotales"][k]
    return grupos, total


def _m2(v):
    return f"{v:.2f}".replace(".", ",")


def superficies(ctx, *args):
    """The schedule in the command line only (kept for scripts and tests)."""
    return report(ctx)


# --- the schedule drawn in the plan -------------------------------------------------

TABLE_LAYER = "ARQ-CUADROS"
TABLE_KIND = "area_table"
COLUMNS = (("Nº", 2), ("Recinto", 10), ("Uso", 6), ("Sup. útil (m²)", 8), ("Coef.", 4),
           ("Computable (m²)", 8), ("Altura (m)", 6), ("Habitable", 6))


def table_cells(rows, totals):
    """The schedule as text rows (header first) and its total rows."""
    body = []
    n = 0
    for r in rows:
        n += 1
        if "error" in r:
            body.append([str(n), r["name"], "", "no cerrado", "", "", "", ""])
            continue
        body.append([str(n), r["name"], r.get("use") or "", _m2(r["useful"]), f"{r['factor']:g}".replace(".", ","),
                     _m2(r["computable"]), _m2(r["height"]), "Sí" if r["habitable"] else "No"])
    foot = [["", "Superficie útil interior", "", "", "", _m2(totals["useful_interior"]), "", ""]]
    if totals["exterior_computable"]:
        foot.append(["", "Exteriores cubiertos (50 %)", "", "", "", _m2(totals["exterior_computable"]), "", ""])
    foot += [["", "Superficie útil computable", "", "", "", _m2(totals["computable"]), "", ""],
             ["", "Superficie útil habitable", "", "", "", _m2(totals["habitable"]), "", ""]]
    if totals.get("construida"):
        foot.append(["", "Superficie construida", "", "", "", _m2(totals["construida"]), "", ""])
    return [c for c, _w in COLUMNS], body, foot


def layout(rows, totals, origin, h=0.20):
    """Lines and texts of the schedule, its top-left corner at ``origin``:
    ([(a, b)], [(text, (x, y), height, align)]). ``h``: text height (m)."""
    header, body, foot = table_cells(rows, totals)
    unit = 0.55 * h                                   # a character's width (sans serif)
    widths = [max(w, len(header[i]), *(len(r[i]) for r in body + foot if i != 1 or r in body)) * unit + h
              for i, (_c, w) in enumerate(COLUMNS)]
    rh = 1.8 * h
    x0, y0 = float(origin[0]), float(origin[1])
    total_w = sum(widths)
    texts = [("CUADRO DE SUPERFICIES", (x0, y0 + 0.9 * h), 1.25 * h, "left")]
    lines = []
    all_rows = [header] + body + foot
    y = y0
    ys = [y]
    for k, r in enumerate(all_rows):
        cy = y - rh / 2
        x = x0
        for i, cell in enumerate(r):
            if cell:
                right = i >= 3
                texts.append((cell, (x + widths[i] - h / 2 if right else x + h / 2, cy), h,
                              "right" if right else "left"))
            x += widths[i]
        y -= rh
        ys.append(y)
    for k, yy in enumerate(ys):
        lines.append(((x0, yy), (x0 + total_w, yy)))
    bottom = ys[-1]
    foot_top = ys[1 + len(body)]
    x = x0
    for i, w in enumerate(widths + [0.0]):
        top = y0
        # in the total rows only the outer frame and the value column are drawn
        lines.append(((x, top), (x, foot_top)))
        if i in (0, 5, 6, len(widths)):
            lines.append(((x, foot_top), (x, bottom)))
        x += w
    texts.append((f"Criterio: {criterion()['label']}", (x0, bottom - 0.9 * h), 0.8 * h, "left"))
    return lines, texts


def _bloque_rejilla(filas, widths, x0, y_top, h, rh):
    """Rejilla completa de ``filas`` (lista de listas de celdas) desde ``y_top``
    hacia abajo, con todas las líneas. Devuelve ``(lines, texts, y_bottom)``."""
    lines, texts = [], []
    total_w = sum(widths)
    ys = [y_top]
    y = y_top
    for r in filas:
        cy = y - rh / 2
        x = x0
        for i, cell in enumerate(r):
            if cell:
                right = i >= 3
                texts.append((cell, (x + widths[i] - h / 2 if right else x + h / 2, cy), h,
                              "right" if right else "left"))
            x += widths[i]
        y -= rh
        ys.append(y)
    for yy in ys:
        lines.append(((x0, yy), (x0 + total_w, yy)))
    x = x0
    for w in list(widths) + [0.0]:
        lines.append(((x, y_top), (x, y)))
        x += w
    return lines, texts, y


def layout_por_planta(grupos, total_edificio, origin, h=0.20):
    """Como ``layout`` pero con un sub-cuadro por planta (rótulo, recintos y
    subtotal), apilados de arriba abajo, y una fila de TOTAL EDIFICIO al pie.
    Las columnas se alinean entre plantas (anchos comunes). Esquina superior
    izquierda en ``origin``; devuelve ``([(a, b)], [(texto, (x, y), h, align)])``."""
    unit = 0.55 * h
    bloques = [(g["planta"], *table_cells(g["filas"], g["subtotales"])) for g in grupos]
    header0 = [c for c, _w in COLUMNS]
    cuerpos = [r for _n, _hd, body, foot in bloques for r in body + foot]
    widths = [max(w, len(header0[i]), *([len(r[i]) for r in cuerpos] or [0])) * unit + h
              for i, (_c, w) in enumerate(COLUMNS)]
    rh = 1.8 * h
    x0, y0 = float(origin[0]), float(origin[1])
    texts = [("CUADRO DE SUPERFICIES POR PLANTA", (x0, y0 + 0.9 * h), 1.25 * h, "left")]
    lines = []
    y = y0
    for nombre, header, body, foot in bloques:
        texts.append((f"PLANTA: {nombre}", (x0 + h / 2, y - rh / 2), 0.95 * h, "left"))
        y -= rh                                           # fila del rótulo de planta
        ln, tx, y = _bloque_rejilla([header] + body + foot, widths, x0, y, h, rh)
        lines += ln
        texts += tx
        y -= rh                                           # aire entre plantas
    filas_total = [["", "TOTAL EDIFICIO — superficie útil computable", "", "", "",
                    _m2(total_edificio["computable"]), "", ""]]
    if total_edificio.get("construida"):
        filas_total.append(["", "TOTAL EDIFICIO — superficie construida", "", "", "",
                            _m2(total_edificio["construida"]), "", ""])
    ln, tx, y = _bloque_rejilla(filas_total, widths, x0, y, h, rh)
    lines += ln
    texts += tx
    texts.append((f"Criterio: {criterion()['label']}", (x0, y - 0.9 * h), 0.8 * h, "left"))
    return lines, texts


class AreaTableCommand:
    """Draw the schedule (and erase the previous one in the same step)."""
    name = "ARQ CUADRO DE SUPERFICIES"

    def __init__(self, lines, texts, old=()):
        self.lines, self.texts, self.old = lines, texts, list(old)
        self.made = []
        self.erase = None
        self.orden_capa = None
        self.creada = False

    def do(self, document):
        import uuid

        from .architectural import guardar_datos_bim as _xdata
        msp = document.doc.modelspace()
        if self.orden_capa is None and TABLE_LAYER not in document.doc.layers:
            from core.layers import NewLayerCommand
            self.orden_capa = NewLayerCommand(TABLE_LAYER, color=7)
        if self.orden_capa is not None:
            self.orden_capa.do(document)
        if self.old:
            from core.actions import EraseCommand
            if self.erase is None:
                self.erase = EraseCommand(self.old)
            self.erase.do(document)
        if self.creada:
            # Rehacer recupera las mismas entidades y la misma identidad de tabla.
            from .architectural import reenlazar
            for entidad in self.made:
                reenlazar(msp, entidad)
            return
        tag = {"kind": TABLE_KIND, "schema": 1, "table_id": uuid.uuid4().hex}
        self.made = []
        completado = False
        try:
            for a, b in self.lines:
                e = msp.add_line(a, b, dxfattribs={"layer": TABLE_LAYER})
                self.made.append(e)
                _xdata(msp, e, tag)
            from ezdxf.enums import TextEntityAlignment as A
            align = {"left": A.MIDDLE_LEFT, "right": A.MIDDLE_RIGHT}
            for text, p, h, al in self.texts:
                t = msp.add_text(text, dxfattribs={"layer": TABLE_LAYER, "height": h})
                self.made.append(t)
                t.set_placement(p, align=align[al])
                _xdata(msp, t, tag)
            completado = True
        finally:
            if not completado:
                # Un fallo a medias no deja entidades sueltas ni el cuadro anterior borrado (TAREA 4, B7).
                for entidad in self.made:
                    if entidad.is_alive:
                        msp.delete_entity(entidad)
                self.made = []
                if self.erase is not None:
                    self.erase.undo(document)
                if self.orden_capa is not None:
                    self.orden_capa.undo(document)
        self.creada = True

    def undo(self, document):
        msp = document.doc.modelspace()
        for e in self.made:
            if e.is_alive and e.dxf.owner is not None:
                msp.unlink_entity(e)
        if self.erase is not None:
            self.erase.undo(document)
        if self.orden_capa is not None:
            self.orden_capa.undo(document)


def existing_tables(drawing):
    """The entities of the schedules already drawn, and the top-left corner
    of the first one (its title's insertion, raised back to the frame)."""
    from .architectural import metadata
    ents = [e for e in drawing.modelspace() if (metadata(e) or {}).get("kind") == TABLE_KIND]
    corner = None
    for e in ents:
        if e.dxftype() == "TEXT" and e.dxf.text.startswith("CUADRO DE SUPERFICIES"):
            p = e.get_placement()[1] if hasattr(e, "get_placement") else e.dxf.insert
            corner = (float(p[0]), float(p[1]) - 0.9 * float(e.dxf.height) / 1.25)
    return ents, corner


def report(ctx, drawing=None):
    """The schedule as text in the command line (SUPERFICIES prints it first)."""
    rows, totals = table(drawing if drawing is not None else ctx.document.doc)
    ctx.echo(f"SUPERFICIES — criterio: {criterion()['label']}")
    if not rows:
        ctx.echo("No hay recintos. Créelos con RECINTO.")
        return rows, totals
    for r in rows:
        if "error" in r:
            ctx.echo(f"  {r['name']}: {r['error']}")
            continue
        line = f"  {r['name']}: útil {_m2(r['useful'])} m²"
        if r["factor"] != 1.0:
            line += f" × {r['factor']:g} = {_m2(r['computable'])} m²".replace(".", ",")
        line += f"; altura {_m2(r['height'])} m" + ("; habitable" if r["habitable"] else "")
        if r["notes"]:
            line += " (" + "; ".join(r["notes"]) + ")"
        ctx.echo(line)
    ctx.echo(f"Superficie útil interior: {_m2(totals['useful_interior'])} m²")
    if totals["exterior_computable"]:
        ctx.echo(f"Espacios exteriores cubiertos (50 %): {_m2(totals['exterior_computable'])} m²")
    ctx.echo(f"Superficie útil computable: {_m2(totals['computable'])} m²")
    ctx.echo(f"Superficie útil habitable (altura ≥ {_m2(criterion()['habitable_height'])} m; "
             f"≥ {_m2(criterion()['low_rooms_height'])} m en baños, aseos, vestíbulos y pasillos): "
             f"{_m2(totals['habitable'])} m²")
    if totals["construida"]:
        ctx.echo(f"Superficie construida (norma 11.3 del RD 1020/1993): {_m2(totals['construida'])} m²"
                 + (" — " + "; ".join(f"{n}: {_m2(v)} m²" for n, v in totals["construida_por_planta"].items())
                    if len(totals["construida_por_planta"]) > 1 else ""))
    _circulos(ctx, drawing if drawing is not None else ctx.document.doc)
    ctx.echo("Los descuelgues parciales hasta 2,20 m en el 40 % de una estancia no se modelan "
             "(cada recinto tiene una sola altura).")
    return rows, totals


def _circulos(ctx, dibujo):
    """Círculo libre más grande de cada recinto interior, fuera de puertas, escaleras y muebles."""
    from . import planta_recintos as PR
    from .geom import circulo
    medidas = []
    for r in PR.leer(dibujo)["recintos"]:
        if r["interior"]:
            diametro, _centro = circulo.mayor(r["sala"]["outer"], r["sala"]["holes"], PR.obstaculos(r))
            medidas.append(f"{r['nombre']} {_m2(diametro)} m")
    if medidas:
        ctx.echo("Círculo libre inscrito (fuera del barrido de las puertas, escaleras y muebles): Ø "
                 + "; ".join(medidas))


def _tool_base():
    from tools.base import Tool
    return Tool


class SuperficiesTool(_tool_base()):
    """SUPERFICIES: the schedule in the command line and, at the point
    given, drawn in the plan (A: update the one already drawn, in place)."""
    name = "SUPERFICIES"

    def start(self):
        from .compat import require_document
        self.doc = require_document(self.ctx)
        self.h = 0.20
        self.pending = False
        self.por_planta = False
        self.rows, self.totals = report(self.ctx, self.doc.doc)
        if not self.rows:
            self.ctx.finish()
            return
        self._prompt()

    def _prompt(self):
        _ents, corner = existing_tables(self.doc.doc)
        extra = "/Actualizar el cuadro existente" if corner is not None else ""
        agr = "sin agrupar" if not self.por_planta else "por planta"
        self.prompt(f"SUPERFICIES ({agr}): esquina superior izquierda del cuadro (texto de {_m2(self.h)} m) o "
                    f"[altura de Texto/Por planta{extra}/Fin]:")

    def _draw(self, origin):
        from .transactions import SafeArchitecturalCommand
        old, _c = existing_tables(self.doc.doc)
        if self.por_planta:
            grupos, total_ed = agrupar_por_planta(self.rows, self.totals, self.doc.doc)
            lines, texts = layout_por_planta(grupos, total_ed, origin, self.h)
            detalle = f"{len(self.rows)} recintos en {len(grupos)} plantas"
        else:
            lines, texts = layout(self.rows, self.totals, origin, self.h)
            detalle = f"{len(self.rows)} recintos"
        self.ctx.execute(SafeArchitecturalCommand("ARQ CUADRO DE SUPERFICIES", [AreaTableCommand(lines, texts, old)]))
        self.ctx.echo(f"SUPERFICIES: cuadro de {detalle} dibujado en la capa {TABLE_LAYER}"
                      + (" (sustituye al anterior)." if old else "."))
        self.ctx.finish()

    def on_point(self, p):
        self._draw((float(p[0]), float(p[1])))

    def on_option(self, text):
        t = str(text).strip().lower()
        if self.pending:
            self.pending = False
            try:
                v = float(t.replace(",", "."))
                if not (v > 0):
                    raise ValueError
                self.h = v
            except ValueError:
                self.ctx.echo("SUPERFICIES: altura de texto no válida.")
            self._prompt()
            return True
        if t in ("t", "texto"):
            self.pending = True
            self.prompt("Altura del texto del cuadro (m; 0,20 a escala 1:100 = 2 mm):")
            return True
        if t in ("p", "planta", "por", "porplanta", "por planta"):
            self.por_planta = not self.por_planta
            self.ctx.echo("SUPERFICIES: cuadro " + ("agrupado por planta." if self.por_planta
                                                     else "sin agrupar."))
            self._prompt()
            return True
        if t in ("a", "actualizar"):
            _ents, corner = existing_tables(self.doc.doc)
            if corner is None:
                self.ctx.echo("SUPERFICIES: no hay cuadro que actualizar; indique dónde dibujarlo.")
                return True
            self._draw(corner)
            return True
        if t in ("f", "fin"):
            self.ctx.finish()
            return True
        return False

    def on_enter(self):
        self.ctx.finish()


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
acumular_subtotal = _acumular
subtotales_vacios = _subtotales_vacios
