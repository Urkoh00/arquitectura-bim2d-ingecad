# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: herramientas heredadas aisladas del registro, con la misma identidad y transacciones.
from __future__ import annotations

import math
import os

from tools.base import Tool

from .legacy_support import (
    LAYERS,
    anadir_arco_aproximado as _add_arc_approx,
    anadir_circulo as _add_circle,
    anadir_linea as _add_line,
    anadir_rectangulo as _add_rect,
    anadir_texto as _add_text,
    centroide as _centroid,
    distancia as _dist,
    asegurar_capas as _ensure_layers,
    punto_medio as _mid,
    punto_desplazado as _offset_point,
    vector_perpendicular as _perp,
    vector_unitario as _unit,
)


class ContextoPregunta:
    """Contexto de las herramientas antiguas: sus preguntas son avisos.

    Las herramientas v0.7 escriben la pregunta con ``echo`` («Indicar altura
    base [0.00]:») en lugar de ``prompt``. La línea de órdenes de IngeCAD
    repite entonces, junto a la respuesta, el último aviso de OTRA orden (se
    vio el menú de PEDIT dentro de CURVAS3D). Aquí, una línea que termina en
    dos puntos sale como aviso de la orden; lo demás, como mensaje. Todo lo
    demás pasa al contexto real."""

    def __init__(self, ctx, orden):
        self._ctx = ctx
        self._orden = orden
        self._agrupado = False
        from .anfitrion import historial_del_contexto

        self._historial = historial_del_contexto(ctx)
        self._marca = self._historial.depth if self._historial is not None else None

    def __getattr__(self, nombre):
        return getattr(self._ctx, nombre)

    def execute(self, orden):
        from .transactions import SafeArchitecturalCommand

        completado = False
        try:
            self._ctx.execute(SafeArchitecturalCommand(orden.name, [orden]))
            completado = True
        finally:
            if not completado:
                self.revertir_fallo()

    def revertir_fallo(self):
        if self._historial is not None:
            # Una orden continua todavía no agrupada no debe dejar pasos sueltos
            # ni permitir rehacer la mitad del objeto que no se pudo construir.
            self._historial.undo_to(self._marca)

    def echo(self, texto):
        if str(texto).rstrip().endswith(":") and getattr(self._ctx, "prompt", None):
            self._ctx.prompt(str(texto))
        else:
            self._ctx.echo(texto)

    def finish(self):
        if not self._agrupado and self._historial is not None:
            # Las herramientas antiguas emiten una orden por entidad y por capa.
            # El núcleo permite agrupar lo ya ejecutado sin volver a aplicarlo.
            self._historial.fold(self._marca, "ARQ " + self._orden)
            self._agrupado = True
        self._ctx.finish()

# Alias interno conservado para los módulos que aún usan este nombre.
_ContextoPregunta = ContextoPregunta


class ArchitectureTool(Tool):
    """Adaptador de las herramientas v0.7 al contrato de Tool vigente.

    El núcleo invoca start() y entrega todo texto por on_option(); no expone
    add_keyword/request_point/request_number/request_keyword ni on_number.
    Se conservan los estados y handlers originales del plugin.
    """

    def start(self):
        self.name = type(self).name
        contexto = (
            self.ctx._ctx if isinstance(self.ctx, _ContextoPregunta) else self.ctx
        )
        self.ctx = _ContextoPregunta(contexto, self.name)
        self._arq_mode = "point"
        self._arq_keywords = set()
        self._proteger_eventos()
        self.on_start()

    def _proteger_eventos(self):
        from functools import wraps

        def proteger(accion):
            @wraps(accion)
            def evento(*argumentos, **opciones):
                completado = False
                try:
                    resultado = accion(*argumentos, **opciones)
                    completado = True
                    return resultado
                finally:
                    if not completado:
                        self.ctx.revertir_fallo()

            return evento

        if getattr(self, "_eventos_protegidos", False):
            return
        for nombre in (
            "on_start",
            "on_point",
            "on_number",
            "on_keyword",
            "on_option",
            "on_enter",
            "on_cancel",
            "on_selection",
        ):
            accion = getattr(self, nombre, None)
            if accion is not None:
                setattr(self, nombre, proteger(accion))
        self._eventos_protegidos = True

    def wants_raw_text(self):
        # Los nombres y las rutas del menú pueden contener espacios.
        return getattr(self, "_arq_mode", None) == "keyword"

    def add_keyword(self, value):
        self._arq_keywords.add(str(value).casefold())

    def request_point(self):
        self._arq_mode = "point"

    def request_number(self):
        self._arq_mode = "number"

    def request_keyword(self):
        self._arq_mode = "keyword"

    def on_option(self, text: str) -> bool:
        raw = str(text).strip()
        if not raw:
            self.on_enter()
            return True
        # La fase de captura numérica prevalece sobre las palabras clave;
        # en otras fases se admiten números como opciones de menú.
        if self._arq_mode == "number":
            if raw.casefold() in self._arq_keywords:
                self.on_keyword(raw)
                return True
            try:
                from .linea_campos import numero

                number = numero(raw, unidades=True)
            except ValueError as error:
                self.ctx.echo("Indique un número válido: " + str(error))
                return True
            handler = getattr(self, "on_number", None)
            if handler is None:
                return False
            handler(number)
            return True
        if self._arq_mode == "point" and raw.casefold() not in self._arq_keywords:
            # El controlador interpreta las coordenadas, distancias y referencias;
            # no deben perderse dentro del menú heredado de palabras clave.
            return False

        if hasattr(self, "on_keyword"):
            self.on_keyword(raw)
            return True
        return False


# ---------------------------------------------------------------------------
# Herramientas
# ---------------------------------------------------------------------------


class CapasArqTool(ArchitectureTool):
    name = "CAPASARQ"

    def on_start(self):
        _ensure_layers(self.ctx)
        self.ctx.echo("Capas ARQ-* creadas / verificadas.")
        for name in sorted(LAYERS.keys()):
            self.ctx.echo(f"  · {name}")
        self.ctx.finish()


class CapasAutoTool(ArchitectureTool):
    name = "CAPASAUTO"

    def on_start(self):
        _ensure_layers(self.ctx)
        self.ctx.echo("Distribución recomendada:")
        self.ctx.echo("  Muros/particiones → ARQ-MUROS / ARQ-PARTICIONES")
        self.ctx.echo("  Pilares           → ARQ-PILARES")
        self.ctx.echo("  Puertas/Ventanas  → ARQ-PUERTAS / ARQ-VENTANAS")
        self.ctx.echo("  Áreas / textos    → ARQ-AREAS / ARQ-TEXTOS")
        self.ctx.echo("  Tramas            → ARQ-TRAMAS")
        self.ctx.finish()


class MuroTool(ArchitectureTool):
    """Muro de doble línea — flujo continuo con menú contextual.
    Palabras clave: espesor | puerta / p  (inserta carpintería y sigue).
    """

    name = "MURO"

    def on_start(self):
        self.thickness = 0.15
        self.pts = []
        self.last_segment = None
        self._door_mode = False
        self.add_keyword("espesor")
        self.add_keyword("puerta")
        self.add_keyword("p")
        self.add_keyword("fin")
        self.ctx.echo(
            f"MURO — espesor = {self.thickness:.3f} m  |  'espesor' cambia  |  'P' inserta puerta"
        )
        self.ctx.echo("Indique primer punto del muro:")
        self.request_point()

    def on_keyword(self, key: str):
        key = key.lower()
        if key == "espesor":
            self.ctx.echo("Nuevo espesor (m):")
            self._waiting_thickness = True
            self.request_number()
            return
        if key in ("puerta", "p"):
            if self.last_segment is None:
                self.ctx.echo(
                    "No hay un tramo de muro completo. Marque el segundo punto antes de insertar la puerta."
                )
                self.ctx.echo(
                    "Indique el punto final del muro:"
                    if self.pts
                    else "Indique primer punto del muro:"
                )
                self.request_point()
                return
            self._door_mode = True
            self.ctx.echo(
                "PUERTA en muro — indique punto de inserción sobre el tramo (o Enter = centro del último):"
            )
            self.request_point()
            return
        if key == "fin":
            self.ctx.echo("Comando MURO finalizado.")
            self.ctx.finish()
            return
        self.request_point()

    def on_number(self, value: float):
        if getattr(self, "_waiting_thickness", False):
            if value > 0.01:
                self.thickness = value
                self.ctx.echo(f"Espesor = {self.thickness:.3f} m")
            self._waiting_thickness = False
            self.ctx.echo("Continúe indicando puntos:")
            self.request_point()
            return
        self.request_point()

    def on_point(self, pt):
        if self._door_mode:
            self._insert_door_at(pt)
            self._door_mode = False
            self.ctx.echo(
                "Puerta insertada. Continúe el muro (siguiente punto) o Enter / 'fin':"
            )
            self.request_point()
            return
        if not self.pts:
            self.pts.append(pt)
            self.ctx.echo(
                "Marque el SEGUNDO punto con el ratón para dibujar el muro (Intro no dibuja el tramo):"
            )
            self.request_point()
            return
        p0 = self.pts[-1]
        p1 = pt
        if _dist(p0, p1) < 1e-8:
            self.ctx.echo(
                "El segundo punto coincide con el anterior; indique otro punto para definir la longitud del muro."
            )
            self.request_point()
            return
        self._draw_wall_segment(p0, p1)
        self.last_segment = (p0, p1)
        self.pts.append(p1)
        self.ctx.echo("Siguiente punto (Enter termina / 'P' puerta / 'espesor'):")
        self.request_point()

    def on_enter(self):
        if self._door_mode and self.last_segment:
            mid = _mid(self.last_segment[0], self.last_segment[1])
            self._insert_door_at(mid)
            self._door_mode = False
            self.ctx.echo("Puerta en centro del tramo. Continúe el muro:")
            self.request_point()
            return
        if len(self.pts) == 1:
            self.ctx.echo(
                "No se ha dibujado el muro: falta el segundo punto. Haga clic en el extremo del tramo; 'fin' o ESC cancela."
            )
            self.request_point()
            return
        if len(self.pts) >= 2:
            self.ctx.echo(f"Tramo de muro cerrado ({len(self.pts) - 1} segmentos).")
        else:
            self.ctx.echo("Todavía no hay puntos definidos.")
        self.pts = []
        self.last_segment = None
        self.ctx.echo("Nuevo tramo de muro — indique primer punto (o 'fin' / ESC):")
        self.request_point()

    def _draw_wall_segment(self, p0, p1):
        u = _unit(p0, p1)
        n = _perp(u)
        half = self.thickness / 2.0
        a1 = _offset_point(p0, n, half)
        a2 = _offset_point(p1, n, half)
        b1 = _offset_point(p0, n, -half)
        b2 = _offset_point(p1, n, -half)
        _add_line(self.ctx, a1, a2, "ARQ-MUROS")
        _add_line(self.ctx, b1, b2, "ARQ-MUROS")
        _add_line(self.ctx, a1, b1, "ARQ-MUROS")
        _add_line(self.ctx, a2, b2, "ARQ-MUROS")

    def _insert_door_at(self, pt):
        """Símbolo simplificado de puerta 1 hoja (0.80 m) sobre el muro."""
        width = 0.80
        if self.last_segment:
            u = _unit(self.last_segment[0], self.last_segment[1])
        else:
            u = (1.0, 0.0)
        n = _perp(u)
        half_w = width / 2.0
        p_a = _offset_point(pt, u, -half_w)
        p_b = _offset_point(pt, u, half_w)
        _add_line(
            self.ctx, p_a, _offset_point(p_a, n, self.thickness * 0.6), "ARQ-PUERTAS"
        )
        _add_line(
            self.ctx, p_b, _offset_point(p_b, n, self.thickness * 0.6), "ARQ-PUERTAS"
        )
        _add_arc_approx(
            self.ctx, p_a, width, 0.0, math.pi / 2, "ARQ-PUERTAS", segments=8
        )
        _add_text(self.ctx, (pt[0], pt[1] + 0.25), "P", 0.18, "ARQ-PUERTAS")
        self.ctx.echo(f"Puerta 1 hoja ({width:.2f} m) insertada.")


class PilarTool(ArchitectureTool):
    name = "PILAR"

    def on_start(self):
        self.shape = "rect"
        self.w = 0.30
        self.h = 0.30
        self.r = 0.15
        self.add_keyword("rect")
        self.add_keyword("circ")
        self.add_keyword("r")
        self.add_keyword("c")
        self.ctx.echo("PILAR — 'rect' (default) o 'circ'. Indique centro:")
        self.request_point()

    def on_keyword(self, key: str):
        key = key.lower()
        if key in ("rect", "r"):
            self.shape = "rect"
            self.ctx.echo("Rectangular. Ancho (m) o punto de centro:")
            self.request_number()
            self._waiting = "w"
            return
        if key in ("circ", "c"):
            self.shape = "circ"
            self.ctx.echo("Circular. Radio (m) o punto de centro:")
            self.request_number()
            self._waiting = "r"
            return
        self.request_point()

    def on_number(self, value: float):
        w = getattr(self, "_waiting", None)
        if w == "w":
            self.w = max(0.05, value)
            self.ctx.echo(f"Ancho = {self.w:.3f}. Alto (m):")
            self._waiting = "h"
            self.request_number()
            return
        if w == "h":
            self.h = max(0.05, value)
            self.ctx.echo(f"Alto = {self.h:.3f}. Indique centro:")
            self._waiting = None
            self.request_point()
            return
        if w == "r":
            self.r = max(0.05, value)
            self.ctx.echo(f"Radio = {self.r:.3f}. Indique centro:")
            self._waiting = None
            self.request_point()
            return
        self.request_point()

    def on_point(self, pt):
        if self.shape == "rect":
            hw, hh = self.w / 2, self.h / 2
            _add_rect(
                self.ctx,
                (pt[0] - hw, pt[1] - hh),
                (pt[0] + hw, pt[1] + hh),
                "ARQ-PILARES",
            )
            self.ctx.echo(f"Pilar rect {self.w:.2f}×{self.h:.2f}")
        else:
            _add_circle(self.ctx, pt, self.r, "ARQ-PILARES")
            self.ctx.echo(f"Pilar circ r={self.r:.2f}")
        self.ctx.echo("Siguiente centro o ESC:")
        self.request_point()


from .memoria_tools import MemoriaCarpTexto, MemoriaCarpTool
from .muebles_tools import BloqueTextoTool, BloqueTool
from .vistas_arq import crear_herramientas as _vistas
from .incidencias_ejecucion import ERRORES_ORDEN

SeccionArqTool, AlzadoArqTool = _vistas(Tool)


class Curvas3DTool(ArchitectureTool):
    """Curvas de nivel → 3D.
    Flujo: indicar altura base → incremento de altura → dibujar curvas
    en orden; se elevan con Z = base + i * paso.
    """

    name = "-CURVAS3D"

    def on_start(self):
        self.base = 0.0
        self.step = 1.0
        self.curves = []
        self.current = []
        self._phase = "base"
        self.add_keyword("base")
        self.add_keyword("paso")
        self.add_keyword("fin")
        self.add_keyword("aceptar")
        self.ctx.echo("=== Altura curvas de nivel (CURVAS3D) ===")
        self.ctx.echo("Indicar altura base <0.00>:")
        self.request_number()

    def on_keyword(self, key: str):
        key = key.lower()
        if key == "base":
            self.ctx.echo("Indicar altura base:")
            self._phase = "base"
            self.request_number()
            return
        if key == "paso":
            self.ctx.echo("Indicar incremento de altura:")
            self._phase = "paso"
            self.request_number()
            return
        if key in ("fin", "aceptar"):
            self._finalize()
            return
        self.ctx.echo("Indique puntos de la curva o 'fin':")
        self.request_point()

    def on_number(self, value: float):
        if self._phase == "base":
            self.base = value
            self.ctx.echo(f"Altura base = {self.base:.2f}")
            self.ctx.echo("Indicar incremento de altura <1.00>:")
            self._phase = "paso"
            self.request_number()
            return
        if self._phase == "paso":
            self.step = value if abs(value) > 1e-9 else 1.0
            self.ctx.echo(f"Incremento = {self.step:.2f}")
            self.ctx.echo(
                "Indique los puntos de cada curva de nivel (orden de menor a mayor cota)."
            )
            self.ctx.echo("Enter cierra una curva. Escriba 'fin' cuando termine.")
            self._phase = "curvas"
            self.request_point()
            return
        self.request_point()

    def on_point(self, pt):
        if self._phase != "curvas":
            self.ctx.echo("Primero confirme altura base e incremento.")
            self.request_number()
            return
        self.current.append(pt)
        self.ctx.echo(
            f"  punto {len(self.current)} — siguiente o Enter (cierra curva):"
        )
        self.request_point()

    def on_enter(self):
        if self._phase != "curvas":
            if self._phase == "base":
                self.base = 0.0
                self.ctx.echo("Base = 0.00 (por defecto)")
                self.ctx.echo("Indicar incremento de altura <1.00>:")
                self._phase = "paso"
                self.request_number()
                return
            if self._phase == "paso":
                self.step = 1.0
                self.ctx.echo("Incremento = 1.00 (por defecto)")
                self.ctx.echo(
                    "Indique puntos de las curvas (Enter cierra / 'fin' genera 3D):"
                )
                self._phase = "curvas"
                self.request_point()
                return
        if len(self.current) >= 2:
            self.curves.append(list(self.current))
            z_est = self.base + (len(self.curves) - 1) * self.step
            self.ctx.echo(
                f"Curva {len(self.curves)} registrada ({len(self.current)} pts) → Z≈{z_est:.2f}"
            )
        self.current = []
        self.ctx.echo("Nueva curva o escriba 'fin' para elevar a 3D:")
        self.request_point()

    def _finalize(self):
        if self.current and len(self.current) >= 2:
            self.curves.append(list(self.current))
        if not self.curves:
            self.ctx.echo("No se han definido curvas. Comando cancelado.")
            self.ctx.finish()
            return
        self.ctx.echo(
            f"Elevando {len(self.curves)} curvas  (base={self.base:.2f}  paso={self.step:.2f})…"
        )
        for i, pts in enumerate(self.curves):
            z = self.base + i * self.step
            for a, b in zip(pts[:-1], pts[1:]):
                _add_line(self.ctx, a, b, "ARQ-CURVAS3D")
            c = _centroid(pts)
            _add_text(
                self.ctx, (c[0], c[1]), f"Z={z:.2f}", height=0.30, layer="ARQ-CURVAS3D"
            )
            try:
                from core import actions

                pts3d = [(p[0], p[1], z) for p in pts]
                self.ctx.execute(
                    actions.AddEntityCommand(
                        "ARQ-CURVAS3D",
                        lambda msp, vertices=pts3d: msp.add_polyline3d(vertices),
                        layer="ARQ-CURVAS3D",
                    )
                )
            except ERRORES_ORDEN as exc:
                self.ctx.echo(f"No se pudo crear la polilínea 3D: {exc}")
                step = max(1, len(pts) // 10)
                for p in pts[::step]:
                    _add_circle(self.ctx, p, 0.06, "ARQ-CURVAS3D")
        self.ctx.echo(
            "Curvas procesadas: polilíneas 3D y rótulos Z= en la CAPA ARQ-CURVAS3D "
            "(no es una orden)."
        )
        self.ctx.echo("Para ver el relieve, use la vista 3D u órbita de IngeCAD.")
        self.ctx.finish()


class VertPolyTool(ArchitectureTool):
    """Vértices de polilínea + listado de coordenadas.

    Flujo:
      1. Indicar los vértices de la parcela (polilínea).
      2. Enter cierra la polilínea.
      3. Indicar punto de inserción del listado de coordenadas.
      4. Se numeran los vértices (1,2,3…) y se genera la tabla X/Y/Z.
    """

    name = "-VERTPOLY"

    def on_start(self):
        self.pts = []
        self._mode = "collect"  # collect | insert
        self.ctx.echo("VERTPOLY — vértices de polilínea / coordenadas de parcela")
        self.ctx.echo("Indique los vértices de la polilínea (Enter cierra):")
        self.add_keyword("c")
        self.add_keyword("cerrar")
        self.request_point()

    def on_keyword(self, key: str):
        if key.lower() in ("c", "cerrar", "close") and self._mode == "collect":
            self.on_enter()
        else:
            self.request_point()

    def on_point(self, pt):
        if self._mode == "insert":
            self._generate(pt)
            return
        # modo collect
        self.pts.append(pt)
        n = len(self.pts)
        self.ctx.echo(f"  Vértice {n}  ({pt[0]:.3f}, {pt[1]:.3f})")
        self.ctx.echo("Siguiente vértice o Enter / 'c' para cerrar:")
        self.request_point()

    def on_enter(self):
        if self._mode != "collect":
            return
        if len(self.pts) < 2:
            self.ctx.echo("Se necesitan al menos 2 puntos.")
            self.ctx.finish()
            return
        self.ctx.echo(
            f"Polilínea con {len(self.pts)} vértices. Indique punto de inserción del listado:"
        )
        self._mode = "insert"
        self.request_point()

    def _generate(self, insert_pt):
        # Deduplicar puntos consecutivos
        verts = []
        for p in self.pts:
            if not verts or _dist(verts[-1], p) > 1e-6:
                verts.append(p)
        if len(verts) > 1 and _dist(verts[0], verts[-1]) < 1e-6:
            verts = verts[:-1]

        if len(verts) < 2:
            self.ctx.echo("Polilínea inválida.")
            self.ctx.finish()
            return

        # Dibujar contorno
        for a, b in zip(verts, verts[1:] + [verts[0]]):
            _add_line(self.ctx, a, b, "ARQ-COORD")

        # Números en vértices (offset radial desde el centroide)
        cx, cy = _centroid(verts)
        for i, p in enumerate(verts, start=1):
            dx, dy = p[0] - cx, p[1] - cy
            L = math.hypot(dx, dy) or 1.0
            ox = p[0] + 0.28 * dx / L
            oy = p[1] + 0.28 * dy / L
            _add_text(self.ctx, (ox, oy), str(i), height=0.28, layer="ARQ-COORD")
            _add_circle(self.ctx, p, 0.06, "ARQ-COORD")

        # Listado de coordenadas (formato del vídeo)
        lines = []
        for i, p in enumerate(verts, start=1):
            x, y = p[0], p[1]
            z = p[2] if len(p) > 2 else 0.0
            lines.append(f"{i:>2}  {x:8.2f}  {y:8.2f}  {z:6.2f}")

        x0, y0 = insert_pt
        line_h = 0.32
        _add_text(
            self.ctx,
            (x0, y0 + line_h),
            "Nº     X         Y         Z",
            height=0.22,
            layer="ARQ-COORD",
        )
        for i, txt in enumerate(lines):
            _add_text(
                self.ctx, (x0, y0 - i * line_h), txt, height=0.22, layer="ARQ-COORD"
            )

        self.ctx.echo(
            f"Generados {len(verts)} vértices numerados + listado de coordenadas."
        )
        self.ctx.echo(
            "Capa ARQ-COORD. Puede copiar el listado al portapapeles (nativo) o a Calc/Writer."
        )
        self.ctx.finish()


class VerticesTool(VertPolyTool):
    name = "-VERTICES"


class AyudaArqTool(ArchitectureTool):
    name = "AYUDAARQ"

    def on_start(self):
        # cuadro ordenado por temas con buscador; sin ventana, el mismo texto ordenado
        from . import version_actual
        from .ayuda import mostrar_ayuda

        elegida = mostrar_ayuda(self.ctx, version_actual())
        # Terminar primero impide que finish desactive la herramienta recién elegida.
        self.ctx.finish()
        if elegida:
            from core.plugins import PluginContext
            from .ayuda import ejecutar
            ejecutar(PluginContext(self.ctx.services.window, self.ctx.echo), elegida)

# Reexportaciones deliberadas: conservan las referencias de las órdenes existentes.
__all__ = [
    'LAYERS',
    'AlzadoArqTool',
    'ArchitectureTool',
    'AyudaArqTool',
    'BloqueTextoTool',
    'BloqueTool',
    'CapasArqTool',
    'CapasAutoTool',
    'Curvas3DTool',
    'MemoriaCarpTexto',
    'MemoriaCarpTool',
    'MuroTool',
    'PilarTool',
    'SeccionArqTool',
    'Tool',
    'VertPolyTool',
    'VerticesTool',
    '_ContextoPregunta',
    '_add_arc_approx',
    '_add_circle',
    '_add_line',
    '_add_rect',
    '_add_text',
    '_centroid',
    '_dist',
    '_ensure_layers',
    '_mid',
    '_offset_point',
    '_perp',
    '_unit',
    '_vistas',
    'math',
    'os',
]

anadir_arco_aproximado = _add_arc_approx

anadir_circulo = _add_circle

anadir_linea = _add_line

anadir_rectangulo = _add_rect

anadir_texto = _add_text

centroide = _centroid

distancia = _dist

asegurar_capas = _ensure_layers

punto_medio = _mid

punto_desplazado = _offset_point

vector_perpendicular = _perp

vector_unitario = _unit

crear_herramientas = _vistas
