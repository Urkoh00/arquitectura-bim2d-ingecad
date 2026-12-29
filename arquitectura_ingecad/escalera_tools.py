# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ESCALERAARQ: inserción deshacible de una escalera BIM (recta, en L, en U o por su recorrido) como bloque CAD.
"""Orden ESCALERAARQ.

Pide el arranque (centro del primer peldaño) y la dirección de subida. Las
opciones cambian tipo, anchura, desnivel, peldaños, huella, uso y giro antes
de situarla. El INSERT es el único portador de los datos (``escaleras``); su
bloque se comparte por geometría y se retira al deshacer si nadie lo usa.
Al insertarla se informa de su comprobación DB-SUA 1, 4.

Con el tipo «Por su recorrido» se pulsan los puntos por los que pasa, como una
polilínea: por el eje o por uno de sus lados. La vista previa dibuja los
peldaños que caben y la línea de órdenes dice cuántos faltan.
"""
import math

from core.actions import AddEntityCommand
from tools.base import Tool

from . import escaleras
from . import escaleras_trazado as T
from .architectural import guardar_datos_bim as _xdata
from .incidencias_ejecucion import ERRORES_ORDEN
from .incidencias_ejecucion import primero

#: Opciones de la línea de órdenes: (palabras, campo, pregunta).
OPCIONES = (
    (("tipo", "t"), "stair_type", "Tipo"),
    (("anchura", "a"), "width", "Anchura del tramo (m)"),
    (("desnivel", "d"), "rise", "Desnivel total (m)"),
    (("peldaños", "peldanos", "p"), "risers", "Número de peldaños (contrahuellas)"),
    (("huella", "h"), "going", "Huella (m)"),
    (("uso", "u"), "use", "Uso"),
    (("giro", "g"), "mirrored", "Giro de la meseta"),
    (("esquinas", "e"), "corner", "Esquinas"),
    (("compensar", "n"), "winders", "Peldaños compensados a cada lado de la esquina"),
    (("interior", "i"), "handrail_inner", "Pasamanos del lado interior (izquierdo al subir, en las rectas)"),
    (("exterior", "x"), "handrail_outer", "Pasamanos del lado exterior (derecho al subir, en las rectas)"),
    (("pasamanos", "b"), "handrail_height", "Altura del pasamanos (m)"),
    (("forjado", "o"), "slab_hole", "Hueco en el forjado de arriba"),
    (("vuelta", "v"), "turn", "Giro total de la caracol (grados)"),
    (("nucleo", "núcleo", "k"), "core", "Radio del núcleo de la caracol (m)"),
)
SITIOS = {"eje": "por el centro", "izquierda": "por el lado izquierdo, subiendo", "derecha": "por el lado derecho, subiendo"}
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
            except DXFBlockInUseError:  # el bloque compartido sigue en uso y no debe purgarse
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


def comprobar(valores):
    """``normalizar`` que admite una escalera por recorrido antes de dibujarlo."""
    if valores.get("stair_type") != "trazado" or valores.get("path"):
        return escaleras.normalizar(valores)
    largo = (int(valores["risers"]) - 1) * float(valores["going"])
    return {**escaleras.normalizar({**valores, "path": [[0.0, 0.0], [max(largo, 1e-3), 0.0]]}),
            "going": float(valores["going"]), "path": []}


def eje_dibujado(puntos, sitio, ancho):
    """Eje de la escalera a partir de los puntos pulsados por su centro o por un lado."""
    puntos = T.limpiar(puntos)
    if sitio == "eje":
        return puntos
    return T.Trazado(puntos, ancho).paralela(ancho if sitio == "izquierda" else 0.0).puntos


def en_local(eje):
    """(arranque, giro en grados, recorrido en el marco de la escalera)."""
    (x0, y0), (x1, y1) = eje[:2]
    angulo = math.atan2(y1 - y0, x1 - x0)
    c, s = math.cos(angulo), math.sin(angulo)
    local = [[(x - x0) * c + (y - y0) * s, (y - y0) * c - (x - x0) * s] for x, y in eje]
    local[0], local[1][1] = [0.0, 0.0], 0.0
    return (x0, y0), math.degrees(angulo), local


def medida(eje, valores):
    """(m de línea de huella, m que hacen falta con la huella pedida)."""
    trazado = T.Trazado(eje, valores["width"])
    largo = trazado.curva(trazado.huella_en()).largo
    return largo, (valores["risers"] - 1) * valores["going"]


def ajustar(eje, valores):
    """El mismo recorrido con el último tramo del largo justo para la huella pedida."""
    largo, hace_falta = medida(eje, valores)
    trazado = T.Trazado(eje, valores["width"])
    if valores["corner"] == "meseta" and trazado.giros:
        h = valores["going"]
        anteriores = sum(n if (n := math.floor(r / h + 1e-7) + 1) >= 3 or k == 0 else 0 for k, r in enumerate(trazado.rectos[:-1]))
        quedan = valores["risers"] - anteriores
        if quedan < 2:
            raise ValueError("el recorrido ya es más largo de lo necesario antes del último tramo")
        diferencia = (quedan - 1) * h - trazado.rectos[-1]
    else:
        diferencia = hace_falta - largo
    if trazado.rectos[-1] + diferencia < 0.05:
        raise ValueError("el recorrido ya es más largo de lo necesario antes del último tramo")
    u = trazado.u[-1]
    return [*eje[:-1], (eje[-1][0] + u[0] * diferencia, eje[-1][1] + u[1] * diferencia)]


def desnivel_por_defecto(dibujo):
    """Distancia del nivel activo al siguiente, si hay uno por encima."""
    from .levels import load

    catalogo = load(dibujo)
    activo = primero((v for v in catalogo["levels"] if v["id"] == catalogo["active"]), "el nivel no figura en el catálogo de niveles")
    superiores = [v["elevation"] - activo["elevation"] for v in catalogo["levels"]
                  if v["elevation"] > activo["elevation"]]
    return (min(superiores) if superiores else None), activo["elevation"]


class EscaleraTool(Tool):
    name = "ESCALERAARQ"

    def start(self):
        from .compat import require_document

        self.name = type(self).name
        self.arranque = None
        self.puntos, self.sitio = [], "eje"
        documento = require_document(self.ctx)
        # Las últimas medidas usadas en este dibujo (como ARMARIOBIM); no se guardan en el DXF.
        ultimos = getattr(documento, "_arq_opciones_escalera", {})
        self.values = dict(escaleras.POR_DEFECTO, slab_hole="todo", **{k: v for k, v in ultimos.items() if k != "slab_hole"})
        self.values["slab_hole"] = ultimos.get("slab_hole", "todo")
        desnivel, cota = desnivel_por_defecto(documento.doc)
        if desnivel is not None and "rise" not in ultimos:
            self.values["rise"] = desnivel
            self.values["risers"] = escaleras.peldanos_recomendados(desnivel)
        self.values["base"] = cota
        from .levels import load
        catalogo = load(documento.doc)
        planta = primero((n for n in catalogo['levels'] if n['id'] == catalogo['active']), "el nivel no figura en el catálogo de niveles")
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

    def _por_puntos(self):
        return self.values["stair_type"] == "trazado"

    def _prompt(self):
        if self._por_puntos() and self.puntos:
            self._prompt_recorrido()
            return
        try:
            datos = comprobar(self.values)
            self.ctx.echo("ESCALERAARQ: " + resumen(datos))
        except ValueError as error:
            self.ctx.echo("ESCALERAARQ: " + str(error))
        if self._por_puntos():
            self.prompt(f"ESCALERAARQ: primer punto, {SITIOS[self.sitio]}, o [Lado/Tipo/Anchura/Desnivel/Peldaños/Huella/Uso/"
                        "Esquinas/compeNsar/Interior/eXterior/pasamanos (B)/fOrjado/Fin]:")
            return
        if self.arranque is None:
            caracol = "/Vuelta/núcleo (K)" if self.values.get("stair_type") == "caracol" else ""
            self.prompt("ESCALERAARQ: arranque (centro del primer peldaño) o "
                        f"[Tipo/Anchura/Desnivel/Peldaños/Huella/Uso/Giro{caracol}/Fin]:")
        else:
            self.prompt("ESCALERAARQ: dirección de subida:")

    def _prompt_recorrido(self):
        texto = ""
        if len(self.puntos) > 1:
            try:
                largo, total = medida(self._eje(self.puntos), self.values)
                faltan = math.ceil((total - largo) / self.values["going"] - 1e-6)
                texto = (f" ({largo:.2f} m; faltan {faltan} peldaños, {total - largo:.2f} m)" if faltan > 0 else
                         f" ({largo:.2f} m; caben los {self.values['risers']} peldaños)").replace(".", ",")
            except ValueError as error:
                self.ctx.echo("ESCALERAARQ: " + str(error))
        otra = "Meseta en las esquinas" if self.values["corner"] == "compensada" else "Compensar las esquinas"
        self.prompt(f"ESCALERAARQ: siguiente punto{texto}, Intro para terminar o [aJustar el último tramo a la huella/"
                    f"{otra}/Retroceder/Fin]:")

    def _eje(self, puntos):
        return eje_dibujado(puntos, self.sitio, self.values["width"])

    def _opcion_recorrido(self, opcion):
        if opcion in ("lado", "l") and not self.puntos:
            orden = list(SITIOS)
            self.sitio = orden[(orden.index(self.sitio) + 1) % 3]
        elif not self.puntos:
            return False
        elif opcion in ("retroceder", "r"):
            self.puntos.pop()
        elif opcion in ("m", "meseta", "meseta en las esquinas"):
            self.values["corner"] = "meseta"
        elif opcion in ("c", "compensar", "compensar las esquinas"):
            self.values["corner"] = "compensada"
        elif opcion in ("j", "ajustar", "ajustar el último tramo a la huella"):
            if len(self.puntos) < 2:
                self.ctx.echo("ESCALERAARQ: señale antes al menos dos puntos")
            else:
                try:
                    self.puntos, self.sitio = ajustar(self._eje(self.puntos), self.values), "eje"
                except ValueError as error:
                    self.ctx.echo("ESCALERAARQ: " + str(error))
                else:
                    self._insertar_recorrido()
                    return True
        else:
            return False
        self._prompt()
        return True

    def _insertar_recorrido(self):
        try:
            arranque, angulo, local = en_local(self._eje(self.puntos))
        except ValueError as error:
            self.ctx.echo("ESCALERAARQ: " + str(error))
            self._prompt()
            return
        self._insertar(arranque, angulo, {**self.values, "path": local})

    def _angulo(self, punto):
        dx = punto[0] - self.arranque[0]
        dy = punto[1] - self.arranque[1]
        if math.hypot(dx, dy) <= escaleras.TOLERANCIA:
            raise ValueError("la dirección de subida debe ser distinta del arranque")
        return math.degrees(math.atan2(dy, dx))

    def on_point(self, p):
        if self._por_puntos():
            punto = (float(p[0]), float(p[1]))
            if self.puntos and math.dist(punto, self.puntos[-1]) <= 1e-6:
                return
            self.puntos.append(punto)
            self.last_point = punto
            self._prompt()
            return
        if self.arranque is None:
            self.arranque = (float(p[0]), float(p[1]))
            self._prompt()
            return
        try:
            angulo = self._angulo(p)
        except ValueError as error:
            self.ctx.echo(f"ESCALERAARQ: no se inserta ({error})")
            self.arranque = None
            self._prompt()
            return
        self._insertar(self.arranque, angulo, self.values)

    def _insertar(self, arranque, angulo, valores):
        try:
            orden = insertar(self.ctx, arranque, angulo, valores)
        except ERRORES_ORDEN as error:
            self.ctx.echo(f"ESCALERAARQ: no se inserta ({error})")
            self.arranque = None
            self._prompt()
            return
        from .compat import require_document

        documento = require_document(self.ctx)
        documento._arq_opciones_escalera = {
            clave: orden.datos[clave] for clave in escaleras.POR_DEFECTO
            if clave not in ("rotation", "base", "name", "path")}
        documento._arq_opciones_escalera["going"] = valores["going"]          # la pedida, no la que ha salido
        from . import perfiles
        self.ctx.echo('ESCALERAARQ: escalera insertada.')
        if orden.datos["slab_hole"] != "no":
            from .escaleras_hueco import motivo_de
            motivo = motivo_de(documento.doc, orden.datos["id"])
            if motivo:
                self.ctx.echo("ESCALERAARQ: " + motivo)
        if perfiles.incluye(perfiles.perfil_activo(), perfiles.TERMICO):
            self.ctx.echo('DB-SUA 1, 4 (comprobación parcial): ' + escaleras.estado(orden.datos))
            for criterio, valor, limite, estado in escaleras.comprobaciones(orden.datos):
                if estado != 'CUMPLE':
                    self.ctx.echo(f'  [{estado}] {criterio}: {valor} (límite {limite})')
        self.ctx.finish()

    def _pedir(self, campo, pregunta):
        actual = self.values[campo]
        if campo in escaleras.LISTAS:
            tabla = escaleras.LISTAS[campo][0]
            elegido = self.ctx.ask_choice(pregunta, list(tabla.values()), tabla[actual])
            return next((k for k, v in tabla.items() if v == elegido), None)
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
        if self._por_puntos() and self._opcion_recorrido(opcion):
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
                    nuevos = comprobar(candidata)
                except ValueError as error:
                    self.ctx.echo("ESCALERAARQ: " + str(error))
                else:
                    # No publicar una opción parcial si falla el recálculo de peldaños.
                    self.values = nuevos
            self._prompt()
            return True
        return False

    def _previa_recorrido(self, cursor):
        puntos = [*self.puntos, (float(cursor[0]), float(cursor[1]))]
        try:
            eje = self._eje(puntos)
            largo, _total = medida(eje, self.values)
            caben = math.floor(largo / self.values["going"] + 1e-6) + 1
            arranque, angulo, local = en_local(eje)
            # Mientras el recorrido se queda corto, se ven los peldaños que ya caben.
            return dict(escaleras.normalizar({**self.values, "risers": max(3, min(self.values["risers"], caben)), "path": local}),
                        position=list(arranque), rotation=angulo)
        except ValueError:
            return None

    def preview_segments(self, cursor):
        if self._por_puntos():
            if not self.puntos or cursor is None:
                return []
            datos = self._previa_recorrido(cursor)
            if datos is None:
                puntos = [*self.puntos, tuple(cursor[:2])]
                return list(zip(puntos, puntos[1:]))
            return self._segmentos(datos)
        try:
            if self.arranque is None:
                punto, angulo = cursor, 0.0
            else:
                punto, angulo = self.arranque, self._angulo(cursor)
            datos = dict(escaleras.normalizar(self.values), position=[punto[0], punto[1]],
                         rotation=angulo)
        except ValueError:
            return []
        return self._segmentos(datos)

    @staticmethod
    def _segmentos(datos):
        segmentos = []
        for trazo in escaleras.simbolo(datos):
            puntos = [escaleras.a_planta(datos, p) for p in trazo["points"]]
            if trazo["closed"]:
                puntos.append(puntos[0])
            segmentos.extend(zip(puntos, puntos[1:]))
        return segmentos

    def on_enter(self):
        if self._por_puntos() and len(self.puntos) > 1:
            self._insertar_recorrido()
            return
        self.ctx.finish()

    def on_cancel(self):
        self.ctx.finish()


from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto


def campos_edicion():
    """La variante de escalera y la ficha textual de propiedades comparten campos."""
    campos = []
    for _palabras, clave, titulo in OPCIONES:
        opciones = ()
        if clave == 'mirrored' or clave in escaleras.LISTAS:
            tabla = GIROS if clave == 'mirrored' else escaleras.LISTAS[clave][0]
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
        if self._por_puntos() and self._opcion_recorrido(str(text).strip().casefold()):
            # Durante el trazado, Compensar cambia la esquina, como en la orden con ficha.
            return True
        for palabras, clave, titulo in OPCIONES:
            if str(text).strip().casefold() not in palabras:
                continue
            campo = primero((campo for campo in campos_edicion() if campo.clave == clave), "no se encuentra el dato buscado")

            def aceptar(valores, clave=clave):
                candidata = {**self.values, **valores}
                try:
                    if clave == 'rise':
                        candidata['risers'] = escaleras.peldanos_recomendados(candidata['rise'])
                    nuevos = comprobar(candidata)
                except ValueError as error:
                    # La medida se puede corregir sin cerrar la orden ni perder el arranque.
                    raise ErrorValidacionCampo(str(error), clave) from error
                self.values = nuevos
                self._prompt()

            self.preguntar([campo], {clave: self.values[clave]}, aceptar)
            return True
        return EscaleraTool.on_option(self, text)

guardar_datos_bim = _xdata
