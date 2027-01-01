# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CUBIERTAARQ y su variante de texto comparten fuente, validación y transacción.
from tools.base import Tool

from . import cubiertas as C
from . import cubiertas_cad as CAD
from . import cubiertas_ficha as F
from .architectural import metadata
from .compat import require_document
from .incidencias_ejecucion import ERRORES_DATOS, ERRORES_ORDEN, registrar
from .linea_campos import Campo, ErrorValidacionCampo, PreguntasTexto


class CubiertaTool(Tool):
    name = "CUBIERTAARQ"
    wants_selection = True
    sin_dialogos = False

    def start(self):
        self.name = type(self).name
        self.ctx.echo(
            "CUBIERTAARQ — automático: con los aleros a la misma cota admite patios; "
            "con desnivel entre aleros, solo contorno convexo y sin patios; "
            "en los demás casos, defina los paños manualmente.")

    def selection_prompt(self):
        return "Designe el exterior cerrado y sus patios, o una cubierta existente:"

    def _preparar_fuente(self, documento, entidades):
        """Clasifica la designación y deja lista la fuente de la cubierta.

        Prefiere una cubierta o una polilínea cerrada dibujada; el muro es el
        anfitrión, no el contorno (M5-a, parte 1). Si solo se designan muros,
        construye el contorno desde su cara exterior (M5-a, parte 2). Lanza
        ``ValueError`` si la designación no es válida."""
        from .arq_properties import resolve_arch_entity
        from .levels import load
        from .unidades_exportacion import exigir_metros

        exigir_metros(documento.doc, "CUBIERTAARQ")   # aviso temprano, antes de la ficha
        self.desde_muros = False
        self.contornos_fuente = []
        cubiertas = {}
        contornos = {}
        muros = {}
        for entidad in entidades:
            original, _motivo = resolve_arch_entity(documento, entidad)
            if original is not None and (metadata(original) or {}).get("kind") == "roof":
                cubiertas[original.dxf.handle] = original
            elif entidad.dxftype() == "LWPOLYLINE" and entidad.closed and not metadata(entidad):
                contornos[entidad.dxf.handle] = entidad
            elif original is not None and (metadata(original) or {}).get("kind") == "wall":
                # Varias caras visibles pueden pertenecer al mismo eje BIM.
                muros[original.dxf.handle] = original
        candidatas = cubiertas or contornos
        catalogo = load(documento)
        if not cubiertas and len(contornos) > 1:
            self._preparar_patios(list(contornos.values()), catalogo, documento)
            return
        if len(candidatas) == 1:
            self.entidad = next(iter(candidatas.values()))
            self.existente = (metadata(self.entidad) or {}).get("kind") == "roof"
            if self.existente:
                self.modelo = CAD.leer(self.entidad)
                return
            if any(abs(p[2]) > 1e-14 for p in self.entidad.get_points("xyb")):
                raise ValueError("El contorno no puede tener tramos curvos.")
            puntos = [tuple(p) for p in self.entidad.get_points("xy")]
            if C.D.area(puntos) < 0:
                puntos.reverse()
            origen = puntos[0]
            locales = [[p[i] - origen[i] for i in range(2)] for p in puntos]
            self.modelo = C.crear_fuente(
                locales, nivel_id=catalogo["active"], origen=origen, **self._parametros(documento)
            )
            self._representacion_inicial()
            return
        if not candidatas and muros:
            puntos = C.contorno_desde_muros(documento, list(muros.values()))
            if C.D.area(puntos) < 0:
                puntos.reverse()
            origen = puntos[0]
            locales = [[p[i] - origen[i] for i in range(2)] for p in puntos]
            self.modelo = C.crear_fuente(
                locales, nivel_id=catalogo["active"], origen=origen, **self._parametros(documento)
            )
            self._representacion_inicial()
            self.entidad = None
            self.existente = False
            self.desde_muros = True
            return
        raise ValueError("Designe un único contorno cerrado, una cubierta o los muros exteriores.")

    @staticmethod
    def _parametros(documento):
        """Cubierta inicial (plana o inclinada) de PARAMETROSARQ, en metros."""
        from .parameters_arq import load_defaults, parametros_cubierta
        return parametros_cubierta(load_defaults(documento))

    def _preparar_patios(self, entidades, catalogo, documento=None):
        """Clasifica anillos cerrados por contención; la validación común rechaza islas y cruces."""
        anillos = []
        for entidad in entidades:
            if any(abs(p[2]) > 1e-14 for p in entidad.get_points("xyb")):
                raise ValueError("Los contornos de cubierta no admiten tramos curvos")
            anillos.append([tuple(p) for p in entidad.get_points("xy")])
        exteriores = [i for i, anillo in enumerate(anillos)
                      if all(i == j or C.D.contiene(otro[0], anillo)
                             for j, otro in enumerate(anillos))]
        if len(exteriores) != 1:
            raise ValueError("Designe un solo exterior que contenga todos los patios")
        indice = exteriores[0]
        exterior = anillos[indice]
        if C.D.area(exterior) < 0:
            exterior.reverse()
        patios = [p for i, p in enumerate(anillos) if i != indice]
        for patio in patios:
            if C.D.area(patio) > 0:
                patio.reverse()
        origen = exterior[0]
        local = lambda anillo: [[p[i] - origen[i] for i in range(2)] for p in anillo]
        self.modelo = C.crear_fuente(local(exterior), patios=[local(p) for p in patios],
                                    nivel_id=catalogo["active"], origen=origen, **(self._parametros(documento) if documento is not None else {"desfase": 3.0}))
        self.entidad = entidades[indice]
        self.contornos_fuente = list(entidades)
        self.existente = False
        self._representacion_inicial()

    def _representacion_inicial(self):
        from .cubiertas_representacion_cad import opciones_por_defecto

        self.modelo["representation"] = {
            **opciones_por_defecto(),
            "enabled": True,
            "pluviales": False,
        }

    def on_selection(self, entidades):
        try:
            documento = require_document(self.ctx)
            self._preparar_fuente(documento, entidades)
        except ERRORES_ORDEN as error:
            registrar(self.name, error, entidad=getattr(self, 'entidad', None))
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()
            return
        from .levels import load

        catalogo = load(documento)
        if self.sin_dialogos:
            lista, datos = F.campos(self.modelo, catalogo)
            self.preguntar(lista, datos, self._aceptar_basicos)
            return
        try:
            ficha, leer = F.formulario(self.ctx, self.modelo)
            if ficha.exec() == 1:
                self._aplicar(leer())
            else:
                self.ctx.finish()
        except ERRORES_DATOS as error:
            registrar(self.name, error, entidad=getattr(self, 'entidad', None))
            self.ctx.echo(f"{self.name}: {error}")
            self.ctx.finish()

    def _aceptar_basicos(self, valores):
        self.preparado = F.aplicar_campos(self.modelo, valores)
        if self.preparado["mode"] != "manual":
            self._aplicar(C.resolver(self.preparado))
            return
        facetas = self.preparado.get("manual_facets") or []
        self.preguntar(
            [Campo("cantidad", "Número de paños manuales", "entero", minimo=1, maximo=100)],
            {"cantidad": max(1, len(facetas))},
            self._preguntar_manuales,
        )

    def _preguntar_manuales(self, valores):
        campos, datos, self.facetas = F.campos_manuales(self.preparado, valores["cantidad"])
        self.preguntar(campos, datos, self._aceptar_manuales)

    def _aceptar_manuales(self, valores):
        preparado = F.aplicar_manuales(self.preparado, valores, self.facetas)
        self._aplicar(C.resolver(preparado))

    def _aplicar(self, modelo):
        from core.actions import EraseCommand

        from .transactions import SafeArchitecturalCommand as CompositeCommand
        from .transactions import apply_architectural_change

        if self.existente:
            cambio = CAD.editar(self.entidad, modelo)
        elif self.entidad is not None:
            cambio = CompositeCommand(
                "ARQ convertir contorno en cubierta",
                [EraseCommand(self.contornos_fuente or [self.entidad]), CAD.crear(modelo)],
            )
        else:
            # Contorno construido desde los muros exteriores: no hay polilínea
            # dibujada que retirar; solo se crea la cubierta.
            cambio = CAD.crear(modelo)
        apply_architectural_change(self.ctx, cambio, kind="roof")
        self.ctx.echo("Cubierta creada o editada: planta y sólido comparten la solución.")
        self.ctx.finish()


class CubiertaTexto(PreguntasTexto, CubiertaTool):
    name = "-CUBIERTAARQ"
    sin_dialogos = True


class CubEditarTool(CubiertaTool):
    name = "CUBEDIT"

    def selection_prompt(self):
        return "Designe la cubierta existente o una de sus entidades derivadas:"

    def _preparar_fuente(self, documento, entidades):
        super()._preparar_fuente(documento, entidades)
        if not self.existente:
            raise ValueError("CUBEDIT edita una cubierta existente; créela antes con CUBIERTAARQ")


class CubEditarTexto(PreguntasTexto, CubEditarTool):
    name = "-CUBEDIT"
    sin_dialogos = True


class CubCsvTool(PreguntasTexto, Tool):
    name = "CUBCSV"
    wants_selection = True

    def start(self):
        self.name = type(self).name

    def selection_prompt(self):
        return "Designe la cubierta cuyo cuadro de superficies quiere guardar:"

    def on_selection(self, entidades):
        from .arq_properties import resolve_arch_entity

        documento = require_document(self.ctx)
        fuentes = {}
        for seleccionada in entidades:
            fuente, _motivo = resolve_arch_entity(documento, seleccionada)
            if fuente is not None and (metadata(fuente) or {}).get("kind") == "roof":
                fuentes[fuente.dxf.handle] = fuente
        if len(fuentes) != 1:
            self.ctx.echo("CUBCSV: designe una única cubierta existente.")
            self.ctx.finish()
            return
        self.entidad = next(iter(fuentes.values()))
        try:
            self.modelo = CAD.leer(self.entidad)
        except ERRORES_DATOS as error:
            registrar(self.name, error, entidad=self.entidad)
            self.ctx.echo(f'{self.name}: {error}')
            self.ctx.finish()
            return
        self.preguntar(
            [Campo("path", "Ruta escrita del CSV de superficies")], {"path": ""}, self._guardar
        )

    def _guardar(self, valores):
        from pathlib import Path

        from .cubiertas_representacion import escribir_csv

        ruta = Path(valores["path"])
        if ruta.suffix.lower() != ".csv":
            raise ErrorValidacionCampo("Indique una ruta que termine en .csv", clave="path")
        try:
            escribir_csv(self.modelo, ruta)
        except OSError as error:
            # La selección y las respuestas siguen siendo válidas: solo se pide otra ruta.
            raise ErrorValidacionCampo(
                "No se pudo guardar el CSV: " + str(error), clave="path"
            ) from error
        except ERRORES_DATOS as error:
            registrar(self.name, error, entidad=self.entidad)
            raise ValueError("No se pudo preparar el cuadro: " + str(error)) from error
        self.ctx.echo("Cuadro de superficies guardado en " + str(ruta))
        self.ctx.finish()


class CubCsvTexto(CubCsvTool):
    name = "-CUBCSV"
    sin_dialogos = True
