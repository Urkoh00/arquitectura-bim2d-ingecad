# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: rutas y conflictos por texto para exportar, sincronizar, importar y consultar la ayuda.
import json
from pathlib import Path

from tools.base import Tool

from .compat import require_document
from .linea_campos import Campo, ContextoLinea, ErrorValidacionCampo, PreguntasTexto
from .linea_fichas import opcion, texto

NOMBRES_ARCHIVOS = ("EXPORTARBIM", "SINCRONIZARARQ", "BIBLIOTECAHE", "AYUDAARQ", "ARQIMPORTAPLANTAGEN")


class ArchivoTexto(PreguntasTexto, Tool):
    def start(self):
        self.name = type(self).name
        self.ctx = ContextoLinea(self.ctx)
        self._campos_texto = None
        if self.orden_original == "AYUDAARQ":
            from . import version_actual
            from .ayuda import mostrar_ayuda

            mostrar_ayuda(self.ctx, version_actual())
            self.ctx.finish()
        elif self.orden_original == "EXPORTARBIM":
            documento = require_document(self.ctx)
            from .bim_export import SALIDAS, salida_preferida

            ruta = Path(getattr(documento, "path", "") or "arquitectura.dxf").with_suffix("")
            from .integrity import audit

            self._problemas = audit(documento.doc)
            from .integrity import document_problems

            problemas_documento = document_problems(self._problemas)
            if problemas_documento:
                self.ctx.echo(type(self).name + ': ' + problemas_documento[0]['text'])
                self.ctx.finish()
                return
            campos = [opcion("salida", "Qué se exporta", [(rotulo, clave) for clave, (rotulo, _e) in SALIDAS.items()]),
                      texto("ruta", "Archivo de destino"),
                      texto("familias", "Familias (todas, o separadas por comas: muros, estructura, "
                            "carpinteria, forjados, cubiertas, escaleras, recintos, instalaciones, "
                            "mobiliario, plantas)")]
            if int(documento.doc.header.get('$INSUNITS', 0)) == 4:
                campos.append(Campo('escalar_mm',
                                    'Confirmar escalado ×0,001 y exportar una copia en metros',
                                    'logico'))
            from . import perfiles

            if perfiles.incluye(perfiles.perfil_activo(), perfiles.TERMICO):
                campos.append(Campo('ifc_energia', 'Límites de espacio y datos térmicos IFC (experimental)',
                                    'logico', cuando=lambda valores: valores['salida'] != 'arqbim'))
            if self._problemas:
                for problema in self._problemas:
                    self.ctx.echo(problema["text"])
                campos.append(
                    Campo("continuar", "Exportar omitiendo los elementos con problemas", "logico")
                )
            self.preguntar(campos, {"salida": salida_preferida(), "ruta": str(ruta), "familias": "todas",
                                    "continuar": False, "ifc_energia": False}, self._exportar)
        elif self.orden_original == "ARQIMPORTAPLANTAGEN":
            self.preguntar([texto("ruta", "Archivo JSON de planta")], {"ruta": ""},
                           self._importar_planta)
        elif self.orden_original == "SINCRONIZARARQ":
            self.preguntar([texto("ruta", "Archivo .arqcambios")], {"ruta": ""}, self._leer_cambios)
        else:
            campos = [
                opcion(
                    "accion",
                    "Biblioteca térmica",
                    [(t.capitalize(), t) for t in ("estado", "descargar", "importar", "buscar", "u",
                                                   "he", "zona", "verano", "envolvente")],
                ),
                texto("ruta", "Ruta del catálogo o del CSV",
                      lambda v: v["accion"] in ("importar", "envolvente")),
                texto("consulta", "Texto, composición o zona",
                      lambda v: v["accion"] in ("buscar", "u", "he", "zona")),
                opcion(
                    "posicion",
                    "Posición de la composición",
                    [("Vertical", ""), ("Techo", "techo"), ("Suelo", "suelo")],
                    lambda v: v["accion"] in ("u", "he"),
                ),
            ]
            self.preguntar(
                campos,
                {"accion": "estado", "ruta": "", "consulta": "", "posicion": ""},
                self._biblioteca,
            )

    def _importar_planta(self, valores):
        from .importar_plantagen import importar_archivo

        if not valores['ruta'].strip():
            raise ValueError('Indique la ruta del JSON')
        importar_archivo(self.ctx, valores['ruta'])
        self.ctx.finish()

    def _exportar(self, valores):
        from .bim_export import exportar_bim, recordar_salida
        from .integrity import highlight

        if self._problemas and not valores["continuar"]:
            highlight(self.ctx, [h for problema in self._problemas for h in problema["handles"]])
            self.ctx.echo(
                "EXPORTARBIM cancelado: quedan seleccionados los elementos con problemas."
            )
            self.ctx.finish()
            return
        if not valores["ruta"].strip():
            raise ValueError("Indique un archivo de destino")
        from .familias_exportacion import CLAVES, leer as leer_familias

        familias = leer_familias(valores.get("familias") or "todas")
        try:
            resultado = exportar_bim(self.ctx, valores["ruta"], escalar_mm=valores.get("escalar_mm", False), salida=valores["salida"],
                         ifc_energia=valores.get('ifc_energia', False),
                         familias=None if set(familias) == set(CLAVES) else familias)
            if resultado is not None:
                recordar_salida(valores["salida"])
        except OSError as error:
            self.ctx.echo("EXPORTARBIM: " + str(error))
            self.ctx.finish()
            return
        self.ctx.finish()

    def _biblioteca(self, valores):
        from .biblioteca_termica import biblioteca_he

        accion = valores["accion"]
        if accion in ("importar", "envolvente"):
            if not valores["ruta"].strip():
                raise ValueError("Indique la ruta")
            biblioteca_he(self.ctx, accion, valores["ruta"])
        elif accion in ("buscar", "u", "he", "zona"):
            consulta = valores["consulta"]
            if accion in ("u", "he") and valores["posicion"]:
                consulta += " / " + valores["posicion"]
            biblioteca_he(self.ctx, accion, *([consulta] if consulta.strip() else []))
        elif accion == "verano":
            biblioteca_he(self.ctx, accion)
        else:
            biblioteca_he(self.ctx)
        self.ctx.finish()

    def _leer_cambios(self, valores):
        from .roundtrip import leer_cambios, snapshot

        if not valores["ruta"].strip():
            raise ErrorValidacionCampo("Indique un archivo de cambios", clave="ruta")
        try:
            self._cambios, conflictos = leer_cambios(
                valores["ruta"], require_document(self.ctx).doc
            )
        except (ValueError, KeyError, TypeError, OSError, UnicodeError) as error:
            raise ErrorValidacionCampo(str(error), clave="ruta") from error
        actual = snapshot(require_document(self.ctx).doc)
        campos = []
        decisiones = {}
        por_identidad = {c["id"]: c for c in self._cambios["changes"]}
        for identidad, motivo in conflictos.items():
            self.ctx.echo(identidad + ": " + motivo)
            if identidad in por_identidad:
                cambio = por_identidad[identidad]
                registro = actual["records"].get(identidad, {})
                for clave, pareja in cambio["fields"].items():
                    self.ctx.echo(
                        clave
                        + ": "
                        + json.dumps(
                            [pareja["old"], registro.get(clave), pareja["new"]], ensure_ascii=False
                        )
                    )
            else:
                self.ctx.echo(json.dumps(self._cambios["catalog"], ensure_ascii=False))
            opciones = [("Conservar IngeCAD", "keep")]
            if identidad == "catalog" or identidad in actual["records"]:
                opciones.append(("Aplicar IngeTrazo", "apply"))
            campos.append(opcion(identidad, "Decisión para " + identidad, opciones))
            decisiones[identidad] = "keep"
        self.preguntar(campos, decisiones, self._sincronizar)

    def _sincronizar(self, decisiones):
        from .roundtrip import terminar_sincronizacion

        terminar_sincronizacion(self.ctx, self._cambios, decisiones)
        self.ctx.finish()


def crear_variantes_archivos():
    return {
        "-"
        + nombre: type(
            nombre.title() + "PorLinea",
            (ArchivoTexto,),
            {"name": "-" + nombre, "orden_original": nombre, "__module__": __name__},
        )
        for nombre in NOMBRES_ARCHIVOS
    }
