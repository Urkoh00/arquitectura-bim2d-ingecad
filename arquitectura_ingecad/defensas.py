# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: defensas (barandilla, balaustrada, de vidrio, antepecho) y vallados de malla; albardilla del antepecho.
"""Defensas: barandillas, balaustradas y antepechos (petos), y vallados.

QUÉ ES
    Una defensa es un elemento vertical de protección colocado a lo largo de
    una línea: el borde de una terraza, de un balcón o de un hueco de
    escalera. No es un muro de cerramiento, pero se dibuja y se comporta como
    uno: tiene espesor, altura y nivel, forma encuentros con los muros y
    cierra recintos (una terraza queda limitada por su barandilla).

CÓMO ESTÁ HECHA
    No hay un elemento nuevo en el dibujo: una defensa es un MURO con la
    categoría «defensa» (véase wall_categories.py). Así reutiliza sin copiar
    nada el motor de encuentros, la edición, los niveles, el Deshacer y la
    exportación de los muros. Este módulo solo añade lo que la distingue:

    - su tipo (barandilla, balaustrada o antepecho) y sus valores por defecto;
    - la comprobación de sus datos (no admite huecos; porcentaje de huecos);
    - su clase IFC (IfcRailing, o IfcWall PARAPET si es un antepecho macizo);
    - su volumen en 3D: un antepecho es macizo; una barandilla se construye
      con pasamanos y montantes DENTRO de la misma huella que se ve en planta,
      de modo que la planta y el 3D proceden de la misma definición;
    - el aviso del DB-SUA 1 (altura mínima de las barreras de protección).

DATOS DEL REGISTRO (además de los de un muro)
    wall_category = 'defensa'
    defense_type  = 'barandilla' | 'balaustrada' | 'vidrio' | 'listones' | 'antepecho' | 'malla'
    void_ratio    = proporción de huecos del alzado, de 0 (macizo) a 0,95
    coping        = albardilla del antepecho: 'ninguna' | 'plana' | 'izquierda' | 'derecha'
                    (hacia dónde vierte, mirando en el sentido de dibujo)
    coping_overhang = vuelo de la albardilla a cada lado del antepecho (m, COPING_OVERHANG)

    La barandilla de vidrio es un vidrio continuo bajo el pasamanos; el vallado
    de malla (simple torsión) son postes cada PASO_POSTES con la malla entre
    ellos. La albardilla es un IfcCovering COPING propio sobre el antepecho, con
    la huella del antepecho: plana o con caída hacia una de sus caras.

QUIÉN LO USA
    wall_tools.DefensaTool (orden DEFENSA), architectural_v10 (crear y editar),
    architectural.validate_wall (comprobación) y exchange.build (exportación).
"""
from __future__ import annotations

import math

# --- Vocabulario --------------------------------------------------------------------
# tipo -> (nombre visible, clase IFC, PredefinedType, espesor, proporción de huecos)
TYPES = {
    "barandilla":  ("Barandilla",            "IfcRailing", "GUARDRAIL",  0.05, 0.85),
    "balaustrada": ("Balaustrada",           "IfcRailing", "BALUSTRADE", 0.15, 0.50),
    "vidrio":      ("Barandilla de vidrio",  "IfcRailing", "GUARDRAIL",  0.05, 0.00),
    "listones":    ("Barandilla de listones", "IfcRailing", "BALUSTRADE", 0.04, 0.55),
    "antepecho":   ("Antepecho (peto macizo)", "IfcWall",  "PARAPET",    0.15, 0.00),
    "malla":       ("Vallado de malla",      "IfcRailing", "USERDEFINED", 0.05, 0.90),
}
#: ObjectType de los tipos USERDEFINED
OBJECT_TYPES = {"malla": "Vallado de malla de simple torsión"}
#: altura con que empieza cada tipo, si no es DEFAULT_HEIGHT
HEIGHTS = {"malla": 2.00}
#: tipos con la proporción de huecos fija (no se elige con la opción Huecos)
FIXED_VOIDS = ("antepecho", "vidrio")
GLASS = 0.02                   # m: espesor del vidrio de la barandilla de vidrio
MESH = 0.004                   # m: espesor con que se representa la malla
POST_SPACING = 2.50            # m: entre ejes de los postes del vallado
COPINGS = {"ninguna": "Sin albardilla", "plana": "Albardilla plana",
           "izquierda": "Albardilla con caída a la izquierda", "derecha": "Albardilla con caída a la derecha"}
COPING_THICKNESS = (0.03, 0.05)  # m: canto en el lado bajo y en el alto (plana: el alto)
COPING_OVERHANG = 0.03         # m: vuelo de la albardilla a cada lado, por defecto
MAX_OVERHANG = 0.20
SLAT = 0.08                    # m: ancho de un listón (a lo largo de la barandilla)
DEFAULT_TYPE = "barandilla"
DEFAULT_HEIGHT = 1.10          # m: la altura que exige el DB-SUA 1 con desniveles > 6 m
MAX_VOID = 0.95

# Dimensiones de la barandilla en 3D (m). Son una representación: lo que se
# mide y se exporta es la huella, la altura y la proporción de huecos.
RAIL_HEIGHT = 0.05             # canto del pasamanos
POST_MIN_GAP = 0.01            # luz mínima entre montantes
FIT_TOL = 1e-6                 # m: holgura al comprobar que un montante cabe en la huella


def defense_type(record):
    """El tipo de una defensa ('barandilla' si el registro no lo dice)."""
    value = record.get("defense_type") or DEFAULT_TYPE
    if value not in TYPES:
        raise ValueError(f"Tipo de defensa no válido: {value!r}")
    return value


def void_ratio(record):
    """Proporción de huecos (0 = macizo). Un antepecho es siempre macizo."""
    kind = defense_type(record)
    if kind in FIXED_VOIDS:
        return 0.0
    value = record.get("void_ratio")
    if value is None:
        value = TYPES[kind][4]
    else:
        try:
            value = float(value)
        except (TypeError, ValueError):
            # un dato que no es un número (texto o lista) llega como
            # ValueError, el error que esperan las órdenes que lo validan
            raise ValueError(f"Proporción de huecos de la defensa no numérica: {value!r}") from None
    if not (math.isfinite(value) and 0.0 <= value <= MAX_VOID):
        raise ValueError(f"Proporción de huecos de la defensa fuera de 0–{MAX_VOID:g}: {value}")
    return value


def defaults(kind=DEFAULT_TYPE):
    """Espesor, altura y proporción de huecos con que empieza la orden DEFENSA."""
    _name, _cls, _pre, thickness, voids = TYPES[kind]
    return {"thickness": thickness, "height": HEIGHTS.get(kind, DEFAULT_HEIGHT), "void_ratio": voids}


def coping(record):
    """Albardilla del antepecho ('ninguna' si no la tiene o no es un antepecho)."""
    value = record.get("coping") or "ninguna"
    if value not in COPINGS:
        raise ValueError(f"Albardilla no válida: {value!r}")
    if value != "ninguna" and defense_type(record) != "antepecho":
        raise ValueError("Solo un antepecho lleva albardilla")
    return value


def overhang(record):
    """Vuelo de la albardilla a cada lado del antepecho (m)."""
    value = record.get("coping_overhang")
    value = COPING_OVERHANG if value is None else float(value)
    if not (math.isfinite(value) and 0.0 <= value <= MAX_OVERHANG):
        raise ValueError(f"Vuelo de la albardilla entre 0 y {MAX_OVERHANG:g} m".replace(".", ","))
    return value


def built(record):
    """La defensa se construye con piezas (no es un macizo de su huella)."""
    kind = defense_type(record)
    return kind in ("vidrio", "malla") or (kind != "antepecho" and void_ratio(record) > 0)


def is_defense(record):
    return record.get("wall_category") == "defensa"


# --- Comprobación ----------------------------------------------------------------------
def validate(record):
    """Lo que un muro normal admite y una defensa no. Lanza ValueError."""
    if not is_defense(record):
        return
    defense_type(record)
    void_ratio(record)
    coping(record)
    overhang(record)
    if record.get("openings"):
        raise ValueError("Una defensa no admite puertas, ventanas ni huecos")


def sua_warning(height, kind=DEFAULT_TYPE):
    """Aviso del DB-SUA 1, apartado 3.2.1, o '' si la altura lo cumple siempre.

    Las barreras de protección miden al menos 0,90 m si la diferencia de cota
    que protegen no supera 6 m, y 1,10 m en los demás casos. El plugin no
    conoce el desnivel que hay detrás de la defensa, así que solo avisa."""
    if kind == "malla":
        return ""                  # un vallado de parcela no es una barrera de protección
    h = float(height)
    if h < 0.90 - 1e-9:
        return (f"DB-SUA 1: una barrera de protección mide al menos 0,90 m "
                f"(1,10 m si el desnivel supera 6 m); esta mide {h:.2f} m".replace(".", ","))
    if h < 1.10 - 1e-9:
        return "DB-SUA 1: 0,90 m basta solo si el desnivel no supera 6 m; si lo supera, 1,10 m"
    return ""


def _franja(pc, spec, mid, ancho):
    """La parte de la pieza convexa ``pc`` a menos de ``ancho/2`` del centro del espesor."""
    from .geom import polygon as P

    abajo = spec.point(0.0, mid - ancho / 2)
    arriba = spec.point(0.0, mid + ancho / 2)
    franja = P.clip_halfplane(pc, abajo, spec.u)
    return P.clip_halfplane(franja, arriba, (-spec.u[0], -spec.u[1])) if franja else []


def _con_vuelo(anillo, spec, vuelo):
    """El contorno de la huella con sus caras largas ``vuelo`` m hacia fuera.

    Cada vértice de una cara se desliza por el otro lado que llega a él (el
    extremo, el inglete o el encuentro) hasta la paralela a ``vuelo``: en una
    esquina en inglete las dos albardillas se encuentran en el mismo punto."""
    if vuelo <= 0 or spec.curved:
        return anillo
    tol = 1e-6
    salida = []
    for i, p in enumerate(anillo):
        off = spec.local(p)[1]
        lado = 1.0 if abs(off - spec.hi) <= tol else (-1.0 if abs(off - spec.lo) <= tol else 0.0)
        if not lado:
            salida.append(p)
            continue
        vecinos = [anillo[i - 1], anillo[(i + 1) % len(anillo)]]
        otros = [q for q in vecinos if abs(spec.local(q)[1] - off) > tol]
        if not otros:
            salida.append(p)
            continue
        q = otros[0]
        d = (p[0] - q[0], p[1] - q[1])
        avance = d[0] * spec.n[0] + d[1] * spec.n[1]          # cuánto cambia el desfase por unidad
        if abs(avance) <= tol:
            salida.append(p)
            continue
        t = lado * vuelo / avance
        salida.append((p[0] + d[0] * t, p[1] + d[1] * t))
    return salida


def coping_solid(loops, spec, top, kind, vuelo=0.0):
    """Caras y volumen de la albardilla: un prisma sobre la huella del antepecho
    (``loops`` = [(contorno, huecos)]) con ``vuelo`` a cada lado, desde ``top``;
    plana, de COPING_THICKNESS[1], o con su cara superior inclinada a lo ancho,
    del canto alto al bajo hacia el lado al que vierte."""
    from .geom import polygon as P
    from .geom.solids import face_volume

    bajo, alto = COPING_THICKNESS
    ancho = spec.hi - spec.lo

    def z(p):
        if kind == "plana" or ancho <= 0:
            return top + alto
        _s, off = spec.local(p)
        t = (off - spec.lo) / ancho          # 0 en la cara derecha, 1 en la izquierda; sigue en el vuelo
        # «izquierda»: vierte hacia la izquierda, que queda baja
        return top + (alto + (bajo - alto) * t if kind == "izquierda" else bajo + (alto - bajo) * t)

    caras = []
    for contorno, huecos in loops:
        for anillo, es_hueco in [(contorno, False)] + [(h, True) for h in huecos]:
            anillo = [tuple(p[:2]) for p in anillo]
            if not es_hueco:
                anillo = _con_vuelo(anillo, spec, vuelo)
            if (P.area(anillo) > 0) == es_hueco:
                anillo = anillo[::-1]                   # exterior antihorario, huecos horarios
            if not es_hueco:
                caras.append(([(*p, top) for p in anillo[::-1]], []))
                caras.append(([(*p, z(p)) for p in anillo], []))
            else:
                caras[-2][1].append([(*p, top) for p in anillo[::-1]])
                caras[-1][1].append([(*p, z(p)) for p in anillo])
            for a, b in zip(anillo, anillo[1:] + anillo[:1]):
                caras.append(([(*a, top), (*b, top), (*b, z(b)), (*a, z(a))], []))
    volumen = face_volume(caras)
    if volumen < 0:
        caras = [(c[::-1], [h[::-1] for h in hs]) for c, hs in caras]
        volumen = -volumen
    return caras, volumen


# --- Exportación (IFC) ---------------------------------------------------------------
def ifc(record):
    """(clase IFC, PredefinedType) de la defensa."""
    _name, cls, predefined, _t, _v = TYPES[defense_type(record)]
    return cls, predefined


def psets(record, is_external):
    """Juegos de propiedades propios de la defensa."""
    kind = defense_type(record)
    cls, _pre = ifc(record)
    common = "Pset_RailingCommon" if cls == "IfcRailing" else "Pset_WallCommon"
    propias = {"Tipo": TYPES[kind][0], "PorcentajeHuecos": round(void_ratio(record) * 100, 1)}
    if kind == "antepecho":
        propias["Albardilla"] = COPINGS[coping(record)]
    return {
        common: {"Height": float(record["height"]), "IsExternal": bool(is_external)},
        "ARQ_Defensa": propias,
    }


def object_type(record):
    """ObjectType IFC de un tipo USERDEFINED, o None."""
    return OBJECT_TYPES.get(defense_type(record))


# --- Volumen en 3D -----------------------------------------------------------------
def _inside_convex(pt, poly, tol=1e-9):
    """``pt`` dentro (o sobre el borde) del polígono convexo antihorario ``poly``."""
    x, y = pt
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) < -tol:
            return False
    return True


def railing_solid(geometry, spec, base, height, voids, kind="barandilla"):
    """Caras y volumen de una barandilla o balaustrada recta.

    ``geometry`` es la huella del muro ya resuelta por el motor de encuentros
    (sus ``pieces``), así que los extremos ya están recortados por los muros
    a los que llega. Dentro de esa huella se levantan:
      - el pasamanos: la huella entera en la franja superior (RAIL_HEIGHT);
      - los montantes: secciones cuadradas del espesor de la defensa, a una
        separación tal que la proporción de huecos del alzado sea ``voids``.
    Un montante solo se coloca si su sección cae entera dentro de la huella;
    el primero y el último, si no caben por un recorte, se deslizan hacia dentro.

    Devuelve (caras, volumen) como geom.solids.prism_solid. Una defensa curva
    o sin montantes que quepan se construye maciza (lo dice el aviso)."""
    from .geom import polygon as P
    from .geom import solids as S

    # Origen local entero (como geom.solids.wall_solid): en UTM los recortes en
    # absolutas dejaban astillas y la defensa girada salía abierta (TAREA 2, C1).
    origen = S.origen_local(geometry["pieces"])
    if origen[0] or origen[1]:
        local = {**geometry, "pieces": [[S.desplazar_punto(q, origen) for q in pc]
                                         for pc in geometry["pieces"]]}
        faces, volume = railing_solid(local, S.especificacion_local(spec, origen), base, height, voids, kind)
        return S.a_absolutas(faces, origen), volume

    t = spec.thickness
    mid = (spec.lo + spec.hi) / 2.0
    pieces = [P.ccw(list(pc)) for pc in geometry["pieces"]]
    if kind == "malla":
        rail, post_h = 0.0, height              # sin pasamanos: postes de toda la altura
    else:
        rail = min(RAIL_HEIGHT, height / 4.0)
        post_h = height - rail
    # Todo se reúne en celdas (polígono convexo, (z0, z1)) y geom.solids
    # calcula el contorno cerrado de su unión: el pasamanos y un montante que
    # se tocan forman un único sólido, sin caras ni aristas repetidas.
    # El pasamanos sigue la huella exacta, con sus encuentros:
    cells = [(pc, (base + post_h, base + height)) for pc in pieces] if rail > 0 else []
    if kind == "vidrio":
        # un vidrio continuo bajo el pasamanos, centrado en el espesor
        for pc in pieces:
            franja = _franja(pc, spec, mid, min(GLASS, t))
            if franja:
                cells.append((franja, (base, base + post_h)))
        cells = S.soldar_celdas(cells)
        return S.boundary(cells), math.fsum(P.area(poly) * (z1 - z0) for poly, (z0, z1) in cells)
    # montantes: separación entre ejes s con  ancho / s = 1 - voids  (alzado);
    # los postes del vallado, cada POST_SPACING; los listones, de SLAT de ancho
    solid_share = max(1.0 - voids, 1e-6)
    w = SLAT if kind == "listones" else t
    spacing = POST_SPACING if kind == "malla" else max(w / solid_share, w + POST_MIN_GAP)
    # 1 − 0,80 vale 0,19999… en coma flotante: sin la tolerancia relativa, 2 m
    # entre una separación de 0,25000…1 m daban 7,999… tramos y 8 montantes en
    # vez de 9. Una micra de tolerancia, no redondeo: en UTM la longitud varía 1e-9 m.
    count = max(int(math.floor((spec.length + S.SNAP) / spacing)) + 1, 2)
    if kind == "malla":
        count = max(int(math.ceil(spec.length / spacing - 1e-9)) + 1, 2)
    step = spec.length / (count - 1)

    def square(s):
        return [spec.point(s - w / 2, mid - t / 2), spec.point(s + w / 2, mid - t / 2),
                spec.point(s + w / 2, mid + t / 2), spec.point(s - w / 2, mid + t / 2)]

    def fits(s):
        # la sección entera, no solo su centro: cada esquina (retranqueada
        # FIT_TOL, porque el montante ocupa todo el espesor y sus esquinas
        # caen sobre las caras) dentro de alguna pieza de la huella
        e, f = w / 2 - FIT_TOL, t / 2 - FIT_TOL
        corners = [spec.point(s + a * e, mid + b * f) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return all(any(_inside_convex(c, pc) for pc in pieces) for c in corners)

    for k in range(count):
        s = min(max(k * step, w / 2.0), spec.length - w / 2.0)
        if not fits(s):
            # un extremo recortado por un muro (recto o a inglete): el primer
            # y el último montante se deslizan hacia dentro hasta caber, sin
            # pasar de medio paso; los demás que no quepan no se colocan
            if k not in (0, count - 1):
                continue
            hacia = 1.0 if k == 0 else -1.0
            paso = w / 8.0
            s = next((s + hacia * paso * i for i in range(1, int(step / 2 / paso) + 1)
                      if fits(s + hacia * paso * i)), None)
            if s is None:
                continue
        cells.append((P.ccw(square(s)), (base, base + post_h)))
    if kind == "malla":
        # la malla, entre los postes: la franja central menos las secciones de los postes
        postes = [poly for poly, (z0, _z1) in cells]
        for pc in pieces:
            franja = _franja(pc, spec, mid, min(MESH, t))
            trozos = [franja] if franja else []
            for poste in postes:
                trozos = P.subtract(trozos, poste)
            cells += [(P.ccw(tr), (base, base + height)) for tr in trozos if P.area(tr) > 1e-12]
    cells = S.soldar_celdas(cells)
    faces = S.boundary(cells)
    volume = math.fsum(P.area(poly) * (z1 - z0) for poly, (z0, z1) in cells)
    return faces, volume
