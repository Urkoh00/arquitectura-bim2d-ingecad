# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: variantes -ORDEN; las preguntas de texto reutilizan los comandos geométricos nativos.
from copy import deepcopy

from .linea_campos import ContextoLinea, PreguntasTexto
from . import linea_fichas as F


class CreacionTexto(PreguntasTexto):
    """La misma instancia conserva referencias, cotas temporales y los handlers del original."""

    def start(self):
        self._campos_texto = None
        self.ctx = ContextoLinea(self.ctx)
        super().start()
        self.name = type(self).name
        self._configurar_texto()

    def _configurar_texto(self):
        familia = F.CREACION[self.orden_original]
        cambiar = None
        if familia == "muro":
            datos = {
                **self.bim,
                **{k: getattr(self, k) for k in ("thickness", "height", "base", "reference")},
            }
            campos, cambiar = F.campos_muro(self.ctx, datos)
        elif familia == "pilar":
            datos = deepcopy(self.values)
            datos["anchor"] = getattr(self, "anchor", 5)
            campos = F.campos_pilar(datos, self.orden_original == "PILAR", tipos=F.tipos_de_pilar(self.ctx), ctx=self.ctx)
        elif familia == "carpinteria":
            datos = deepcopy({**self.v, **self.bim})
            campos, cambiar = F.campos_carpinteria(self.ctx, datos)
        elif familia == "recinto":
            datos = dict(
                name=self.next_name or "",
                number=self.number or "",
                use=self.use,
                enclosure=self.enclosure,
                height=self.height,
                height_mode=self.height_mode,
                ceiling=self.ceiling,
                level=self.level,
                cte=deepcopy(self.cte),
            )
            campos, cambiar = F.campos_recinto(self.ctx, datos)
        else:
            datos = deepcopy(self.values)
            campos = {
                "forjado": F.campos_forjado,
                "armario": F.campos_armario,
                "rejilla": F.campos_rejilla,
            }[familia](datos)
        self.preguntar(campos, datos, self._aplicar_texto, cambiar)

    def _aplicar_texto(self, datos):
        familia = F.CREACION[self.orden_original]
        if familia == "muro":
            valores = F.normalizar_muro(self.ctx, datos)
            for clave in ("thickness", "height", "base", "reference"):
                setattr(self, clave, valores.pop(clave))
            if not valores.get("layers"):
                valores.pop("layers", None)
                self.bim.pop("layers", None)
            # La normalización retira claves al cambiar de modo o de tipo.
            # Un update conservaría las antiguas aunque ya no estén en valores.
            nivel = self.bim.get('level')
            self.bim = deepcopy(valores)
            if 'level' not in self.bim and nivel is not None:
                self.bim['level'] = nivel
            self.ctx.echo(f"Altura resultante: {self.height:g} m")
            self._reprompt()
        elif familia == "pilar":
            valores = F.normalizar_pilar(datos, tipos=F.tipos_de_pilar(self.ctx), ctx=self.ctx)
            anclaje = valores.pop("anchor", 5)
            if self.orden_original == "PILAR":
                self.anchor = anclaje
            self.values.update(valores)
            if self.orden_original == "PILAR":
                self._prompt()
            else:
                self.prompt("PILARESENEJES: primera esquina de zona o [Todos]:")
        elif familia == "carpinteria":
            self.apply_sheet(F.normalizar_carpinteria(datos))
            self._prompt()
        elif familia == "recinto":
            from . import cte_usos as CU

            valores = deepcopy(datos)
            valores["cte"].update({k[4:]: v for k, v in valores.items() if k.startswith("cte.")})
            valores["cte"] = CU.validate(valores["cte"])
            self.apply_sheet(valores)
            self._prompt()
        else:
            if familia == "rejilla":
                from . import grids

                grids.grid_geometry((0.0, 0.0), datos)
                grids.letter_index(datos["first_letter"])
            valores = F.normalizar_forjado(datos) if familia == "forjado" else deepcopy(datos)
            valores.pop("clear_holes", None)
            self.values = valores
            if familia == "armario":
                self.aplicar_opciones()
            if familia == "rejilla":
                self.prompt(
                    "EJES: origen de rejilla o [X intervalos/Y intervalos/Angulo grados/Suelto/Fin]:"
                )
            else:
                self._prompt()

    def on_option(self, texto):
        familia = F.CREACION[self.orden_original]
        palabras = ('ficha', 'dialogo', 'diálogo')
        if familia in ('carpinteria', 'recinto'):
            palabras += ('d',)
        hay_respuesta_pendiente = (
            getattr(self, 'pending', None)
            or getattr(self, 'choosing_type', False)
            or getattr(self, 'type_candidates', None) is not None
        )
        if (self._campos_texto is None and not hay_respuesta_pendiente
                and str(texto).casefold() in palabras):
            self._configurar_texto()
            return True
        return super().on_option(texto)


def crear_variantes(herramientas, comandos):
    variantes = {}
    # Las vistas ya preguntan por texto. Sus variantes usan el mismo flujo,
    # incluida la actualización selectiva; no abren ninguna ficha.
    for nombre in ('SECCIONARQ', 'ALZADOARQ', 'PERSPECTIVAARQ'):
        original = herramientas[nombre]
        variante = type(original.__name__ + 'PorLinea', (original,),
                        {'name': '-' + nombre, '__module__': __name__})
        variantes[variante.name] = variante
    for nombre in F.CREACION:
        original = herramientas[nombre]
        variante = type(
            original.__name__ + "PorLinea",
            (CreacionTexto, original),
            {"name": "-" + nombre, "orden_original": nombre, "__module__": __name__},
        )
        variantes[variante.name] = variante
    from .linea_configuracion import crear_variantes_configuracion

    variantes.update(crear_variantes_configuracion())
    from .linea_edicion import crear_variantes_edicion

    variantes.update(crear_variantes_edicion())
    from .linea_archivos import crear_variantes_archivos

    variantes.update(crear_variantes_archivos())
    from .linea_conversion import crear_variantes_conversion

    variantes.update(crear_variantes_conversion())
    return variantes
