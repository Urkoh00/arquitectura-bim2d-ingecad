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
    "ARQ-ASCENSORES": {"color": 1, "linetype": "Continuous"},
    "ARQ-SANEAMIENTO": {"color": 30, "linetype": "Continuous"},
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


def nombre_capa(name: str) -> str:
    """Nombre capa; comparte la implementación usada por las órdenes."""
    return LAYER_ALIASES.get(name.upper(), name)

# Alias interno conservado para los módulos que aún usan este nombre.
_layer_name = nombre_capa


def asegurar_capas(ctx):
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

# Alias interno conservado para los módulos que aún usan este nombre.
_ensure_layers = asegurar_capas


def establecer_capa(ctx, name: str):
    """Asegurar la capa sin modificar la capa de trabajo del usuario."""
    name = _layer_name(name)
    _ensure_layers(ctx)
    return name

# Alias interno conservado para los módulos que aún usan este nombre.
_set_layer = establecer_capa


def ejecutar_entidad(ctx, command, layer):
    # AddEntityCommand del núcleo permite una capa de destino explícita.
    """Ejecutar entidad; comparte la implementación usada por las órdenes."""
    if layer:
        command.layer = _set_layer(ctx, layer)
    ctx.execute(command)

# Alias interno conservado para los módulos que aún usan este nombre.
_execute_entity = ejecutar_entidad


# ---------------------------------------------------------------------------
# Helpers geométricos
# ---------------------------------------------------------------------------


def distancia(a, b):
    """Distancia; comparte la implementación usada por las órdenes."""
    return math.hypot(b[0] - a[0], b[1] - a[1])

# Alias interno conservado para los módulos que aún usan este nombre.
_dist = distancia


def punto_medio(a, b):
    """Punto medio; comparte la implementación usada por las órdenes."""
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)

# Alias interno conservado para los módulos que aún usan este nombre.
_mid = punto_medio


def vector_unitario(a, b):
    """Vector unitario; comparte la implementación usada por las órdenes."""
    d = _dist(a, b)
    if d < 1e-12:
        return (1.0, 0.0)
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)

# Alias interno conservado para los módulos que aún usan este nombre.
_unit = vector_unitario


def vector_perpendicular(u):
    """Vector perpendicular; comparte la implementación usada por las órdenes."""
    return (-u[1], u[0])

# Alias interno conservado para los módulos que aún usan este nombre.
_perp = vector_perpendicular


def punto_desplazado(p, u, dist):
    """Punto desplazado; comparte la implementación usada por las órdenes."""
    return (p[0] + u[0] * dist, p[1] + u[1] * dist)

# Alias interno conservado para los módulos que aún usan este nombre.
_offset_point = punto_desplazado


def angulo(a, b):
    """Angulo; comparte la implementación usada por las órdenes."""
    return math.atan2(b[1] - a[1], b[0] - a[0])

# Alias interno conservado para los módulos que aún usan este nombre.
_angle = angulo


def girar_punto(p, origin, ang):
    """Girar punto; comparte la implementación usada por las órdenes."""
    cos_a, sin_a = math.cos(ang), math.sin(ang)
    dx, dy = p[0] - origin[0], p[1] - origin[1]
    return (origin[0] + dx * cos_a - dy * sin_a, origin[1] + dx * sin_a + dy * cos_a)

# Alias interno conservado para los módulos que aún usan este nombre.
_rotate = girar_punto


def centroide(pts):
    """Centroide; comparte la implementación usada por las órdenes."""
    if not pts:
        return (0.0, 0.0)
    sx = sum(p[0] for p in pts)
    sy = sum(p[1] for p in pts)
    n = len(pts)
    return (sx / n, sy / n)

# Alias interno conservado para los módulos que aún usan este nombre.
_centroid = centroide


def anadir_linea(ctx, p1, p2, layer=None):
    """Anadir linea; comparte la implementación usada por las órdenes."""
    from core import actions

    _execute_entity(ctx, actions.add_line(p1, p2), layer)

# Alias interno conservado para los módulos que aún usan este nombre.
_add_line = anadir_linea


def anadir_circulo(ctx, center, radius, layer=None):
    """Anadir circulo; comparte la implementación usada por las órdenes."""
    from core import actions

    _execute_entity(ctx, actions.add_circle(center, radius), layer)

# Alias interno conservado para los módulos que aún usan este nombre.
_add_circle = anadir_circulo


def anadir_texto(ctx, pos, text, height=0.25, layer=None):
    """Anadir texto; comparte la implementación usada por las órdenes."""
    from core import actions

    _execute_entity(ctx, actions.add_text(pos, str(text), height), layer)

# Alias interno conservado para los módulos que aún usan este nombre.
_add_text = anadir_texto


def anadir_rectangulo(ctx, p1, p2, layer=None):
    """Anadir rectangulo; comparte la implementación usada por las órdenes."""
    x1, y1 = p1
    x2, y2 = p2
    _add_line(ctx, (x1, y1), (x2, y1), layer)
    _add_line(ctx, (x2, y1), (x2, y2), layer)
    _add_line(ctx, (x2, y2), (x1, y2), layer)
    _add_line(ctx, (x1, y2), (x1, y1), layer)

# Alias interno conservado para los módulos que aún usan este nombre.
_add_rect = anadir_rectangulo


def anadir_arco_aproximado(ctx, center, radius, start_ang, end_ang, layer=None, segments=12):
    """Anadir arco aproximado; comparte la implementación usada por las órdenes."""
    da = (end_ang - start_ang) / segments
    pts = []
    for i in range(segments + 1):
        a = start_ang + i * da
        pts.append((center[0] + radius * math.cos(a), center[1] + radius * math.sin(a)))
    for a, b in zip(pts[:-1], pts[1:]):
        _add_line(ctx, a, b, layer)

# Alias interno conservado para los módulos que aún usan este nombre.
_add_arc_approx = anadir_arco_aproximado


# ---------------------------------------------------------------------------
# Puente para la API Tool de IngeCAD vigente (start/on_option/on_point).
# No modifica ni sustituye las herramientas nativas del programa.
# ---------------------------------------------------------------------------
