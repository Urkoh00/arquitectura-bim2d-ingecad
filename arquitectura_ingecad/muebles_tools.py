# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: BLOQUE y su variante textual comparten catálogo, validación y creación nativa.
from tools.base import Tool
from .incidencias_ejecucion import ERRORES_ORDEN, registrar

from . import muebles, muebles_catalogo
from .compat import require_document
from .linea_campos import numero
from .incidencias_ejecucion import primero


# Se conservan los seis primeros números para los recorridos de órdenes vigentes.
ORDEN_TIPOS = ("sofa_2", "mesa_comedor", "silla", "cama_doble", "lavabo", "inodoro")
ORDEN_TIPOS += tuple(
    tipo for tipo in muebles_catalogo.tipos() if tipo not in ORDEN_TIPOS
)
CAMPOS = {
    "ancho": "width",
    "fondo": "depth",
    "alto": "height",
    "giro": "rotation",
    "cota": "base",
    "punto": "punto_insercion",
    "sillas": "chairs",
    "modulos": "modules",
    "planta": "level_id",
    "montaje": "level_offset",
    "asiento": "asiento_altura",
    "borde": "lavabo_altura",
    "diametro": "diametro_barra",
    "inclinacion": "inclinacion",
    "lado": "lado",
    "longitud": "longitud",
}


def _tipo_catalogo(entrada):
    texto = entrada.strip().casefold()
    if texto.isdigit() and 1 <= int(texto) <= len(ORDEN_TIPOS):
        tipo = ORDEN_TIPOS[int(texto) - 1]
    else:
        tipo = next(
            (
                tipo
                for tipo in ORDEN_TIPOS
                if texto
                in (tipo, muebles_catalogo.definicion(tipo)["name"].casefold())
            ),
            None,
        )
    return tipo


class BloqueTool(Tool):
    name = "BLOQUE"
    solo_texto = False

    def start(self):
        from .levels import load
        from .bim_dialogs import available

        self.name = type(self).name
        self.valores = muebles_catalogo.definicion("sofa_2")
        catalogo = load(require_document(self.ctx))
        nivel = primero((n for n in catalogo["levels"] if n["id"] == catalogo["active"]), "el nivel no figura en el catálogo de niveles")
        self.valores.update(
            base=nivel["elevation"],
            level_id=nivel["id"],
            level=nivel["name"],
            level_offset=0.0,
        )
        self.elegido = False
        self.terminada = False
        self.pendiente = None
        self.repetir = False
        self.por_cara = False
        self.guia_pared = None
        self.separacion = 0.0
        self._cache_simbolo = None
        from .double_click import preset
        tomado = preset('BLOQUE')
        if tomado:
            self.valores = muebles_catalogo.validar(tomado)
            self.elegido = True
            self._pregunta()
            return
        if not self.solo_texto and available(self.ctx):
            self._ficha()
        else:
            self._catalogo()

    def _catalogo(self):
        self.ctx.echo("BLOQUE — biblioteca paramétrica de amueblado:")
        for indice, tipo in enumerate(ORDEN_TIPOS, 1):
            self.ctx.echo(
                f"  {indice} = {muebles_catalogo.definicion(tipo)['name']} ({tipo})"
            )
        self._pregunta()

    def _pregunta(self):
        if self.por_cara and self.guia_pared is None:
            self.prompt('BLOQUE: designe una cara longitudinal visible de pared '
                        'o [Libre/Ficha/Fin]:')
            return
        if self.valores.get("auto_recinto"):
            self.prompt(
                "BLOQUE: punto interior del recinto para amueblar según su uso o [Tipo/Fin]:"
            )
            return
        if self.elegido:
            datos = self.valores
            self.prompt(
                f"{datos['name']}: punto base ({datos['width']:g} × {datos['depth']:g} m; "
                f"giro {datos['rotation']:g}°) o [Tipo/Ancho/Fondo/Alto/Giro/Cota/Punto/"
                "Sillas/Modulos/Planta/Montaje/Longitud/Lado/Diametro/Asiento/Borde/"
                "Inclinacion/Cara/Libre/Separacion/Recinto/Ficha/Repetir/Ultimo/Fin]:"
            )
        else:
            self.prompt(
                "BLOQUE: elija tipo (número o identificador) o [Tipo/Ficha/Fin]:"
            )

    def _ficha(self):
        if self.solo_texto:
            self._catalogo()
            return
        from .muebles_ficha import formulario

        dialogo, leer = formulario(self.ctx, self.valores)
        controles = getattr(dialogo, '_arq', {})
        if 'modo_pared' in controles:
            controles['modo_pared'].setCurrentIndex(1 if self.por_cara else 0)
            controles['separacion_pared'].setValue(self.separacion)
        if not dialogo.exec():
            if not self.elegido:
                self.on_cancel()
            else:
                self._pregunta()
            return
        self.valores = muebles_catalogo.validar(leer())
        propiedad = getattr(dialogo, 'property', lambda _clave: None)('arq_colocacion_continua')
        if propiedad is not None:
            self.repetir = bool(propiedad)
        modo = getattr(dialogo, 'property', lambda _clave: None)('arq_por_cara')
        if modo is not None:
            self.por_cara = bool(modo)
            self.guia_pared = None
            self.separacion = float(dialogo.property('arq_separacion') or 0)
        self.elegido = True
        self._pregunta()

    def _elegir(self, entrada):
        tipo = _tipo_catalogo(entrada)
        if tipo is None:
            raise ValueError("Elija un tipo del catálogo")
        conservar = {
            clave: self.valores[clave]
            for clave in ("rotation", "base", "level_id", "level", "level_offset")
        }
        self.valores = {**muebles_catalogo.definicion(tipo), **conservar}
        self.elegido = True

    def _respuesta(self, campo, texto):
        if campo == 'separacion':
            import math
            valor = numero(texto, unidades=True)
            if not math.isfinite(valor) or valor < 0:
                raise ValueError('La separación debe ser finita y no negativa')
            self.separacion = valor
            return
        if campo == 'giro' and self.por_cara:
            raise ValueError('La cara determina el giro; elija Libre para girar manualmente')
        if campo == "tipo":
            self._elegir(texto)
        else:
            clave = CAMPOS[campo]
            if (
                clave == 'modules'
                and muebles_catalogo.limites_modulos(self.valores['furniture_type']) is None
            ):
                raise ValueError('Esta pieza no admite módulos editables')
            from .muebles_r52_tipos import EDITABLES, opciones

            if clave in EDITABLES and clave not in opciones(
                self.valores["furniture_type"]
            ):
                raise ValueError("El parámetro no corresponde a esta pieza: " + campo)
            if clave == "level_id":
                from .levels import load

                catalogo = load(require_document(self.ctx))
                nivel = next(
                    (
                        n
                        for n in catalogo["levels"]
                        if texto.casefold()
                        in (n["id"].casefold(), n["name"].casefold())
                    ),
                    None,
                )
                if nivel is None:
                    raise ValueError("Elija una planta existente")
                offset = self.valores.get("level_offset", 0)
                self.valores.update(
                    level_id=nivel["id"],
                    level=nivel["name"],
                    base=nivel["elevation"] + offset,
                )
                return
            if clave == "longitud":
                clave = (
                    "depth"
                    if self.valores["furniture_type"] == "barra_abatible"
                    else "width"
                )
            if clave == "lado":
                valor = texto.strip().casefold()
            elif clave == "punto_insercion":
                valor = (
                    texto.strip()
                    .casefold()
                    .replace("posterior", "superior")
                    .replace("anterior", "inferior")
                    .replace(" ", "_")
                )
            else:
                valor = numero(
                    texto,
                    unidades=clave
                    not in ("rotation", "inclinacion", "chairs", "modules"),
                    angular=clave in ("rotation", "inclinacion"),
                )
                if clave in ("chairs", "modules"):
                    if not valor.is_integer():
                        raise ValueError("La cantidad debe ser un entero")
                    valor = int(valor)
            candidata = {**self.valores, clave: valor}
            suelo = self.valores["base"] - self.valores.get("level_offset", 0)
            if clave == "level_offset":
                candidata["base"] = suelo + valor
            elif clave == "base":
                candidata["level_offset"] = valor - suelo
            self.valores = muebles_catalogo.validar(candidata)

    def on_option(self, texto):
        if self.terminada:
            return False
        entrada = str(texto).strip()
        partes = entrada.split(maxsplit=1)
        if not partes:
            self.on_enter()
            return True
        opcion = partes[0].casefold()
        try:
            if self.pendiente:
                self._respuesta(self.pendiente, entrada)
                self.pendiente = None
            elif opcion in ("fin", "cancelar"):
                self.on_cancel()
                return True
            elif opcion in ('cara', 'libre'):
                self.por_cara = opcion == 'cara'
                self.guia_pared = None
                self.valores['auto_recinto'] = False
            elif opcion == 'repetir':
                self.repetir = not self.repetir
                estado = 'activada' if self.repetir else 'desactivada'
                self.ctx.echo('Colocación continua ' + estado)
            elif opcion in ('ultimo', 'último'):
                from .muebles_preferencias import leer
                recientes = leer()['recientes']
                if not recientes:
                    raise ValueError('Todavía no hay tipos recientes')
                self._elegir(recientes[0])
            elif opcion == "recinto":
                self.por_cara = False
                self.guia_pared = None
                self.valores["auto_recinto"] = True
                self.elegido = True
            elif opcion == "ficha":
                self._ficha()
                return True
            elif opcion in ("tipo", "separacion", *CAMPOS):
                if len(partes) == 1:
                    self.pendiente = opcion
                    self.prompt("BLOQUE: indique " + opcion + ":")
                    return True
                self._respuesta(opcion, partes[1])
            elif not self.elegido or _tipo_catalogo(entrada) is not None or entrada.isdigit():
                self._elegir(entrada)
            else:
                return False
        except ValueError as error:
            self.ctx.echo(str(error))
        self._pregunta()
        return True

    def on_point(self, punto):
        if self.terminada:
            return
        if not self.elegido or self.pendiente:
            self._pregunta()
            return
        try:
            if self.valores.get("auto_recinto"):
                from .muebles_auto import amueblar

                informe = amueblar(self.ctx, punto)
                self.ctx.echo(f"Amueblado: {len(informe['colocadas'])} piezas.")
                for tipo, motivo in informe["omitidas"]:
                    self.ctx.echo(
                        muebles_catalogo.definicion(tipo)["name"] + ": " + motivo
                    )
                self.terminada = True
                self.ctx.finish()
                return
            if self.por_cara and self.guia_pared is None:
                from .muebles_pared import designar
                self.guia_pared = designar(self.ctx, self.ctx.services.pick_entity(punto))
                self._pregunta()
                return
            datos = self._colocacion(punto)
            muebles.insertar(self.ctx, datos['position'], datos)
            if self.guia_pared is not None:
                # Solo nuestra inserción renueva la revisión de la guía.
                self.guia_pared['revision'] = require_document(self.ctx).revision
        except ERRORES_ORDEN as error:
            registrar(self.name, error)
            if self.guia_pared is not None:
                documento = require_document(self.ctx)
                if (documento is not self.guia_pared['documento']
                        or documento.revision != self.guia_pared['revision']
                        or not self.guia_pared['entidad'].is_alive):
                    self.guia_pared = None
            self.ctx.echo(str(error))
            self._pregunta()
            return
        self.ctx.echo(self.valores["name"] + " insertado.")
        from .muebles_preferencias import registrar as registrar_preferencia
        if not registrar_preferencia(self.valores['furniture_type']):
            self.ctx.echo('Pieza insertada; no se pudieron guardar las preferencias de biblioteca')
        if self.repetir:
            self._pregunta()
        else:
            self.terminada = True
            self.ctx.finish()

    def wants_raw_text(self):
        return self.pendiente in ("tipo", "planta", "punto")

    def ortho_applies(self):
        return False

    def _colocacion(self, punto):
        if self.por_cara:
            from .muebles_pared import colocar
            if self.guia_pared is None:
                raise ValueError('Designe primero Cara')
            return colocar(self.ctx, self.guia_pared, self.valores, punto, self.separacion)
        return {**self.valores, 'position': list(punto[:2])}

    def preview_segments(self, cursor):
        if not self.elegido or self.terminada or self.valores.get("auto_recinto"):
            return []
        try:
            datos = self._colocacion(cursor)
        except ValueError:
            return []
        # La geometría local se conserva entre movimientos del ratón.
        from copy import deepcopy
        firma = {k: v for k, v in datos.items() if k not in ('position', 'rotation')}
        if self._cache_simbolo is None or self._cache_simbolo[0] != firma:
            self._cache_simbolo = (deepcopy(firma), muebles_catalogo.simbolo(datos))
        segmentos = []
        for trazo in self._cache_simbolo[1]:
            puntos = muebles.puntos_planta(datos, trazo["points"])
            if trazo["closed"]:
                puntos.append(puntos[0])
            segmentos.extend(zip(puntos, puntos[1:]))
        return segmentos

    def on_cancel(self):
        self.terminada = True
        self.ctx.finish()


class BloqueTextoTool(BloqueTool):
    name = "-BLOQUE"
    solo_texto = True
