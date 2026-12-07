# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: utilidades geométricas y capas deshacibles de las herramientas heredadas.
import math

from .compat import require_document

# ---------------------------------------------------------------------------
# Capas estándar
# ---------------------------------------------------------------------------

LAYERS = {
    "ARQ-MUROS": {"color": 8, "linetype": "Continuous"},
    "ARQ-PARTICIONES": {"color": 8, "linetype": "Continuous"},
    "ARQ-MEDIANERAS": {"color": 8, "linetype": "Continuous"},
    "ARQ-SOTANO": {"color": 8, "linetype": "Continuous"},
    "ARQ-DEFENSAS": {"color": 8, "linetype": "Continuous"},
    "ARQ-PARTICIONES-VIRTUALES": {"color": 8, "linetype": "DASHED"},
    "ARQ-PILARES": {"color": 4, "linetype": "Continuous"},
    "ARQ-PUERTAS": {"color": 3, "linetype": "Continuous"},
    "ARQ-VENTANAS": {"color": 5, "linetype": "Continuous"},
    "ARQ-ARMARIOS": {"color": 6, "linetype": "Continuous"},
    "ARQ-ESCALERAS": {"color": 1, "linetype": "Continuous"},
    "ARQ-CAMARAS": {"color": 2, "linetype": "DASHED"},
    "ARQ-AREAS": {"color": 1, "linetype": "Continuous"},
    "ARQ-COTAS": {"color": 2, "linetype": "Continuous"},
    "ARQ-TEXTOS": {"color": 7, "linetype": "Continuous"},
    "ARQ-MOBILIARIO": {"color": 6, "linetype": "Continuous"},
    "ARQ-TRAMAS": {"color": 8, "linetype": "Continuous"},
    "ARQ-MEMORIA": {"color": 7, "linetype": "Continuous"},
    "ARQ-CURVAS3D": {"color": 2, "linetype": "Continuous"},
    "ARQ-COORD": {"color": 3, "linetype": "Continuous"},  # vértices / coordenadas
}

LAYER_ALIASES = {
    "ARQ-PILARES": "ARQ-PILARES",
}


def _layer_name(name: str) -> str:
    return LAYER_ALIASES.get(name.upper(), name)


def _ensure_layers(ctx):
    """Crear capas mediante comandos deshacibles del núcleo vigente."""
    from core.layers import NewLayerCommand

    doc = require_document(ctx)
    from .wall_categories import LAYERS as CAPAS_MURO
    from .wall_categories import LEGACY_LAYERS

    anteriores = {CAPAS_MURO[c]: vieja for c, vieja in LEGACY_LAYERS.items()}
    pendientes = []
    for name, props in LAYERS.items():
        # un dibujo sin migrar conserva ARQ-TABIQUES: no se le crea la nueva
        anterior = anteriores.get(name)
        if name not in doc.doc.layers and (
            anterior is None or anterior not in doc.doc.layers
        ):
            pendientes.append(NewLayerCommand(name, color=props["color"]))
    if pendientes:
        # Una sola entrada del historial para todas las capas que faltan.
        from .transactions import SafeArchitecturalCommand
        ctx.execute(SafeArchitecturalCommand("ARQ capas", pendientes))


def _set_layer(ctx, name: str):
    """Asegurar la capa sin modificar la capa de trabajo del usuario."""
    name = _layer_name(name)
    _ensure_layers(ctx)
    if name == "ARQ-HIPERVINCULOS":
        doc = require_document(ctx)
        if name not in doc.doc.layers:
            from core.layers import NewLayerCommand

            ctx.execute(NewLayerCommand(name, color=6))
    return name


def _execute_entity(ctx, command, layer):
    # AddEntityCommand del núcleo permite una capa de destino explícita.
    if layer:
        command.layer = _set_layer(ctx, layer)
    ctx.execute(command)


# ---------------------------------------------------------------------------
# Helpers geométricos
# ---------------------------------------------------------------------------


def _dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def _mid(a, b):
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def _unit(a, b):
    d = _dist(a, b)
    if d < 1e-12:
        return (1.0, 0.0)
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def _perp(u):
    return (-u[1], u[0])


def _offset_point(p, u, dist):
    return (p[0] + u[0] * dist, p[1] + u[1] * dist)


def _angle(a, b):
    return math.atan2(b[1] - a[1], b[0] - a[0])


def _rotate(p, origin, ang):
    cos_a, sin_a = math.cos(ang), math.sin(ang)
    dx, dy = p[0] - origin[0], p[1] - origin[1]
    return (origin[0] + dx * cos_a - dy * sin_a, origin[1] + dx * sin_a + dy * cos_a)


def _poly_area(pts):
    n = len(pts)
    if n < 3:
        return 0.0
    a = 0.0
    for i in range(n):
        j = (i + 1) % n
        a += pts[i][0] * pts[j][1]
        a -= pts[j][0] * pts[i][1]
    return abs(a) / 2.0


def _centroid(pts):
    if not pts:
        return (0.0, 0.0)
    sx = sum(p[0] for p in pts)
    sy = sum(p[1] for p in pts)
    n = len(pts)
    return (sx / n, sy / n)


def _add_line(ctx, p1, p2, layer=None):
    from core import actions

    _execute_entity(ctx, actions.add_line(p1, p2), layer)


def _add_circle(ctx, center, radius, layer=None):
    from core import actions

    _execute_entity(ctx, actions.add_circle(center, radius), layer)


def _add_text(ctx, pos, text, height=0.25, layer=None):
    from core import actions

    _execute_entity(ctx, actions.add_text(pos, str(text), height), layer)


def _add_rect(ctx, p1, p2, layer=None):
    x1, y1 = p1
    x2, y2 = p2
    _add_line(ctx, (x1, y1), (x2, y1), layer)
    _add_line(ctx, (x2, y1), (x2, y2), layer)
    _add_line(ctx, (x2, y2), (x1, y2), layer)
    _add_line(ctx, (x1, y2), (x1, y1), layer)


def _add_arc_approx(ctx, center, radius, start_ang, end_ang, layer=None, segments=12):
    da = (end_ang - start_ang) / segments
    pts = []
    for i in range(segments + 1):
        a = start_ang + i * da
        pts.append((center[0] + radius * math.cos(a), center[1] + radius * math.sin(a)))
    for a, b in zip(pts[:-1], pts[1:]):
        _add_line(ctx, a, b, layer)


# ---------------------------------------------------------------------------
# Puente para la API Tool de IngeCAD vigente (start/on_option/on_point).
# No modifica ni sustituye las herramientas nativas del programa.
# ---------------------------------------------------------------------------
