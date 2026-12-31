# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: guías de construcción por grupos: rectas infinitas y círculos en capas que no se imprimen.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Guías de construcción.

Una guía es una recta infinita (XLINE de IngeCAD) o un círculo (CIRCLE) en una capa
que no se imprime.
Cada grupo tiene su capa (``ARQ-GUIA-GENERAL``, ``ARQ-GUIA-ESTRUCTURA``…), así se
ven, se ocultan o se borran por grupos sin tocar el resto del dibujo. Las guías no
llevan datos BIM: no se exportan, no se miden y no entran en las vistas.

Aquí está la geometría (funciones puras) y las órdenes con Deshacer, que reutilizan
las de IngeCAD: ``add_xline``, ``NewLayerCommand``, ``LayerPropertyCommand`` y
``EraseCommand``, reunidas en un único paso de Deshacer por orden.
"""
from __future__ import annotations

import math

from core.actions import EraseCommand, add_circle, add_xline
from core.commands import CompositeCommand
from core.layers import LayerPropertyCommand, NewLayerCommand

from .capas_dxf import capa as capa_dxf

#: Grupo → (capa, color ACI). El color distingue los grupos en pantalla.
GRUPOS = {
    "General": ("ARQ-GUIA-GENERAL", 4),
    "Estructura": ("ARQ-GUIA-ESTRUCTURA", 1),
    "Distribución": ("ARQ-GUIA-DISTRIBUCION", 3),
    "Fachadas": ("ARQ-GUIA-FACHADAS", 5),
    "Replanteo": ("ARQ-GUIA-REPLANTEO", 6),
}
PREFIJO = "ARQ-GUIA-"
#: Tipos de entidad que son guías dentro de sus capas.
TIPOS = ("XLINE", "CIRCLE")
#: Por debajo de esta distancia dos puntos no definen dirección.
MINIMO = 1e-9


def grupo_de_texto(texto):
    """El grupo que nombra ``texto`` (entero, sin tildes o por sus primeras letras); None si ninguno."""
    clave = _llano(texto)
    if not clave:
        return None
    candidatos = [g for g in GRUPOS if _llano(g).startswith(clave)]
    return candidatos[0] if len(candidatos) == 1 else None


def _llano(texto):
    return str(texto).strip().casefold().translate(str.maketrans("áéíóú", "aeiou"))


def capa(grupo):
    return GRUPOS[grupo][0]


def es_guia(entidad):
    return entidad.dxftype() in TIPOS and str(entidad.dxf.layer).upper().startswith(PREFIJO)


# --- geometría: cada guía es (punto, ángulo en grados) --------------------------------------

def angulo(p, q):
    """Dirección de p a q, en grados; ValueError si los puntos coinciden."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    if math.hypot(dx, dy) <= MINIMO:
        raise ValueError("los dos puntos coinciden")
    return math.degrees(math.atan2(dy, dx))


def por_dos_puntos(p, q):
    return (_punto(p), angulo(p, q))


def de_pendiente(porcentaje):
    """Ángulo, en grados, de una pendiente en tanto por ciento (8 % → 4,57°)."""
    return math.degrees(math.atan(float(porcentaje) / 100.0))


def abertura_de_texto(texto):
    """Ángulo, en grados, de un par de guías simétricas: ``"30"`` son 30°; ``"8%"``, la
    pendiente del 8 %. Ha de quedar entre 0° y 90°, sin llegar a ninguno."""
    limpio = str(texto).strip().replace(",", ".")
    if limpio.endswith("%"):
        valor = de_pendiente(float(limpio[:-1]))
    else:
        valor = float(limpio)
    if not math.isfinite(valor) or not 0.0 < valor < 90.0:
        raise ValueError("el ángulo ha de estar entre 0 y 90° (o una pendiente positiva en %)")
    return valor


def simetricas(grados, abertura, por):
    """Dos guías por ``por``, a ``abertura`` grados a cada lado de la dirección ``grados``."""
    return [(_punto(por), grados + abertura), (_punto(por), grados - abertura)]


def circulo(centro, radio):
    """Círculo de guía (centro, radio); ValueError si el radio no es positivo."""
    radio = float(radio)
    if not math.isfinite(radio) or radio <= MINIMO:
        raise ValueError("el radio ha de ser positivo")
    return (_punto(centro), radio)


def distancias_de_texto(texto):
    """``"3 4 2,5"`` o ``"3;4;2,5"`` → [3.0, 4.0, 2.5]; ValueError si alguna no es positiva."""
    trozos = str(texto).replace(";", " ").split()
    if not trozos:
        raise ValueError("escriba al menos una distancia")
    valores = [float(t.replace(",", ".")) for t in trozos]
    if any(not math.isfinite(v) or v <= 0.0 for v in valores):
        raise ValueError("las distancias han de ser positivas")
    return valores


def paralelas(p, grados, distancias, lado):
    """Guías paralelas a la recta (p, grados), una tras otra a las ``distancias`` dadas
    (acumuladas: 3, 4 → a 3 y a 7), hacia el lado del punto ``lado``."""
    ux, uy = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    nx, ny = -uy, ux
    signo = 1.0 if (lado[0] - p[0]) * nx + (lado[1] - p[1]) * ny >= 0.0 else -1.0
    salida, total = [], 0.0
    for d in distancias:
        total += d
        salida.append(((p[0] + signo * total * nx, p[1] + signo * total * ny), grados))
    return salida


def normal(grados, por):
    """Guía perpendicular a la dirección ``grados`` que pasa por ``por``."""
    return (_punto(por), grados + 90.0)


def dividir(p, q, partes):
    """Guías perpendiculares a pq en los puntos que la dividen en ``partes`` iguales."""
    partes = int(partes)
    if partes < 2:
        raise ValueError("divida en dos partes o más")
    grados = angulo(p, q)
    return [((p[0] + (q[0] - p[0]) * k / partes, p[1] + (q[1] - p[1]) * k / partes), grados + 90.0)
            for k in range(1, partes)]


def de_muro(datos, pick):
    """La guía de la cara (o de la línea de referencia) de un muro recto más próxima a ``pick``."""
    from .geom.junctions import offsets

    if abs(float(datos.get("bulge") or 0.0)) > MINIMO:
        raise ValueError("las guías por elemento siguen muros rectos")
    a, b = _punto(datos["a"]), _punto(datos["b"])
    grados = angulo(a, b)
    nx, ny = -math.sin(math.radians(grados)), math.cos(math.radians(grados))
    lo, hi = offsets(datos["thickness"], datos.get("reference", "eje"))
    lado = (pick[0] - a[0]) * nx + (pick[1] - a[1]) * ny
    desplazamiento = min((lo, 0.0, hi), key=lambda d: abs(lado - d))
    return ((a[0] + desplazamiento * nx, a[1] + desplazamiento * ny), grados)


def de_entidad(entidad, pick):
    """La guía sobre el objeto designado: muro recto (su cara más próxima), línea,
    guía o tramo recto de polilínea. ValueError si no es ninguno."""
    from .architectural import metadata

    datos = (metadata(entidad) or {}) if entidad is not None else {}
    if datos.get("kind") == "wall":
        return de_muro(datos, pick)
    tramo = tramo_de(entidad, pick)
    if tramo is None:
        raise ValueError("designe un muro recto, una línea o un tramo recto de polilínea")
    return por_dos_puntos(*tramo)


def tramo_de(entidad, pick):
    """Los dos puntos del objeto lineal designado (LINE, XLINE, RAY o tramo de polilínea)."""
    if entidad is None:
        return None
    tipo = entidad.dxftype()
    if tipo == "LINE":
        return _punto(entidad.dxf.start), _punto(entidad.dxf.end)
    if tipo in ("XLINE", "RAY"):
        s, u = entidad.dxf.start, entidad.dxf.unit_vector
        return (s.x, s.y), (s.x + u.x, s.y + u.y)
    if tipo == "LWPOLYLINE":
        puntos = [(float(x), float(y), float(b)) for x, y, *_r, b in entidad.get_points("xyseb")]
        if entidad.closed and puntos:
            puntos.append(puntos[0])
        mejor = None
        for (x0, y0, b), (x1, y1, _b) in zip(puntos, puntos[1:]):
            if abs(b) > MINIMO or math.hypot(x1 - x0, y1 - y0) <= MINIMO:
                continue
            d = _distancia_a_tramo(pick, (x0, y0), (x1, y1))
            if mejor is None or d < mejor[0]:
                mejor = (d, ((x0, y0), (x1, y1)))
        return None if mejor is None else mejor[1]
    return None


def _distancia_a_tramo(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _punto(p):
    return (float(p[0]), float(p[1]))


# --- órdenes con Deshacer ---------------------------------------------------------------

def _capa_lista(documento, grupo):
    """Las órdenes que crean la capa del grupo si falta: no se imprime."""
    nombre, color = GRUPOS[grupo]
    if nombre in documento.doc.layers:
        return []
    return [NewLayerCommand(nombre, color=color), LayerPropertyCommand(nombre, "plot", False)]


def _en_capa(punto, grados, nombre_capa):
    """Una guía nueva en la capa de su grupo: ``add_xline`` de IngeCAD con la capa fijada
    (su AddEntityCommand admite ``layer`` en lugar de la capa actual)."""
    orden = add_xline(punto, grados)
    orden.layer = nombre_capa
    return orden


def crear(documento, guias, grupo):
    """Orden (un solo Deshacer) que dibuja ``guias`` [(punto, grados)] en el grupo."""
    if grupo not in GRUPOS:
        raise ValueError(f"grupo de guías desconocido: {grupo}")
    if not guias:
        raise ValueError("no hay guías que dibujar")
    for punto, grados in guias:
        if not all(math.isfinite(v) for v in (*punto, grados)):
            raise ValueError("guía con coordenadas no válidas")
    ordenes = _capa_lista(documento, grupo)
    ordenes += [_en_capa(punto, grados, capa(grupo)) for punto, grados in guias]
    return CompositeCommand("ARQ GUÍAS", ordenes)


def crear_circulos(documento, circulos, grupo):
    """Orden (un solo Deshacer) que dibuja los círculos [(centro, radio)] en el grupo,
    con ``add_circle`` de IngeCAD y la capa fijada."""
    if grupo not in GRUPOS:
        raise ValueError(f"grupo de guías desconocido: {grupo}")
    if not circulos:
        raise ValueError("no hay círculos que dibujar")
    ordenes = _capa_lista(documento, grupo)
    for centro, radio in circulos:
        orden = add_circle(*circulo(centro, radio))
        orden.layer = capa(grupo)
        ordenes.append(orden)
    return CompositeCommand("ARQ GUÍAS", ordenes)


def del_grupo(documento, grupo=None):
    """Las guías, rectas y círculos, del grupo (o todas, con ``grupo=None``) del espacio modelo."""
    capas = {capa(grupo)} if grupo else {c for c, _color in GRUPOS.values()}
    return [e for e in documento.doc.modelspace()
            if e.dxftype() in TIPOS and str(e.dxf.layer).upper() in capas]


def visibles(documento, visible, grupo=None):
    """Orden que muestra u oculta un grupo (o todos); None si no hay nada que cambiar."""
    grupos = [grupo] if grupo else list(GRUPOS)
    ordenes = [LayerPropertyCommand(capa(g), "on", bool(visible)) for g in grupos
               if capa(g) in documento.doc.layers
               and documento.doc.layers.get(capa(g)).is_on() != bool(visible)]
    return CompositeCommand("ARQ GUÍAS VISIBLES", ordenes) if ordenes else None


def borrar(documento, grupo=None):
    """Orden que borra las guías del grupo (o todas); None si no hay ninguna."""
    guias = del_grupo(documento, grupo)
    return EraseCommand(guias) if guias else None


def resumen(documento):
    """[(grupo, cuántas, visible)] de los grupos con capa en el dibujo."""
    salida = []
    for grupo, (nombre, _color) in GRUPOS.items():
        capa = capa_dxf(documento.doc, nombre)
        if capa is not None:
            salida.append((grupo, len(del_grupo(documento, grupo)), capa.is_on()))
    return salida


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
normalizar_texto = _llano
