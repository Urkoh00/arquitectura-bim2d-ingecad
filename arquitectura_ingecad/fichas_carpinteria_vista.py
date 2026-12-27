# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas carpinteria vista; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

from .incidencias_ejecucion import ERRORES_ORDEN


CARPENTRY_MATERIALS = (
    "Madera",
    "Aluminio",
    "PVC",
    "Acero",
    "Vidrio",
    "Vidrio laminar",
    "Piedra",
    "Mármol",
    "Hormigón polímero",
)


PREVIEW_COLORS = {
    "frame": (138, 90, 51),
    "leaf": (176, 122, 72),
    "glass": (158, 195, 230),
    "sill": (216, 210, 196),
    "handle": (140, 146, 153),
    "trim": (138, 90, 51),
    "shutter": (150, 100, 58),
    "slat": (186, 138, 90),
    "post": (150, 155, 160),
    "fin": (200, 198, 192),
    "canvas": (214, 120, 80),
    "guide": (150, 155, 160),
    "box": (190, 192, 195),
}


PREVIEW_PARTS = (
    ("sill", "alféizar"),
    ("frame", "marco"),
    ("leaf", "hojas"),
    ("glass", "vidrio"),
    ("trim", "tapajuntas"),
    ("handle", "manilla"),
    ("guide", "guías"),
    ("slat", "lamas o tablero"),
    ("shutter", "contraventana"),
    ("box", "cajón"),
    ("post", "montantes"),
    ("fin", "aletas"),
    ("canvas", "lona"),
)


def papeles_carpinteria(piezas):
    """Papeles carpinteria; comparte la implementación usada por las órdenes."""
    papeles = {pieza["role"] for pieza in piezas}
    desconocidos = papeles - {papel for papel, _nombre in PREVIEW_PARTS}
    if desconocidos:
        raise ValueError("Papel de pieza no reconocido: " + ", ".join(sorted(desconocidos)))
    return papeles

# Alias interno conservado para los módulos que aún usan este nombre.
_papeles_carpinteria = papeles_carpinteria


MATERIAL_COLORS = (
    ("vidrio", (158, 195, 230)),
    ("madera", (176, 122, 72)),
    ("alumin", (178, 183, 189)),
    ("acero", (140, 146, 153)),
    ("pvc", (240, 240, 236)),
    ("piedra", (216, 210, 196)),
    ("mármol", (232, 229, 222)),
    ("marmol", (232, 229, 222)),
    ("hormig", (200, 198, 192)),
)


def material_color(material, role):
    """The colour a piece is drawn with: by its material's name (as in
    IngeTrazo), or by its role when the material says nothing."""
    low = str(material or "").lower()
    for key, rgb in MATERIAL_COLORS:
        if key in low:
            return rgb
    return PREVIEW_COLORS[role]

# Alias interno conservado para los módulos que aún usan este nombre.
_material_color = material_color


def carpentry_preview(get_record, wall_thickness=0.25):
    """A small drawing of the carpentry being defined, from the SAME code
    that draws it in the plan (``openings.plan_symbol``) and builds its
    pieces in 3D (``openings.carpentry_parts``): elevation above, plan
    below, on a sample wall. ``get_record()`` gives the sheet's values."""
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPolygonF
    from PySide6.QtWidgets import QWidget
    from . import openings as OP
    from . import protecciones as PT
    from .geom import junctions as J

    class Preview(QWidget):
        def __init__(self):
            super().__init__()
            self.setMinimumSize(300, 340)
            self.error = ""

        def sample(self):
            rec = get_record()
            # Una hoja abierta sale del hueco: la muestra de muro se alarga por los dos lados.
            margin = 0.4 + max(*PT.alcance(rec), *OP.SF.alcance(rec))
            rec = OP.normalise({**rec, "offset": margin})
            width = float(rec.get("width") or 0.9)
            spec = J.walls_from_records(
                [
                    (
                        "muestra",
                        {
                            "id": "muestra",
                            "kind": "wall",
                            "a": [0.0, 0.0],
                            "b": [width + 2 * margin, 0.0],
                            "thickness": wall_thickness,
                            "height": 3.0,
                            "reference": "eje",
                            "bulge": 0.2 if rec.get("curve_mode") == "curva" else 0.0,
                        },
                    )
                ]
            )[0]
            return spec, rec, width

        def paintEvent(self, _event):
            qp = QPainter(self)
            qp.setRenderHint(QPainter.Antialiasing)
            qp.fillRect(self.rect(), QColor(250, 250, 248))
            try:
                spec, rec, width = self.sample()
                pieces = OP.carpentry_parts(spec, rec, 0.0) + PT.piezas(spec, rec, 0.0)
                for elemento in OP.SF.presentes(rec):
                    pieces += [p.get("unrolled", p) for p in OP.SF.piezas(spec, rec, 0.0, elemento)]
                if OP.DB.tiene(rec):
                    pieces += OP.carpentry_parts(spec, OP.DB.segunda(rec), 0.0)
                _papeles_carpinteria(pieces)
                plan = OP.plan_symbol(spec, rec)
                self.error = ""
            except ERRORES_ORDEN as exc:  # the sheet keeps working
                self.error = str(exc)
                qp.drawText(
                    self.rect(), Qt.AlignCenter | Qt.TextWordWrap, "Sin vista previa: " + self.error
                )
                return
            W, H = self.width(), self.height()
            z1 = float(rec["sill"]) + float(rec["height"])
            top = max(z1 + (0.6 if PT.tipo(rec) != "ninguna" else 0.2), 2.4)
            span = width + 2 * float(rec["offset"])
            # One metric scale for both views; each has a reserved vertical band.
            import math

            points = [(0, spec.lo), (span, spec.hi)]
            points += spec.run(spec.lo, spec.point(0, spec.lo), spec.point(span, spec.lo))
            points += spec.run(spec.hi, spec.point(0, spec.hi), spec.point(span, spec.hi))
            for item in plan:
                if item[0] == "line":
                    points.extend(item[1:3])
                elif item[0] == "poly":
                    points.extend(item[1])
                elif item[0] == "arc":
                    c, radius, a0, a1 = item[1:5]
                    sweep = (a1 - a0) % 360
                    points.extend(
                        (
                            c[0] + radius * math.cos(math.radians(a0 + sweep * i / 72)),
                            c[1] + radius * math.sin(math.radians(a0 + sweep * i / 72)),
                        )
                        for i in range(73)
                    )
            xmin, xmax = min(p[0] for p in points), max(p[0] for p in points)
            ymin, ymax = min(p[1] for p in points), max(p[1] for p in points)
            from .escala_dibujo import escala as _escala

            k = _escala(W - 24, H - 112, max(span, xmax - xmin), max(0.01, top + ymax - ymin))
            if k is None:
                return
            ox = (W - (xmax - xmin) * k) / 2 - xmin * k
            elev_h = 42 + top * k
            plan_top = elev_h + 4
            kp = k
            px = ox
            py = plan_top + 22 + ymax * k
            self.metrics = {
                "elevation_scale": k,
                "plan_scale": kp,
                "elevation_bottom": elev_h - 18,
                "plan_top": plan_top + 22,
                "plan_bottom": py - ymin * k,
                "footer_top": H - 38,
            }

            def E(s_, z):
                if rec["side"] < 0:
                    s_ = span - s_
                return QPointF(ox + s_ * k, elev_h - 18 - z * k)

            # the wall in elevation, with its hole
            wall = QPolygonF([E(0, 0), E(span, 0), E(span, top), E(0, top)])
            qp.setPen(QPen(QColor(150, 150, 150), 1))
            qp.setBrush(QBrush(QColor(226, 223, 216)))
            qp.drawPolygon(wall)
            s0, s1 = float(rec["offset"]), float(rec["offset"]) + width
            z0 = float(rec["sill"])
            qp.setBrush(QBrush(QColor(250, 250, 248)))
            qp.drawPolygon(QPolygonF([E(s0, z0), E(s1, z0), E(s1, z1), E(s0, z1)]))
            # its pieces, seen from the face it opens to
            order = {papel: indice for indice, (papel, _nombre) in enumerate(PREVIEW_PARTS)}
            for part in sorted(pieces, key=lambda p: order[p["role"]]):
                part = part.get("unrolled", part)
                c = QColor(*_material_color(part["material"], part["role"]))
                if part["role"] == "glass":
                    c.setAlpha(170)
                qp.setBrush(QBrush(c))
                qp.setPen(QPen(QColor(70, 60, 50), 0.8))
                if "prism" in part:
                    outline, holes, *_ = part["prism"]
                    path = QPolygonF([E(*v) for v in outline])
                    from PySide6.QtGui import QPainterPath

                    pp = QPainterPath()
                    pp.addPolygon(path)
                    pp.closeSubpath()
                    for h in holes:
                        hp = QPainterPath()
                        hp.addPolygon(QPolygonF([E(*v) for v in h]))
                        hp.closeSubpath()
                        pp = pp.subtracted(hp)
                    qp.drawPath(pp)
                else:
                    a, b, _p, _q, lo, hi = part["box"]
                    qp.drawPolygon(QPolygonF([E(a, lo), E(b, lo), E(b, hi), E(a, hi)]))
                    for z in part.get("rayado", ()):
                        qp.drawLine(E(a, z), E(b, z))
            # La ficha reutiliza el símbolo puro que podrán usar los alzados de memoria.
            qp.setPen(QPen(QColor(90, 90, 90), 0.8, Qt.DashLine))
            for trazo in OP.simbolos_apertura_alzado(rec):
                qp.drawPolyline(QPolygonF([E(*punto) for punto in trazo]))
            # sizes
            qp.setPen(QPen(QColor(40, 40, 40)))
            qp.setFont(QFont(qp.font().family(), 8))

            def m(v):
                return f"{v:.3f}".replace(".", ",")

            qp.drawText(QRectF(4, 2, W - 8, 16), Qt.AlignLeft, "Alzado (vista desde el exterior)")
            qp.drawText(
                QRectF(8, H - 36, W - 16, 32),
                Qt.AlignLeft | Qt.TextWordWrap,
                f"Ancho {m(width)} m · Alto {m(z1 - z0)} m · Antepecho {m(z0)} m",
            )

            def Q(p):
                return QPointF(px + p[0] * kp, py - p[1] * kp)

            qp.drawText(QRectF(4, plan_top, W, 14), Qt.AlignLeft, "Planta (como en el dibujo)")
            lo, hi = spec.lo, spec.hi
            qp.setPen(QPen(QColor(90, 90, 90), 1))
            qp.setBrush(QBrush(QColor(226, 223, 216)))
            for a, b in ((0, s0), (s1, span)):
                pts = spec.run(lo, spec.point(a, lo), spec.point(b, lo)) + spec.run(
                    hi, spec.point(b, hi), spec.point(a, hi)
                )
                qp.drawPolygon(QPolygonF([Q(point) for point in pts]))
            qp.setBrush(Qt.NoBrush)
            qp.setPen(QPen(QColor(120, 70, 40), 1))
            for item in plan:
                if item[0] == "line":
                    qp.drawLine(Q(item[1]), Q(item[2]))
                elif item[0] == "poly":
                    poly = QPolygonF([Q(p) for p in item[1]])
                    qp.drawPolygon(poly) if item[2] else qp.drawPolyline(poly)
                elif item[0] == "arc":
                    import math

                    c, r, a0, a1 = item[1], item[2], item[3], item[4]
                    steps = 24
                    sweep = (a1 - a0) % 360.0
                    pts = [
                        Q(
                            (
                                c[0] + r * math.cos(math.radians(a0 + sweep * t / steps)),
                                c[1] + r * math.sin(math.radians(a0 + sweep * t / steps)),
                            )
                        )
                        for t in range(steps + 1)
                    ]
                    qp.drawPolyline(QPolygonF(pts))
            qp.end()

    return Preview()
