# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ESCALERAARQ: inserción deshacible de una escalera BIM (recta, en L o en U) como bloque CAD.
"""Orden ESCALERAARQ.

Pide el arranque (centro del primer peldaño) y la dirección de subida. Las
opciones cambian tipo, anchura, desnivel, peldaños, huella, uso y giro antes
de situarla. El INSERT es el único portador de los datos (``escaleras``); su
bloque se comparte por geometría y se retira al deshacer si nadie lo usa.
Al insertarla se informa de su comprobación DB-SUA 1, 4.
"""
import math

from core.actions import AddEntityCommand
from tools.base import Tool

from . import escaleras
from .architectural import _xdata
from .incidencias_ejecucion import ERRORES_ORDEN

#: Opciones de la línea de órdenes: (palabras, campo, pregunta).
OPCIONES = (
    (("tipo", "t"), "stair_type", "Tipo"),
    (("anchura", "a"), "width", "Anchura del tramo (m)"),
    (("desnivel", "d"), "rise", "Desnivel total (m)"),
    (("peldaños", "peldanos", "p"), "risers", "Número de peldaños (contrahuellas)"),
    (("huella", "h"), "going", "Huella (m)"),
    (("uso", "u"), "use", "Uso"),
    (("giro", "g"), "mirrored", "Giro de la meseta"),
)
GIROS = {"izquierda": False, "derecha": True}


class CrearEscalera(AddEntityCommand):
    """Bloque (si no existe) y referencia con sus datos en un mismo Deshacer.

    ``modulo`` da el símbolo, el nombre del bloque y la capa: lo comparte el ascensor."""
    modulo, titulo = escaleras, "escalera"

    def __init__(self, datos):
        self.datos = datos
        self.nombre_bloque = self.modulo.nombre_bloque(datos)
        self.bloque_creado = False
        super().__init__("ARQ insertar " + self.titulo, self._crear_referencia, layer=self.modulo.CAPA)

    def _crear_referencia(self, espacio):
        atributos = {"rotation": self.datos["rotation"]}
        if self.datos["mirrored"]:
            atributos["yscale"] = -1
        nivel = self.datos["base"] - self.datos.get("level_offset", 0.0)
        entidad = espacio.add_blockref(self.nombre_bloque, (*self.datos["position"], nivel),
                                       dxfattribs=atributos)
        return _xdata(espacio, entidad, self.datos)

    def do(self, document):
        from .level_layers import require_new
        from .levels import bind

        self.datos = bind(document.doc, self.datos)
        require_new(document.doc, self.datos)
        capas = document.doc.layers
        if self.modulo.CAPA in capas and capas.get(self.modulo.CAPA).is_locked():
            raise ValueError(f"La capa {self.modulo.CAPA} está bloqueada")
        if self.nombre_bloque not in document.doc.blocks:
            bloque = document.doc.blocks.new(self.nombre_bloque)
            self.bloque_creado = True
            for trazo in self.modulo.simbolo(self.datos):
                bloque.add_lwpolyline(trazo["points"], close=trazo["closed"],
                                      dxfattribs={"layer": "0", "color": 0})
        super().do(document)

    def undo(self, document):
        super().undo(document)
        if self.bloque_creado and self.nombre_bloque in document.doc.blocks:
            from ezdxf.lldxf.const import DXFBlockInUseError

            try:
                document.doc.blocks.delete_block(self.nombre_bloque, safe=True)
            except DXFBlockInUseError:
                pass
            self.bloque_creado = False


def insertar(ctx, punto, angulo, valores):
    """Valida antes de mutar; capa, bloque y referencia en una sola entrada de Deshacer."""
    from core.layers import NewLayerCommand
    from .compat import require_document
    from .level_layers import RouteLevels
    from .transactions import SafeArchitecturalCommand

    documento = require_document(ctx)
    orden = CrearEscalera(escaleras.registro(punto, angulo, valores))
    pasos = []
    if escaleras.CAPA not in documento.doc.layers:
        pasos.append(NewLayerCommand(escaleras.CAPA, color=1))
    pasos.extend((orden, RouteLevels()))
    ctx.execute(SafeArchitecturalCommand("ARQ escalera", pasos))
    return orden


def resumen(datos):
    """Una línea con la geometría y el resultado DB-SUA."""
    c = escaleras.contrahuella(datos)
    tramos = " + ".join(map(str, escaleras.tramos(datos)))
    return (f"{escaleras.TIPOS[datos['stair_type']]}, {datos['risers']} peldaños ({tramos}), "
            f"contrahuella {c:.3f} m, huella {datos['going']:.3f} m, "
            f"anchura {datos['width']:.2f} m".replace(".", ","))


def desnivel_por_defecto(dibujo):
    """Distancia del nivel activo al siguiente, si hay uno por encima."""
    from .levels import load

    catalogo = load(dibujo)
    activo = next(v for v in catalogo["levels"] if v["id"] == catalogo["active"])
    superiores = [v["elevation"] - activo["elevation"] for v in catalogo["levels"]
                  if v["elevation"] > activo["elevation"]]
    return (min(superiores) if superiores else None), activo["elevation"]


class EscaleraTool(Tool):
    name = "ESCALERAARQ"

    def start(self):
        from .compat import require_document

        self.name = type(self).name
        self.arranque = None
        documento = require_document(self.ctx)
        # Las últimas medidas usadas en este dibujo (como ARMARIOBIM); no se guardan en el DXF.
        ultimos = getattr(documento, "_arq_opciones_escalera", {})
        self.values = dict(escaleras.POR_DEFECTO, **ultimos)
        desnivel, cota = desnivel_por_defecto(documento.doc)
        if desnivel is not None and "rise" not in ultimos:
            self.values["rise"] = desnivel
            self.values["risers"] = escaleras.peldanos_recomendados(desnivel)
        self.values["base"] = cota
        from .levels import load
        catalogo = load(documento.doc)
        planta = next(n for n in catalogo['levels'] if n['id'] == catalogo['active'])
        self.values.update(level_id=planta['id'], level=planta['name'])
        from .bim_dialogs import available
        if self.name == 'ESCALERAARQ' and available(self.ctx):
            from .escaleras_ficha import formulario
            ficha, leer = formulario(self.ctx, self.values)
            if ficha.exec() != 1:
                self.ctx.finish()
                return
            self.values = leer()
        self._prompt()

    def _prompt(self):
        try:
            datos = escaleras.normalizar(self.values)
            self.ctx.echo("ESCALERAARQ: " + resumen(datos))
        except ValueError as error:
            self.ctx.echo("ESCALERAARQ: " + str(error))
        if self.arranque is None:
            self.prompt("ESCALERAARQ: arranque (centro del primer peldaño) o "
                        "[Tipo/Anchura/Desnivel/Peldaños/Huella/Uso/Giro/Fin]:")
        else:
            self.prompt("ESCALERAARQ: dirección de subida:")

    def _angulo(self, punto):
        dx = punto[0] - self.arranque[0]
        dy = punto[1] - self.arranque[1]
        if math.hypot(dx, dy) <= escaleras.TOLERANCIA:
            raise ValueError("la dirección de subida debe ser distinta del arranque")
        return math.degrees(math.atan2(dy, dx))

    def on_point(self, p):
        if self.arranque is None:
            self.arranque = (float(p[0]), float(p[1]))
            self._prompt()
            return
        try:
            orden = insertar(self.ctx, self.arranque, self._angulo(p), self.values)
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"ESCALERAARQ: no se inserta ({error})")
            self.arranque = None
            self._prompt()
            return
        from .compat import require_document

        require_document(self.ctx)._arq_opciones_escalera = {
            clave: orden.datos[clave] for clave in escaleras.POR_DEFECTO
            if clave not in ("rotation", "base", "name")}
        from . import perfiles
        self.ctx.echo('ESCALERAARQ: escalera insertada.')
        if perfiles.incluye(perfiles.perfil_activo(), perfiles.TERMICO):
            self.ctx.echo('DB-SUA 1, 4 (comprobación parcial): ' + escaleras.estado(orden.datos))
            for criterio, valor, limite, estado in escaleras.comprobaciones(orden.datos):
                if estado != 'CUMPLE':
                    self.ctx.echo(f'  [{estado}] {criterio}: {valor} (límite {limite})')
        self.ctx.finish()

    def _pedir(self, campo, pregunta):
        actual = self.values[campo]
        if campo == "stair_type":
            elegido = self.ctx.ask_choice(pregunta, list(escaleras.TIPOS.values()),
                                          escaleras.TIPOS[actual])
            return next((k for k, v in escaleras.TIPOS.items() if v == elegido), None)
        if campo == "use":
            elegido = self.ctx.ask_choice(pregunta, list(escaleras.USOS.values()), escaleras.USOS[actual])
            return next((k for k, v in escaleras.USOS.items() if v == elegido), None)
        if campo == "mirrored":
            elegido = self.ctx.ask_choice(pregunta, list(GIROS), "derecha" if actual else "izquierda")
            return GIROS.get(elegido)
        texto = self.ctx.ask_text(pregunta, str(actual).replace(".", ","))
        if texto is None:
            return None
        texto = texto.strip().replace(",", ".")
        return int(texto) if campo == "risers" else float(texto)

    def on_option(self, text):
        opcion = str(text).strip().casefold()
        if opcion in ("fin", "f"):
            self.ctx.finish()
            return True
        for palabras, campo, pregunta in OPCIONES:
            if opcion not in palabras:
                continue
            try:
                valor = self._pedir(campo, pregunta)
            except ValueError:
                self.ctx.echo(f"ESCALERAARQ: valor no válido para {pregunta.lower()}")
                valor = None
            if valor is not None:
                candidata = {**self.values, campo: valor}
                try:
                    if campo == "rise":
                        candidata["risers"] = escaleras.peldanos_recomendados(valor)
                    nuevos = escaleras.normalizar(candidata)
                except ValueError as error:
                    self.ctx.echo("ESCALERAARQ: " + str(error))
                else:
                    # No publicar una opción parcial si falla el recálculo de peldaños.
                    self.values = nuevos
            self._prompt()
            return True
        return False

    def preview_segments(self, cursor):
        try:
            if self.arranque is None:
                punto, angulo = cursor, 0.0
            else:
                punto, angulo = self.arranque, self._angulo(cursor)
            datos = dict(escaleras.normalizar(self.values), position=[punto[0], punto[1]],
                         rotation=angulo)
        except ValueError:
            return []
        segmentos = []
        for trazo in escaleras.simbolo(datos):
            puntos = [escaleras.a_planta(datos, p) for p in trazo["points"]]
            if trazo["closed"]:
                puntos.append(puntos[0])
            segmentos.extend(zip(puntos, puntos[1:]))
        return segmentos

    def on_enter(self):
        self.ctx.finish()

    def on_cancel(self):
        self.ctx.finish()


from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto


def campos_edicion():
    """La variante de escalera y la ficha textual de propiedades comparten campos."""
    campos = []
    for _palabras, clave, titulo in OPCIONES:
        opciones = ()
        if clave in ('stair_type', 'use', 'mirrored'):
            tabla = escaleras.TIPOS if clave == 'stair_type' else escaleras.USOS if clave == 'use' else GIROS
            opciones = (tuple((etiqueta, valor) for valor, etiqueta in tabla.items())
                        if clave != 'mirrored' else tuple(tabla.items()))
        tipo = 'opcion' if opciones else 'entero' if clave == 'risers' else 'numero'
        campos.append(Campo(clave, titulo, tipo, opciones=opciones, decimales=None))
    return campos


class EscaleraTexto(PreguntasTexto, EscaleraTool):
    """Cada opción pide su valor en la línea, sin ask_text ni ask_choice."""
    name = '-ESCALERAARQ'

    def on_option(self, text):
        if getattr(self, '_campos_texto', None) is not None:
            return PreguntasTexto.on_option(self, text)
        for palabras, clave, titulo in OPCIONES:
            if str(text).strip().casefold() not in palabras:
                continue
            campo = next(campo for campo in campos_edicion() if campo.clave == clave)

            def aceptar(valores, clave=clave):
                candidata = {**self.values, **valores}
                try:
                    if clave == 'rise':
                        candidata['risers'] = escaleras.peldanos_recomendados(candidata['rise'])
                    nuevos = escaleras.normalizar(candidata)
                except ValueError as error:
                    # La medida se puede corregir sin cerrar la orden ni perder el arranque.
                    raise ErrorValidacionCampo(str(error), clave) from error
                self.values = nuevos
                self._prompt()

            self.preguntar([campo], {clave: self.values[clave]}, aceptar)
            return True
        return EscaleraTool.on_option(self, text)
