# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CARAEXTERIOR, diagnóstico y fijación de la cara exterior de los muros de envolvente.
"""Cara exterior de los muros de envolvente.

``diagnosticar`` (sin interfaz) aplica ``capas_envolvente.diagnostico_lados``
al dibujo: para cada muro de envolvente, el lado exterior y cómo se ha
decidido (fijado, por geometría o por recintos), o el motivo por el que no se
puede decidir. La orden CARAEXTERIOR lo muestra, fija un muro con dos clics
(el muro y su lado exterior) y, con ``Fijar``, convierte todas las caras
resueltas automáticamente en valores fijados, con un solo Deshacer, para que
un cambio posterior de la geometría no las voltee sin aviso.
"""
from tools.base import Tool

from .architectural import metadata
from .compat import require_document

#: Muros sin resolver que se listan en la línea de órdenes.
LISTA_MAXIMA = 20


def diagnosticar(dibujo):
    """[{'id', 'lado', 'metodo', 'motivo', 'cara', 'punto'}] de los muros de envolvente."""
    from .capas_envolvente import diagnostico_lados
    from .exchange import read_model, read_spaces
    from .geom.bands import solve_records
    from .particiones_virtuales import read
    from .wall_operaciones import spec_of

    muros, pilares, _huecos, _avisos = read_model(dibujo, strict=False)
    if not muros:
        return []
    resultado = solve_records(muros, pilares, read(dibujo))
    diagnostico = diagnostico_lados(resultado, read_spaces(dibujo), muros)
    registros = dict(muros)
    filas = []
    for identificador, fila in diagnostico.items():
        registro = registros[identificador]
        muro = spec_of(registro)
        filas.append({"id": identificador, **fila,
                      "cara": registro.get("cara_exterior", "auto"),
                      "punto": muro.point(muro.length / 2, (muro.lo + muro.hi) / 2)})
    return sorted(filas, key=lambda f: (f["lado"] is not None, f["id"]))


def recuento(filas):
    """«12 resueltos (3 fijados, 7 por geometría, 2 por recintos); 1 sin resolver»."""
    from .capas_envolvente import METODOS

    cuentas = {metodo: sum(1 for f in filas if f["metodo"] == metodo) for metodo in METODOS}
    resueltos = sum(cuentas.values())
    pendientes = len(filas) - resueltos
    detalle = ", ".join(f"{n} {METODOS[m]}" for m, n in cuentas.items() if n)
    texto = f"{resueltos} resueltos" + (f" ({detalle})" if detalle else "")
    return texto + (f"; {pendientes} sin resolver" if pendientes else "; ninguno sin resolver")


def _entidades_muro(dibujo):
    return {m["id"]: e for e in dibujo.modelspace()
            if (m := metadata(e) or {}).get("kind") == "wall" and m.get("id")}


def cambios_fijar(dibujo, filas):
    """Órdenes que fijan las caras resueltas automáticamente (una por muro)."""
    from .architectural_v10 import edit_wall

    entidades = _entidades_muro(dibujo)
    return [edit_wall(entidades[f["id"]], cara_exterior=f["lado"])
            for f in filas if f["metodo"] in ("geometria", "recintos") and f["id"] in entidades]


class CaraExteriorTool(Tool):
    name = "CARAEXTERIOR"

    @property
    def entity_picker(self):
        return getattr(self, "fase", "muro") == "muro"

    def start(self):
        self.name = type(self).name
        self.fase = "muro"
        self.muro = None
        self._diagnosticar(listar=True)
        self._preguntar()

    def _diagnosticar(self, listar=False):
        try:
            self.filas = diagnosticar(require_document(self.ctx).doc)
        except (ValueError, KeyError, TypeError) as error:
            self.filas = []
            self.ctx.echo(f"CARAEXTERIOR: no se pudo analizar el modelo ({error}); revise ARQVALIDAR.")
            return
        if not self.filas:
            self.ctx.echo("CARAEXTERIOR: no hay muros de envolvente (fachada, medianera, sótano "
                          "o capas ordenadas desde el exterior).")
            return
        self.ctx.echo("CARAEXTERIOR: " + recuento(self.filas))
        if listar:
            self._listar()

    def _listar(self):
        pendientes = [f for f in self.filas if f["lado"] is None]
        for f in pendientes[:LISTA_MAXIMA]:
            x, y = f["punto"]
            self.ctx.echo(f"  · muro {f['id'][:8]} en ({x:.2f}, {y:.2f}): {f['motivo']}")
        if len(pendientes) > LISTA_MAXIMA:
            self.ctx.echo(f"  … y {len(pendientes) - LISTA_MAXIMA} más.")

    def _preguntar(self):
        if self.fase == "muro":
            self.prompt("CARAEXTERIOR: designe un muro [Fijar automáticas/Lista] (Intro: terminar):")
        else:
            self.prompt("CARAEXTERIOR: pulse en el lado EXTERIOR del muro [Auto] (Intro: otro muro):")

    def on_option(self, texto):
        palabra = str(texto).strip().casefold()
        if self.fase == "lado" and palabra in ("a", "auto", "automatica", "automática"):
            self._aplicar("auto")
            return True
        if self.fase == "muro" and palabra in ("f", "fijar"):
            self._fijar_todas()
            return True
        if palabra in ("l", "lista"):
            self._listar()
            self._preguntar()
            return True
        return False

    def on_enter(self):
        if self.fase == "lado":
            self.fase, self.muro = "muro", None
            self._preguntar()
            return
        self.ctx.finish()

    def on_point(self, punto):
        from .wall_operaciones import wall_from_pick

        if self.fase == "muro":
            entidad, _linea = wall_from_pick(self.ctx, punto)
            if entidad is None:
                self.ctx.echo("CARAEXTERIOR: designe un muro (su contorno o su eje).")
                return
            self.muro = entidad
            fila = next((f for f in self.filas if f["id"] == metadata(entidad).get("id")), None)
            if fila is None:
                self.ctx.echo("CARAEXTERIOR: este muro no es de envolvente; se puede fijar igualmente.")
            elif fila["lado"] is None:
                self.ctx.echo(f"CARAEXTERIOR: sin resolver: {fila['motivo']}.")
            else:
                from .capas_envolvente import METODOS
                self.ctx.echo(f"CARAEXTERIOR: ahora {fila['lado']} ({METODOS[fila['metodo']]}).")
            self.fase = "lado"
            self._preguntar()
            return
        from .wall_operaciones import spec_of

        muro = spec_of(metadata(self.muro))
        desplazamiento = muro.local(punto)[1]
        self._aplicar("izquierda" if desplazamiento > (muro.lo + muro.hi) / 2 else "derecha")

    def _aplicar(self, cara):
        from .architectural_v10 import edit_wall
        from .wall_operaciones import apply

        try:
            apply(self.ctx, "ARQ CARA EXTERIOR", [edit_wall(self.muro, cara_exterior=cara)])
        except ValueError as error:
            self.ctx.echo(f"CARAEXTERIOR: {error}")
        else:
            self.ctx.echo("CARAEXTERIOR: cara exterior " + (
                "automática." if cara == "auto" else f"fijada: {cara} (según el sentido a→b del eje)."))
        self.fase, self.muro = "muro", None
        self._diagnosticar()
        self._preguntar()

    def _fijar_todas(self):
        from .wall_operaciones import apply

        try:
            cambios = cambios_fijar(require_document(self.ctx).doc, self.filas)
            if not cambios:
                self.ctx.echo("CARAEXTERIOR: no hay caras automáticas que fijar.")
            else:
                apply(self.ctx, "ARQ FIJAR CARAS EXTERIORES", cambios)
                self.ctx.echo(f"CARAEXTERIOR: {len(cambios)} caras fijadas (un solo Deshacer).")
        except ValueError as error:
            self.ctx.echo(f"CARAEXTERIOR: {error}")
        self._diagnosticar()
        self._preguntar()
