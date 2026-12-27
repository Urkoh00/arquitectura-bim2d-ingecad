# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: configuración, catálogo y niveles por texto; los cambios usan las órdenes existentes.
from copy import deepcopy
from pathlib import Path
import uuid

from tools.base import Tool
from .linea_campos import Campo, ContextoLinea, PreguntasTexto
from .linea_fichas import perfil_termico as _perfil_termico, medida, opcion, texto
from .compat import require_document
from .incidencias_ejecucion import primero

NOMBRES_CONFIGURACION = ("PARAMETROSARQ", "PROYECTOARQ", "USOSARQ", "TIPOSMURO", "NIVELES", "NIVELASIGNAR")


def campos_parametros(valores):
    etiquetas = {
        "thickness": "Espesor",
        "height": "Altura",
        "base": "Cota base",
        "reference": "Referencia",
        "name": "Nombre",
        "type_name": "Tipo BIM",
        "material": "Material",
        "level": "Nivel",
        "shape": "Sección",
        "width": "Anchura",
        "depth": "Fondo",
        "radius": "Radio",
        "rotation": "Giro",
        "sill": "Antepecho",
        "wall_category": "Categoría",
        'cover': 'Partición de recubrimiento',
        'cover_type': 'Tipo de partición (vacío: espesor manual)',
        'cover_material': 'Material de partición',
        'insulation_mode': 'Aislamiento del pilar',
        'insulation_thickness': 'Espesor de aislamiento',
        'insulation_material': 'Material del aislamiento',
        'top_offset': 'Cara superior sobre el nivel',
        'slab_kind': 'Clase',
        'roof_mode': 'Cubierta por defecto',
        'base_offset': 'Cota de aleros sobre el nivel',
        'slope': 'Pendiente inclinada (tanto por uno)',
        'overhang': 'Vuelo inclinada',
        'flat_thickness': 'Espesor plana',
        'flat_overhang': 'Vuelo plana',
    }
    campos = []
    planos = {}
    for grupo, titulo in [
        ("wall", "Muros"),
        ("column", "Pilares"),
        ("door", "Puertas"),
        ("window", "Ventanas"),
        ("slab", "Forjados"),
        ("roof", "Cubiertas"),
    ]:
        for clave, valor in valores[grupo].items():
            ruta = grupo + "." + clave
            planos[ruta] = valor
            etiqueta = titulo + ": " + etiquetas.get(clave, clave)
            if clave in ("thickness", "height", "width", "depth", "radius", "base", "sill", 'cover', 'insulation_thickness'):
                campos.append(
                    medida(ruta, etiqueta + " (m)", -1e6 if clave in ("base", "sill") else 0.0 if clave == 'cover' else 0.001,
                           cuando=(lambda _v: _perfil_termico()) if clave.startswith('insulation_') else None)
                )
            elif clave in ("top_offset", "base_offset"):
                campos.append(medida(ruta, etiqueta + " (m)", -1e6))
            elif clave in ("overhang", "flat_overhang"):
                campos.append(medida(ruta, etiqueta + " (m)", 0.0))
            elif clave in ("slope", "flat_thickness"):
                campos.append(medida(ruta, etiqueta + ("" if clave == "slope" else " (m)"), 0.001))
            elif clave == "slab_kind":
                from .slabs import KINDS
                campos.append(opcion(ruta, etiqueta, [(e, k) for k, (e, *_r) in KINDS.items()]))
            elif clave == "roof_mode":
                from .parameters_arq import MODOS_CUBIERTA
                campos.append(opcion(ruta, etiqueta, list(MODOS_CUBIERTA)))
            elif clave == "rotation":
                campos.append(
                    Campo(ruta, etiqueta + " (grados)", "angulo", minimo=-360.0, maximo=360.0)
                )
            elif clave == 'insulation_mode':
                from .recubrimientos_pilar import MODOS_AISLAMIENTO
                campos.append(opcion(ruta, etiqueta, list(MODOS_AISLAMIENTO), lambda _v: _perfil_termico()))
            elif clave == "reference":
                campos.append(
                    opcion(
                        ruta,
                        etiqueta,
                        [("Eje", "eje"), ("Izquierda", "izquierda"), ("Derecha", "derecha")],
                    )
                )
            elif clave == "shape":
                campos.append(
                    opcion(
                        ruta,
                        etiqueta,
                        [
                            ("Rectangular", "rect"),
                            ("Circular", "circ"),
                            ("Hexagonal", "hex"),
                            ("Octogonal", "oct"),
                        ],
                    )
                )
            else:
                campos.append(texto(ruta, etiqueta,
                              (lambda _v: _perfil_termico()) if clave.startswith('insulation_') else None))
    general = valores["general"]
    from .vistas_arq import RELLENOS, GAMA, GROSORES
    for clave in ("escala", "precision_medidas", "usar_usos", "cota_minima", "norte", "armarios_superficie_util",
                  "vista_relleno", "vista_color", "grosor_corte", "grosor_tierra", "grosor_visto"):
        planos["general." + clave] = general[clave]
    campos.extend(
        [
            opcion("general.escala", "Escala de documentación", [("1:20", 20), ("1:25", 25), ("1:50", 50)]),
            opcion("general.precision_medidas", "Precisión de las medidas", [("Centímetros", "cm"), ("Milímetros", "mm")]),
            Campo("general.usar_usos", "Trabajar con usos de recinto", "logico"),
            medida("general.cota_minima", "Cota mínima (m)", 0.0, 10.0),
            Campo(
                "general.norte",
                "Norte (grados, horario desde +Y)",
                "angulo",
                minimo=-360.0,
                maximo=360.0,
            ),
            opcion(
                "general.armarios_superficie_util",
                "Armarios en superficie útil",
                [("Computan", "computan"), ("Descuentan", "descuentan")],
            ),
            opcion("general.vista_relleno", "Relleno de lo cortado en secciones",
                   [(n, v) for v, n in RELLENOS.items()]),
            opcion("general.vista_color", "Gris del relleno", list(GAMA)),
            opcion("general.grosor_corte", "Grosor de lo cortado (mm)",
                   [(f"{x:g}".replace(".", ","), x) for x in GROSORES]),
            opcion("general.grosor_tierra", "Grosor de la línea de tierra (mm)",
                   [(f"{x:g}".replace(".", ","), x) for x in GROSORES]),
            opcion("general.grosor_visto", "Grosor de lo visto (mm)",
                   [(f"{x:g}".replace(".", ","), x) for x in GROSORES]),
        ]
    )
    from .materiales_constructivos import nombres, ETIQUETAS
    from dataclasses import replace
    from .he_fichas import campos_proyecto
    for campo in campos_proyecto():
        ruta = 'general.' + campo.clave
        planos[ruta] = general.get(campo.clave)
        campos.append(replace(campo, clave=ruta))
    clases = valores['general'].get('materiales_constructivos', {})
    for nombre in nombres(valores):
        ruta = 'materiales.' + nombre
        planos[ruta] = clases.get(nombre, '')
        campos.append(opcion(ruta, 'Clase constructiva de ' + nombre, list(ETIQUETAS), lambda _v: _perfil_termico()))
    return campos, planos


class ConfiguracionTexto(PreguntasTexto, Tool):
    def start(self):
        from .parameters_arq import load_defaults

        self.name = type(self).name
        self._campos_texto = None
        self.ctx = ContextoLinea(self.ctx)
        self._configuracion = load_defaults(require_document(self.ctx))
        if self.orden_original == "PARAMETROSARQ":
            campos, valores = campos_parametros(self._configuracion)
            self.preguntar(campos, valores, self._guardar_parametros)
        elif self.orden_original == "PROYECTOARQ":
            self._preguntar_proyecto()
        elif self.orden_original == "USOSARQ":
            self._preguntar_usos()
        elif self.orden_original == "TIPOSMURO":
            self._preguntar_tipos()
        elif self.orden_original == "NIVELES":
            self._preguntar_niveles()
        else:
            self.prompt("-NIVELASIGNAR: seleccione fuentes BIM y confirme con Intro:")

    def _guardar_parametros(self, valores):
        from .parameters_arq import guardar_parametros

        nuevo = deepcopy(self._configuracion)
        for ruta, valor in valores.items():
            grupo, clave = ruta.split(".", 1)
            if grupo == 'materiales':
                clases = nuevo['general'].setdefault('materiales_constructivos', {})
                if valor:
                    clases[clave] = valor
                else:
                    clases.pop(clave, None)
            else:
                if ruta in ("general.zona_cte", "general.severidad_verano"):
                    from .datos_partida import marcar_manual
                    marcar_manual(nuevo["general"], **{("zona" if clave == "zona_cte" else "severidad"): valor})
                nuevo[grupo][clave] = valor
        guardar_parametros(self.ctx, nuevo)
        self.ctx.finish()

    def _preguntar_proyecto(self):
        from . import datos_partida as DP
        from . import zonas_climaticas as Z
        from .higrotermia import ZONAS

        general = self._configuracion["general"]
        sitio = DP.emplazamiento(general)
        valores = deepcopy(self._configuracion["usos"])
        valores["carga_dbhe"] = valores.get("carga_dbhe") or "media"
        valores["horario_dbhe"] = str(valores.get("horario_dbhe") or "12")
        valores.update(provincia=sitio["provincia"], municipio=sitio["municipio"],
                       altitud=sitio["altitud"] if sitio["altitud"] is not None else 0.0,
                       manual=sitio["origen_zona"] == "manual",
                       zona=general.get("zona_cte") or "C", verano=general.get("severidad_verano"),
                       norte=general.get("norte", 0.0))
        a_mano = lambda v: bool(v["manual"])
        campos = [
            opcion("provincia", "Provincia (Anejo B del DB-HE)",
                   [("Sin indicar", "")] + [(p, p) for p in Z.provincias()]),
            texto("municipio", "Municipio (radón del DB-HS 6; en Extremadura, también la zona climática)"),
            medida("altitud", "Altitud sobre el nivel del mar (m)", -500.0, 4000.0,
                   cuando=lambda v: bool(v["provincia"])),
            Campo("manual", "Fijar la zona a mano (documento reconocido autonómico)", "logico"),
            opcion("zona", "Zona de invierno", [("α" if z == "alfa" else z, z) for z in ZONAS], a_mano),
            opcion("verano", "Severidad de verano",
                   [("Sin fijar", None)] + [(str(n), n) for n in range(1, 5)], a_mano),
            Campo("norte", "Norte (grados, horario desde +Y)", "angulo", minimo=-360.0, maximo=360.0),
        ] + self._campos_usos()
        self.preguntar(campos, valores, self._guardar_proyecto)

    def _guardar_proyecto(self, valores):
        from .datos_partida import aplicar
        from .parameters_arq import guardar_parametros
        from .proyecto_arq import resumen

        usos = {k: valores[k] for k in ("tipo_edificio_cee", "uso_dbhe", "carga_dbhe",
                                         "horario_dbhe", "uso_dbsi")}
        if usos["uso_dbhe"] == "residencial privado":
            usos.update(carga_dbhe="", horario_dbhe="")
        try:
            nuevo = aplicar(self._configuracion, provincia=valores["provincia"],
                            municipio=valores["municipio"],
                            altitud=valores["altitud"] if valores["provincia"] else None,
                            zona_manual=valores["zona"] if valores["manual"] else None,
                            severidad_manual=valores["verano"] if valores["manual"] else None,
                            norte=valores["norte"], usos=usos)
        except ValueError as error:
            self.ctx.echo(f"-PROYECTOARQ: {error}")
            self.ctx.finish()
            return
        guardar_parametros(self.ctx, nuevo)
        resumen(self.ctx, nuevo)
        self.ctx.finish()

    def _campos_usos(self):
        from .parameters_arq import TIPOS_EDIFICIO_CEE
        from .bim_dialogs import CEE_NAMES

        otros = lambda v: v["uso_dbhe"] == "otros usos"
        return [
            opcion(
                "tipo_edificio_cee",
                "Tipo de edificio del certificado",
                [(CEE_NAMES.get(t, t), t) for t in TIPOS_EDIFICIO_CEE],
            ),
            opcion(
                "uso_dbhe",
                "Uso DB-HE",
                [("Residencial privado", "residencial privado"), ("Otros usos", "otros usos")],
            ),
            opcion(
                "carga_dbhe",
                "Carga interna",
                [("Baja", "baja"), ("Media", "media"), ("Alta", "alta")],
                otros,
            ),
            opcion(
                "horario_dbhe", "Horario", [(n + " h", n) for n in ("8", "12", "16", "24")], otros
            ),
            texto("uso_dbsi", "Uso DB-SI / DB-SUA"),
        ]

    def _preguntar_usos(self):
        valores = deepcopy(self._configuracion["usos"])
        valores["carga_dbhe"] = valores.get("carga_dbhe") or "media"
        valores["horario_dbhe"] = str(valores.get("horario_dbhe") or "12")
        campos = self._campos_usos()
        self.preguntar(campos, valores, self._guardar_usos)

    def _guardar_usos(self, valores):
        from .parameters_arq import guardar_usos

        if valores["uso_dbhe"] == "residencial privado":
            valores.update(carga_dbhe="", horario_dbhe="")
        guardar_usos(self.ctx, valores)
        self.ctx.finish()

    def _preguntar_tipos(self):
        from .parameters_arq import layers_text, nuevo_tipo
        from .wall_categories import CATEGORIES

        tipos = self._configuracion["wall_types"]
        primero = tipos[0] if tipos else nuevo_tipo(tipos)
        valores = {
            "accion": "editar" if tipos else "crear",
            "anterior": tipos[0]["name"] if tipos else None,
            "nombre": primero["name"],
            "capas": layers_text(primero),
            "categoria": primero["wall_category"],
            "orden": primero.get("orden_capas"),
            "ruta": str(Path.cwd() / "tipos_muro.csv"),
        }
        editar = lambda v: v["accion"] in ("crear", "editar", "duplicar")
        elegir = lambda v: v["accion"] in ("editar", "eliminar", "duplicar")
        archivo = lambda v: v["accion"] in ("importar", "exportar")
        campos = [
            opcion(
                "accion",
                "Catálogo de muros",
                [
                    (t.capitalize(), t)
                    for t in ("listar", "crear", "editar", "duplicar", "eliminar", "importar", "exportar")
                ],
            ),
            opcion("anterior", "Tipo existente", [(t["name"], t["name"]) for t in tipos], elegir),
            texto("nombre", "Nombre del tipo", editar),
            texto("capas", "Capas en el orden del tipo (espesor material + ...)", editar),
            opcion("categoria", "Categoría", CATEGORIES, editar),
            opcion("orden", "Orden de capas", [
                ("Anterior sin revisar", None), ("Fuera-dentro", "exterior-interior"),
                ("Cara dibujada", "cara-dibujada")
            ], lambda v: editar(v) and _perfil_termico()),
            texto("ruta", "Ruta del CSV", archivo),
        ]

        def cambiar(clave, valor, datos):
            if clave == "categoria" and datos.get("orden") is not None:
                datos["orden"] = "cara-dibujada" if valor == "particion" else "exterior-interior"
            if clave == "accion" and valor == "crear":
                tipo = nuevo_tipo(tipos)
                datos.update(nombre=tipo["name"], capas=layers_text(tipo), categoria=tipo["wall_category"],
                             orden=tipo.get("orden_capas"))
            if clave == "anterior":
                tipo = next((t for t in tipos if t["name"] == valor), None)
                if tipo is None:
                    raise ValueError("Seleccione un tipo existente")
                if datos["accion"] == "duplicar":
                    tipo = nuevo_tipo(tipos, tipo)
                datos.update(
                    nombre=tipo["name"], capas=layers_text(tipo), categoria=tipo["wall_category"],
                    orden=tipo.get("orden_capas")
                )

        self.preguntar(campos, valores, self._guardar_tipos, cambiar)

    def _guardar_tipos(self, valores):
        from . import parameters_arq as P

        accion = valores["accion"]
        if accion in ("listar", "importar", "exportar"):
            if accion == "listar":
                P.tipos_muro(self.ctx)
            else:
                P.tipos_muro(self.ctx, accion, valores["ruta"])
            self.ctx.finish()
            return
        tipos = deepcopy(self._configuracion["wall_types"])
        anterior = next((t for t in tipos if t["name"] == valores["anterior"]), None)
        if accion in ("editar", "eliminar", "duplicar") and anterior is None:
            raise ValueError("Seleccione un tipo existente")
        if accion == "eliminar":
            tipos.remove(anterior)
        else:
            tipo = P.parse_type(valores["nombre"] + " = " + valores["capas"])
            tipo = P.normalise_type({**tipo, "wall_category": valores["categoria"]})
            if valores.get("orden") is None:
                tipo.pop("orden_capas", None)
            else:
                tipo["orden_capas"] = valores["orden"]
            if accion == "editar":
                tipos[tipos.index(anterior)] = tipo
            else:
                tipos.append(tipo)
        P.guardar_tipos(self.ctx, tipos)
        self.ctx.finish()

    def _preguntar_niveles(self):
        from .levels import load

        self._catalogo = load(require_document(self.ctx))
        niveles = self._catalogo["levels"]
        activo = primero((n for n in niveles if n["id"] == self._catalogo["active"]), "el nivel no figura en el catálogo de niveles")
        datos = {
            "accion": "editar",
            "nivel": activo["id"],
            "nombre": activo["name"],
            "cota": activo["elevation"],
            "forjado": activo.get("slab_thickness", 0.0),
            "activar": False,
            "estado": "on",
            "valor": True,
            "sobre": 2, "bajo": 0, "altura_libre": 2.70, "altura_sotano": 2.50, "canto": 0.30,
            "cubierta": True,
        }
        elegir = lambda v: v["accion"] not in ("crear", "generar")
        editar = lambda v: v["accion"] in ("crear", "editar")
        estado = lambda v: v["accion"] == "estado"
        generar = lambda v: v["accion"] == "generar"
        campos = [
            opcion(
                "accion",
                "Niveles",
                [
                    (t.capitalize(), t)
                    for t in ("listar", "crear", "editar", "eliminar", "activo", "estado", "generar")
                ],
            ),
            opcion("nivel", "Nivel existente", [(n["name"], n["id"]) for n in niveles], elegir),
            texto("nombre", "Nombre del nivel", editar),
            medida("cota", "Cota nominal (m)", -1e6, 1e6, cuando=editar),
            medida("forjado", "Espesor genérico del forjado (m; 0 = sin definir)", 0.0, 100.0,
                   cuando=editar),
            Campo("activar", "Dejar este nivel activo", "logico", cuando=editar),
            opcion(
                "estado",
                "Estado de sus capas",
                [("Encendido", "on"), ("Inutilizado", "frozen"), ("Bloqueado", "locked")],
                estado,
            ),
            Campo("valor", "Activar ese estado", "logico", cuando=estado),
            Campo("sobre", "Plantas sobre rasante, con la baja", "entero", minimo=1, maximo=60, cuando=generar),
            Campo("bajo", "Sótanos", "entero", minimo=0, maximo=10, cuando=generar),
            medida("altura_libre", "Altura libre (m)", 0.01, 100.0, cuando=generar),
            medida("altura_sotano", "Altura libre de los sótanos (m)", 0.01, 100.0, cuando=generar),
            medida("canto", "Canto del forjado (m)", 0.01, 10.0, cuando=generar),
            Campo("cubierta", "Añadir el nivel de la cubierta", "logico", cuando=generar),
        ]

        def cambiar(clave, valor, valores):
            if clave == "accion" and valor == "crear":
                valores.update(
                    nombre=f"Nivel {len(niveles)}", cota=max(n["elevation"] for n in niveles) + 3.0,
                    forjado=0.0,
                )
            if clave == "nivel":
                nivel = primero((n for n in niveles if n["id"] == valor), "el nivel no figura en el catálogo de niveles")
                valores.update(nombre=nivel["name"], cota=nivel["elevation"],
                               forjado=nivel.get("slab_thickness", 0.0))

        self.preguntar(campos, datos, self._guardar_niveles, cambiar)

    def _guardar_niveles(self, valores):
        from .levels import apply
        from .level_layers import set_state

        accion = valores["accion"]
        if accion == "listar":
            for nivel in self._catalogo["levels"]:
                self.ctx.echo(f"{nivel['name']}: {nivel['elevation']:g} m")
        elif accion == "estado":
            set_state(self.ctx, valores["nivel"], valores["estado"], valores["valor"])
        elif accion == "generar":
            from .levels import combinar_generadas, generar_plantas

            nuevo = combinar_generadas(self._catalogo, generar_plantas(
                valores["sobre"], valores["bajo"], valores["altura_libre"], valores["canto"],
                cubierta=valores["cubierta"], altura_sotano=valores["altura_sotano"]))
            apply(self.ctx, nuevo)
            for nivel in nuevo["levels"]:
                self.ctx.echo(f"{nivel['name']}: {nivel['elevation']:g} m".replace(".", ","))
        else:
            datos = deepcopy(self._catalogo)
            nivel = next((n for n in datos["levels"] if n["id"] == valores["nivel"]), None)
            if accion != "crear" and nivel is None:
                raise ValueError("El nivel seleccionado es inexistente")
            if accion == "crear":
                nivel = {
                    "id": uuid.uuid4().hex,
                    "name": valores["nombre"],
                    "elevation": valores["cota"],
                }
                datos["levels"].append(nivel)
            elif accion == "editar":
                nivel.update(name=valores["nombre"], elevation=valores["cota"])
            if accion in ("crear", "editar"):
                if valores.get("forjado"):
                    nivel["slab_thickness"] = valores["forjado"]
                else:
                    nivel.pop("slab_thickness", None)
            elif accion == "eliminar":
                datos["levels"].remove(nivel)
                if datos["active"] == nivel["id"]:
                    datos["active"] = datos["levels"][0]["id"] if datos["levels"] else None
            if accion == "activo" or (accion in ("crear", "editar") and valores["activar"]):
                datos["active"] = nivel["id"]
            apply(self.ctx, datos)
        self.ctx.finish()

    def on_selection(self, entidades):
        from .levels import load

        self._seleccion = list(entidades)
        datos = load(require_document(self.ctx))
        campos = [
            opcion("nivel", "Nivel de destino", [(n["name"], n["id"]) for n in datos["levels"]]),
            Campo("conservar", "Conservar cota absoluta", "logico"),
        ]
        self.preguntar(campos, {"nivel": datos["active"], "conservar": True}, self._asignar_nivel)

    def _asignar_nivel(self, valores):
        from .levels import assign

        assign(self.ctx, self._seleccion, valores["nivel"], valores["conservar"])
        self.ctx.finish()


def crear_variantes_configuracion():
    return {
        "-"
        + nombre: type(
            nombre.title() + "PorLinea",
            (ConfiguracionTexto,),
            {
                "name": "-" + nombre,
                "orden_original": nombre,
                "wants_selection": nombre == "NIVELASIGNAR",
                "__module__": __name__,
            },
        )
        for nombre in NOMBRES_CONFIGURACION
    }

perfil_termico = _perfil_termico
