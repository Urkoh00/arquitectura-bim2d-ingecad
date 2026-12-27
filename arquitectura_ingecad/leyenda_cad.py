# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: leyenda de capas y materiales dibujada en el plano (B4). Lee las
#   capas con contenido real y los materiales de los tipos de muro; no inventa.
"""LEYENDAARQ: explica en el propio dibujo qué representa cada capa ARQ presente
(con su color) y qué materiales constructivos hay en uso. Es documentación
derivada: se dibuja en su capa, se actualiza en su sitio y se deshace en un paso.
"""
from .incidencias_ejecucion import ERRORES_DATOS

LAYER = "ARQ-LEYENDA"
LEGEND_KIND = "layer_legend"

# Descripción legible de cada capa ARQ (curada). Una capa presente que no esté
# aquí se muestra con su nombre humanizado; nunca se oculta por no conocerla.
DESCRIPCIONES = {
    "ARQ-MUROS": "Muros",
    "ARQ-TABIQUES": "Tabiques",
    "ARQ-MEDIANERAS": "Medianeras",
    "ARQ-PARTICIONES": "Particiones",
    "ARQ-PARTICIONES-VIRTUALES": "Particiones virtuales",
    "ARQ-PILARES": "Pilares",
    "ARQ-CARPINTERIA": "Carpinterías",
    "ARQ-PUERTAS": "Puertas",
    "ARQ-VENTANAS": "Ventanas",
    "ARQ-ARMARIOS": "Armarios",
    "ARQ-HUECOS": "Huecos",
    "ARQ-RECINTOS": "Recintos (superficies útiles)",
    "ARQ-AREAS": "Áreas",
    "ARQ-FORJADOS": "Forjados",
    "ARQ-CUBIERTAS": "Cubiertas",
    "ARQ-CUB-NIVEL": "Cubierta: curvas de nivel",
    "ARQ-CUB-PENDIENTE": "Cubierta: flechas de pendiente",
    "ARQ-CUB-COTA": "Cubierta: cotas de cumbrera y alero",
    "ARQ-CUB-NOMBRE": "Cubierta: nombres de faldón",
    "ARQ-CUB-CUADRO": "Cubierta: cuadro de superficies",
    "ARQ-ESCALERAS": "Escaleras",
    "ARQ-ASCENSORES": "Ascensores",
    "ARQ-SANEAMIENTO": "Saneamiento (bajantes)",
    "ARQ-DEFENSAS": "Barandillas y defensas",
    "ARQ-MOBILIARIO": "Mobiliario (bloques)",
    "ARQ-AISLAMIENTOS": "Aislamientos (recubrimientos)",
    "ARQ-CAMARAS": "Cámaras de aire",
    "ARQ-TRAMAS": "Tramas y rellenos",
    "ARQ-COTAS": "Cotas",
    "ARQ-CARPINTERIA-COTAS": "Carpintería: cotas",
    "ARQ-CARPINTERIA-MARCAS": "Carpintería: marcas",
    "ARQ-CARPINTERIA-DATOS": "Carpintería: datos",
    "ARQ-CARPINTERIA-MEMORIA": "Carpintería: memoria",
    "ARQ-TEXTOS": "Textos",
    "ARQ-CUADROS": "Cuadros de superficies",
    "ARQ-MEMORIA": "Memoria",
    "ARQ-MEMORIA-DISCONTINUA": "Memoria (línea discontinua)",
    "ARQ-SOTANO": "Sótano",
    "ARQ-COORD": "Coordenadas",
    "ARQ-PLANO-ORIGEN": "Origen del plano",
    "ARQ-HIPERVINCULOS": "Hipervínculos",
}
ORDEN = {c: i for i, c in enumerate(DESCRIPCIONES)}


def _humanizar(capa):
    return capa.replace("ARQ-", "").replace("-", " ").strip().capitalize() or capa


def _color(doc, capa):
    from .capas_dxf import capa as capa_dxf
    entrada = capa_dxf(doc, capa)
    try:
        return int(entrada.color) if entrada is not None else 7
    except ERRORES_DATOS:
        return 7


def capas_presentes(drawing):
    """Capas ARQ con al menos una entidad, ordenadas por el orden canónico y el
    resto al final; cada una con su descripción y su color ACI real."""
    doc = getattr(drawing, "doc", drawing)
    usadas = set()
    for e in doc.modelspace():
        lyr = getattr(e.dxf, "layer", None)
        if isinstance(lyr, str) and lyr.startswith("ARQ-") and lyr != LAYER:
            usadas.add(lyr)
    nombres = sorted(usadas, key=lambda c: (ORDEN.get(c, len(ORDEN)), c))
    return [{"capa": c, "descripcion": DESCRIPCIONES.get(c) or _humanizar(c),
             "color": _color(doc, c)} for c in nombres]


def materiales_en_uso(drawing):
    """Materiales constructivos en uso (de los tipos de muro y del catálogo del
    dibujo), cada uno con su clase constructiva declarada (vacía si no se asignó)."""
    from . import materiales_constructivos as MC
    from . import parameters_arq as P
    try:
        valores = P.load_defaults(drawing)
    except ERRORES_DATOS:
        return []
    clases = (valores.get("general") or {}).get("materiales_constructivos", {}) or {}
    code2label = {code: label for label, code in MC.ETIQUETAS}
    out = []
    for nombre in MC.nombres(valores):
        code = clases.get(nombre, "")
        out.append({"nombre": nombre, "clase": code2label.get(code, "")})
    return out


def leyenda_datos(drawing):
    """``{'capas': [{capa, descripcion, color}], 'materiales': [{nombre, clase}]}``."""
    return {"capas": capas_presentes(drawing), "materiales": materiales_en_uso(drawing)}


# --- la leyenda dibujada ------------------------------------------------------

def _rejilla(filas, widths, x0, y_top, h, rh):
    """Rejilla completa de ``filas`` (listas de celdas) desde ``y_top`` hacia
    abajo. Devuelve ``(lines, texts, y_bottom)``; la primera columna, a la
    izquierda; las demás, a la izquierda también (leyenda, no cifras)."""
    lines, texts = [], []
    total_w = sum(widths)
    ys = [y_top]
    y = y_top
    for r in filas:
        cy = y - rh / 2
        x = x0
        for i, cell in enumerate(r):
            if cell:
                texts.append((cell, (x + 1.2 * h if i == 0 else x + h / 2, cy), h, "left"))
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


def layout_leyenda(datos, origin, h=0.20):
    """Líneas, muestras de color y textos de la leyenda, esquina superior
    izquierda en ``origin``. Devuelve ``(lines, swatches, texts)`` donde
    ``swatches`` es ``[((a, b), color_aci)]`` (la muestra de color de cada capa)."""
    # La altura nominal CAD no es el ancho medio de una letra. Se deja aire
    # para los nombres largos; esto solo dimensiona el cuadro, no el modelo.
    unit = h
    rh = 1.8 * h
    x0, y0 = float(origin[0]), float(origin[1])
    texts = [("LEYENDA DE CAPAS Y MATERIALES", (x0, y0 + 0.9 * h), 1.25 * h, "left")]
    lines, swatches = [], []
    y = y0

    capas = datos.get("capas", [])
    if capas:
        col_muestra = 1.8 * h
        anchos_cap = [col_muestra,
                      max(len("Capa"), *(len(r["capa"]) for r in capas)) * unit + h,
                      max(len("Descripción"), *(len(r["descripcion"]) for r in capas)) * unit + h]
        filas = [["", "Capa", "Descripción"]] + [["", r["capa"], r["descripcion"]] for r in capas]
        ln, tx, y = _rejilla(filas, anchos_cap, x0, y, h, rh)
        lines += ln
        texts += tx
        # muestra de color por capa (segmento con el color ACI de la capa), en la
        # primera columna, en la fila correspondiente (la fila 0 es el encabezado).
        for k, r in enumerate(capas):
            cy = y0 - rh * (k + 1) - rh / 2
            a = (x0 + 0.3 * h, cy)
            b = (x0 + col_muestra - 0.3 * h, cy)
            swatches.append(((a, b), int(r["color"])))
        y -= rh                                           # aire entre bloques

    materiales = datos.get("materiales", [])
    if materiales:
        anchos_mat = [max(len("Material"), *(len(m["nombre"]) for m in materiales)) * unit + h,
                      max(len("Clase"), *(len(m["clase"] or "—") for m in materiales)) * unit + h]
        filas = [["Material", "Clase"]] + [[m["nombre"], m["clase"] or "—"] for m in materiales]
        ln, tx, y = _rejilla(filas, anchos_mat, x0, y, h, rh)
        lines += ln
        texts += tx

    return lines, swatches, texts


class LegendCommand:
    """Dibuja la leyenda (y borra la anterior en el mismo paso)."""
    name = "ARQ LEYENDA DE CAPAS"

    def __init__(self, lines, swatches, texts, old=()):
        self.lines, self.swatches, self.texts, self.old = lines, swatches, texts, list(old)
        self.made = []
        self.erase = None
        self.orden_capa = None
        self.creada = False

    def do(self, document):
        import uuid
        from .architectural import guardar_datos_bim as _xdata
        msp = document.doc.modelspace()
        if self.orden_capa is None and LAYER not in document.doc.layers:
            from core.layers import NewLayerCommand
            self.orden_capa = NewLayerCommand(LAYER, color=7)
        if self.orden_capa is not None:
            self.orden_capa.do(document)
        if self.old:
            from core.actions import EraseCommand
            if self.erase is None:
                self.erase = EraseCommand(self.old)
            self.erase.do(document)
        if self.creada:
            from .architectural import reenlazar
            for entidad in self.made:
                reenlazar(msp, entidad)
            return
        tag = {"kind": LEGEND_KIND, "schema": 1, "legend_id": uuid.uuid4().hex, "derived": True}
        self.made = []
        for a, b in self.lines:
            e = msp.add_line(a, b, dxfattribs={"layer": LAYER})
            _xdata(msp, e, tag)
            self.made.append(e)
        for (a, b), color in self.swatches:
            e = msp.add_line(a, b, dxfattribs={"layer": LAYER, "color": int(color)})
            _xdata(msp, e, tag)
            self.made.append(e)
        from ezdxf.enums import TextEntityAlignment as A
        for text, p, th, _al in self.texts:
            t = msp.add_text(text, dxfattribs={"layer": LAYER, "height": th})
            t.set_placement(p, align=A.MIDDLE_LEFT)
            _xdata(msp, t, tag)
            self.made.append(t)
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


def existing_legends(drawing):
    """Entidades de la leyenda ya dibujada y la esquina superior izquierda (la
    inserción de su título, subida al marco)."""
    from .architectural import metadata
    ents = [e for e in drawing.modelspace() if (metadata(e) or {}).get("kind") == LEGEND_KIND]
    corner = None
    for e in ents:
        if e.dxftype() == "TEXT" and e.dxf.text.startswith("LEYENDA DE CAPAS"):
            p = e.get_placement()[1] if hasattr(e, "get_placement") else e.dxf.insert
            corner = (float(p[0]), float(p[1]) - 0.9 * float(e.dxf.height) / 1.25)
    return ents, corner


def _m2(v):
    return f"{v:.2f}".replace(".", ",")


def _tool_base():
    from tools.base import Tool
    return Tool


class LeyendaTool(_tool_base()):
    """LEYENDAARQ: la leyenda de capas y materiales dibujada en la planta, con la
    esquina superior izquierda en el punto indicado (A: actualiza la existente)."""
    name = "LEYENDAARQ"

    def start(self):
        from .compat import require_document
        self.doc = require_document(self.ctx)
        self.h = 0.20
        self.pending = False
        self.datos = leyenda_datos(self.doc.doc)
        n = len(self.datos["capas"])
        if not n:
            self.ctx.echo("LEYENDAARQ: no hay capas ARQ con contenido todavía.")
            self.ctx.finish()
            return
        self.ctx.echo(f"LEYENDAARQ: {n} capas y {len(self.datos['materiales'])} materiales.")
        self._prompt()

    def _prompt(self):
        _ents, corner = existing_legends(self.doc.doc)
        extra = "/Actualizar la leyenda existente" if corner is not None else ""
        self.prompt(f"LEYENDAARQ: esquina superior izquierda (texto de {_m2(self.h)} m) o "
                    f"[altura de Texto{extra}/Fin]:")

    def _draw(self, origin):
        from .transactions import SafeArchitecturalCommand
        old, _c = existing_legends(self.doc.doc)
        lines, swatches, texts = layout_leyenda(self.datos, origin, self.h)
        self.ctx.execute(SafeArchitecturalCommand("ARQ LEYENDA DE CAPAS",
                                                   [LegendCommand(lines, swatches, texts, old)]))
        self.ctx.echo(f"LEYENDAARQ: leyenda de {len(self.datos['capas'])} capas dibujada en la capa {LAYER}"
                      + (" (sustituye a la anterior)." if old else "."))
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
                self.ctx.echo("LEYENDAARQ: altura de texto no válida.")
            self._prompt()
            return True
        if t in ("t", "texto"):
            self.pending = True
            self.prompt("Altura del texto de la leyenda (m; 0,20 a escala 1:100 = 2 mm):")
            return True
        if t in ("a", "actualizar"):
            _ents, corner = existing_legends(self.doc.doc)
            if corner is None:
                self.ctx.echo("LEYENDAARQ: no hay leyenda que actualizar; indique dónde dibujarla.")
                return True
            self._draw(corner)
            return True
        if t in ("f", "fin"):
            self.ctx.finish()
            return True
        return False

    def on_enter(self):
        self.ctx.finish()
