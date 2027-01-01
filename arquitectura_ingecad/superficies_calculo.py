# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: calcula superficies útiles con el criterio existente, sin herramientas del anfitrión.
from __future__ import annotations

from .incidencias_ejecucion import ERRORES_DATOS, registrar

CRITERIA = {
    "extremadura_2019": {
        "label": "Decreto 10/2019 de Extremadura, art. 2.3",
        "max_section_kept": 0.0100,  # m²: up to 100 cm² is not deducted
        "min_free_height": 1.50,  # m: lower floor is not useful area
        "exterior_factor": 0.50,  # covered private exterior spaces
        "exterior_min_depth": 0.50,  # m
        # Anexo I, apartado 2, 2.1.B (DOE 18/02/2019, checked by the user on
        # 07/11/2026): 2,50 m; drops to 2,20 m on up to 40 % of each room
        # (not modelled: one height per room); 100 % at 2,20 m in baños,
        # aseos, vestíbulos y pasillos.
        "habitable_height": 2.50,
        "low_rooms_height": 2.20,
        "low_rooms": (
            "baño",
            "bano",
            "aseo",
            "vestíbulo",
            "vestibulo",
            "pasillo",
            "distribuidor",
        ),
    },
}
DEFAULT = "extremadura_2019"
ENCLOSURES = ("interior", "exterior_cubierto", "exterior_descubierto")


def criterion(name=None):
    return CRITERIA.get(name or DEFAULT, CRITERIA[DEFAULT])


def small_columns(columns, crit=None):
    """Ids of columns whose plan section does not exceed the kept limit."""
    from .geom import polygon as P

    c = criterion(crit)
    out = set()
    for cid, m in columns:
        try:
            if (
                abs(P.area([tuple(map(float, q[:2])) for q in m["polygon"]]))
                <= c["max_section_kept"] + 1e-12
            ):
                out.add(cid)
        except ERRORES_DATOS as error:
            registrar("superficies.small_columns", error, identificador=cid)
    return out


def useful_result(specs, columns, crit=None, records=None, partitions=()):
    """The junction solution without the columns that are not deducted
    (or None when there is none: then it is the ordinary solution)."""
    from .geom import junctions as J

    small = small_columns(columns, crit)
    if not small:
        return None
    if records is not None:
        from .geom.bands import solve_records

        return solve_records(
            records, [(cid, m) for cid, m in columns if cid not in small], partitions
        )
    from .geom.bands import column_inputs

    return J.solve(
        specs, column_inputs([(cid, m) for cid, m in columns if cid not in small])
    )


def depth(room):
    """Shortest side of the minimum-area rectangle around the room (its
    outer outline; one side of that rectangle lies on a convex hull edge).
    Pure Python: IngeCAD does not ship shapely."""
    import math

    pts = _hull([tuple(map(float, q[:2])) for q in room["outer"]])
    if len(pts) < 3:
        return 0.0
    best = None
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        ln = math.hypot(x1 - x0, y1 - y0)
        if ln < 1e-12:
            continue
        ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
        us = [x * ux + y * uy for x, y in pts]
        ns = [-x * uy + y * ux for x, y in pts]
        a, b = max(us) - min(us), max(ns) - min(ns)
        if best is None or a * b < best[0] - 1e-15:
            best = (a * b, min(a, b))
    return best[1] if best else 0.0


def _hull(pts):
    """Convex hull, counter-clockwise (monotone chain)."""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def evaluate(meta, room, room_useful=None, crit=None, by_use=None, documento=None, escalera=0.0):
    """{'useful': m², 'factor': coefficient, 'computable': m², 'habitable': bool,
    'notes': [..]} for a room (``room_useful``: the same room solved without
    the columns that are not deducted). ``escalera``: m² already taken out of
    ``room_useful`` for the interior stair and the slab holes (huecos_planta)."""
    c = criterion(crit)
    from .presentacion import longitud

    useful = float((room_useful or room)["area"])
    height = float(meta.get("height") or 0.0)
    notes = []
    enclosure = meta.get("enclosure") or "interior"
    factor = 1.0
    if height < c["min_free_height"]:
        factor = 0.0
        notes.append(
            "altura libre menor de "
            + longitud(c["min_free_height"], documento)
            + " m: no computa"
        )
    elif enclosure == "exterior_descubierto":
        factor = 0.0
        notes.append(
            "patio o espacio exterior descubierto: no computa como superficie útil"
        )
    elif enclosure == "exterior_cubierto":
        if depth(room) + 1e-9 >= c["exterior_min_depth"]:
            factor = c["exterior_factor"]
            notes.append("espacio exterior cubierto: computa el 50 %")
        else:
            factor = 0.0
            notes.append(
                "espacio exterior de menos de "
                + longitud(c["exterior_min_depth"], documento)
                + " m de fondo: no computa"
            )
    if escalera > 1e-6:
        notes.append(f"descontados {escalera:.2f} m² de escalera o hueco".replace(".", ","))
    if room_useful is not None and useful + escalera - float(room["area"]) > 1e-9:
        notes.append("pilares o conductos de hasta 100 cm² no descontados")
    # what kind of room it is (bathroom, corridor... need less height): by its
    # «Uso» when the drawing works with uses (general options), by its name
    # otherwise; the free name never changes a room that has a use
    use, name = (meta.get("use") or "").strip(), (meta.get("name") or "").strip()
    if by_use is None:
        words = f"{name} {use}"
    elif by_use:
        words = use or name
        if not use:
            notes.append("sin uso asignado: se clasifica por el nombre")
    else:
        words = name
    low_room = any(k in words.lower() for k in c.get("low_rooms", ()))
    needed = c["low_rooms_height"] if low_room else c["habitable_height"]
    if enclosure == "interior" and factor > 0 and height + 1e-9 < needed:
        notes.append(
            "altura libre por debajo de "
            + longitud(needed, documento)
            + " m: no es superficie útil habitable"
        )
    return {
        "useful": useful,
        "factor": factor,
        "computable": useful * factor,
        "habitable": enclosure == "interior" and factor > 0 and height + 1e-9 >= needed,
        "notes": notes,
        "criterion": c["label"],
    }


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
envolvente_convexa = _hull
