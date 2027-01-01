# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: declara campos, variantes y magnitudes del modelo sin depender de un anfitrión.
from copy import deepcopy
from dataclasses import dataclass
from types import MappingProxyType

# Lista dimensional explícita: identificadores, conteos, pendientes, giros,
# vectores normales y datos que declaran mm o unidades físicas propias no cambian.
LONGITUDES = frozenset(
    [
        "he_voladizo_vuelo",
        "he_voladizo_separacion",
        "profundidad",
        "facet_sagitta",
        "paralelismo",
        "length",
        "width",
        "depth",
        "diameter",
        "height",
        "perimeter",
        "asiento_altura",
        "lavabo_altura",
        "diametro_barra",
        "thickness",
        "flat_thickness",
        "flat_overhang",
        "base",
        "elevation",
        "radius",
        "offset",
        "level_offset",
        "base_offset",
        "top_offset",
        "start_offset",
        "overhang",
        "sill",
        "leaf",
        "leaf2",
        "frame_width",
        "frame_depth",
        "leaf_thickness",
        "chord",
        "setback",
        "niche_depth",
        "handle_height",
        "fijo_inicio",
        "fijo_final",
        "fijo_superior",
        "lamas_ancho",
        "lamas_paso",
        "lamas_separacion",
        "aleta_inicio",
        "aleta_final",
        "aletas_espesor",
        "toldo_salida",
        "doble_frame_width",
        "doble_frame_depth",
        "tapajuntas_umbral",
        "tapajuntas_ancho",
        "tapajuntas_espesor",
        "proteccion_alto_cajon",
        "tamano_hoja",
        "altura_division",
        "longitud_maxima",
        "altura_puertas",
        "cover",
        "insulation_thickness",
        "insulation_resolved_thickness",
        "spacing_s",
        "spacing_d",
        "max_run",
        "ground_offset",
        "wall",
        "extension",
        "text_height",
        "dim_text_height",
        "text_size",
        "equidistancia",
        "z0",
        "z1",
        "z",
        "ancho",
        "fondo",
        "alto",
        "espesor",
        "radio",
        "altura",
        "longitud",
        "distancia",
        "separacion",
        "altura_libre",
        "ceiling_height",
        "ceiling_thickness",
        "cota_minima",
        "cota_maxima",
        "recorte_cercano",
        "rise",
        "going",
        "cabin_width",
        "cabin_depth",
        "cabin_height",
        "shaft_width",
        "shaft_depth",
        "door_width",
        "waist",
        "gap",
        "landing",
        "start_landing",
        "end_landing",
        "handrail_height",
        "handrail_extend",
        "kerb_height",
        "core",
        "module",
        "altura_ojo",
        "altura_objetivo",
        "ancho_marco",
        "alto_marco",
        "cercano",
        "alcance",
    ]
)
PUNTOS = frozenset(
    [
        "borde",
        "p",
        "q",
        "lado",
        "a",
        "b",
        "center",
        "position",
        "seed",
        "ref_vertex",
        "origin_xy",
        "objetivo_xy",
        "xy",
        "point",
        "points",
        "path",
        "polygon",
        "boundary",
        "islands",
        "outer",
        "holes",
        "drawn",
        "start",
        "end",
        "insert",
        "table_insert",
        "cuadro_insert",
    ]
)
# El desplazamiento del pilar respecto a sus dos ejes es un vector; el offset
# de una carpintería es una distancia. El contexto evita declarar ambos como punto.
PUNTOS_POR_CONTEXTO = frozenset({('grid_link', 'offset')})


def es_coordenada(clave, ruta=()):
    return clave in PUNTOS or bool(ruta and (ruta[-1], clave) in PUNTOS_POR_CONTEXTO)


AREAS = frozenset(("area", "gross_area", "plan_area"))
VOLUMENES = frozenset(("volume", "net_volume", "gross_volume"))


@dataclass(frozen=True)
class Variante:
    campo: str
    valores: tuple
    exclusivos: frozenset
    alternativa: str | None = None


@dataclass(frozen=True)
class Esquema:
    obligatorios: frozenset
    opcionales: frozenset
    variantes: tuple = ()
    unidades_propias: tuple = ()
    clonables: tuple = ()


CAMPOS_RESTRICCION = (
    "height_constraint",
    "top_level_id",
    "top_offset",
    "base_offset",
    "level_id",
    "roof_id",
    "top_reference",
    "top_slab_id",
)

RESTRICCIONES = (
    Variante(
        "height_constraint",
        ("level",),
        frozenset(("top_level_id", "top_offset", "top_reference", "top_slab_id")),
    ),
    Variante("height_constraint", ("roof",), frozenset(("roof_id",))),
    Variante("height_constraint", ("level", "roof"), frozenset(("base_offset",))),
)
CAMPOS_CLONADO_MURO = (
    "name",
    "type_name",
    "tipologia",
    "fase",
    "resistencia_fuego",
    "material",
    "level",
    "wall_category",
    "orden_capas",
    "cara_exterior",
    "layers",
    "wall_role",
    "height_constraint",
    "level_id",
    "top_level_id",
    "top_offset",
    "base_offset",
    "roof_id",
    "top_reference",
    "top_slab_id",
    "defense_type",
    "void_ratio",
    "coping",
    "coping_overhang",
)
# ``tipologia``: id de la tipología del elemento (tipologias.py, v1.49.04).
# ``fase``: fase de reforma (fases.py, v1.49.12).
# ``resistencia_fuego``: clase declarada, «EI 60» (fuego.py, v1.49.28).
# ``iluminacion``: potencia, iluminancia, control y luz natural de un recinto (iluminacion_datos.py, v1.49.32).
# ``clase_vidrio`` y ``clase_suelo``: «1(B)1» y de 0 a 3 (seguridad_sua.py, v1.49.30).
COMUNES = frozenset(
    ("schema", "ifc_class", "name", "type_name", "material", "level", "level_id", "level_offset", "tipologia", "fase",
     "resistencia_fuego", "clase_vidrio", "clase_suelo", "iluminacion")
)


def _esquema(obligatorios, opcionales, variantes=(), unidades_propias=(), clonables=()):
    necesarios = frozenset(("id", "kind")) | frozenset(obligatorios.split())
    campos_variantes = frozenset(
        campo for variante in variantes for campo in variante.exclusivos
    )
    posibles = (
        COMUNES
        | frozenset(opcionales.split())
        | frozenset(clonables)
        | campos_variantes
    )
    return Esquema(
        necesarios, posibles - necesarios, variantes, unidades_propias, clonables
    )


# Los campos adicionales se conservan: esta declaración no es una migración ni
# un segundo validador geométrico. Cada motor mantiene su validación física.
ESQUEMAS = MappingProxyType(
    {
        "wall": _esquema(
            "a b thickness height base",
            "reference bulge openings candados",
            RESTRICCIONES
            + (
                Variante(
                    "wall_category",
                    ("defensa",),
                    frozenset(("defense_type", "void_ratio", "coping", "coping_overhang")),
                ),
            ),
            clonables=CAMPOS_CLONADO_MURO,
        ),
        "column": _esquema(
            "center shape height base",
            "width depth radius rotation profile cover grid_link height_constraint "
            "top_level_id top_offset base_offset roof_id top_reference top_slab_id "
            "cover_type cover_material insulation_mode insulation_thickness insulation_material insulation_resolved_thickness insulation_resolved_material",
            RESTRICCIONES,
        ),
        "opening": _esquema(
            "wall_id offset width height sill type",
            "cabinet cabinet_mode maletero altura_division altura_puertas niche_depth "
            "mark mark_manual angle face setback setback_from sill_kind chord _segunda "
            "frame_material leaf_material glass_material sill_material body_material "
            "he_envolvente he_uh he_fraccion_vidrio he_g_vidrio he_g_protegido he_fsh "
            "he_clase_aire he_proteccion he_obstaculo he_referencia "
            "he_voladizo_vuelo he_voladizo_separacion "
            "leaf leaf2 leaves side hinge main_leaf frame_width frame_depth leaf_thickness "
            "handles handles_mode handle_height handle_material operation curve_mode "
            "facet_sagitta width_reference tapajuntas_umbral tapajuntas_ancho tapajuntas_espesor tapajuntas_caras "
            "proteccion proteccion_hojas proteccion_apertura proteccion_cierre proteccion_cajon "
            "proteccion_alto_cajon proteccion_material fijo_inicio fijo_final fijo_superior "
            "lamas lamas_angulo lamas_ancho lamas_paso lamas_separacion lamas_material aleta_inicio aleta_final "
            "aletas_espesor aletas_material toldo toldo_salida toldo_angulo toldo_material doble doble_operation "
            "doble_leaves doble_frame_width doble_frame_depth doble_material doble_glass_material doble_uh doble_rs",
            (
                Variante(
                    "cabinet",
                    (True,),
                    frozenset(
                        (
                            "cabinet_mode",
                            "maletero",
                            "altura_division",
                            "altura_puertas",
                            "tramo_armario",
                            "tramo_posicion",
                            "longitud_maxima",
                            "tamano_hoja",
                            "forzar_par",
                        )
                    ),
                    alternativa="_cabinet_front",
                ),
            ),
            (("facet_sagitta", "m"),),
        ),
        "space": _esquema(
            "seed height",
            "boundary islands number use enclosure ceiling height_mode cte "
            "base area perimeter ref_vertex ceiling_type ceiling_material boundary_mode "
            "unidad_uso unidad_tipo unidad_accesible ventilacion",
        ),
        "slab": _esquema("outer thickness base", "holes slab_kind openings stair_holes edges"),
        "roof": _esquema(
            "outer", "holes edges slope thickness origin_xy drainage structure openings openings_drawn "
            "mode base_offset layers support_slab_id solution parapet formation raised_finish manual_facets"
        ),
        "arq_view": _esquema(
            "p q lado", "profundidad insert nombre tipo version schema guia_cara guia_recinto guia_edificio "
            "recorte_cercano cota_minima cota_maxima perspectiva drawing_handles quiebros cotas_alturas"
        ),
        "furniture": _esquema(
            "furniture_type width depth height base",
            "anclaje rotation modules chairs solo_2d ifc_class detalle_escala",
        ),
        "stair": _esquema(
            "stair_type width rise risers going base position",
            "use public lift waist gap landing rotation mirrored ifc_class schema "
            # El giro es angular; core es el radio del núcleo, en la unidad del dibujo.
            "corner winders path handrail_inner handrail_outer handrail_height handrail_extend "
            "slab_hole turn core",
        ),
        "ramp": _esquema(
            "ramp_type width rise slope base position",
            "accessible use max_run landing start_landing end_landing waist handrails rotation mirrored "
            "ifc_class schema handrail_height handrail_extend gap radius railing_type kerb kerb_height cross_slope",
        ),
        "elevator": _esquema(
            "cabin_width cabin_depth shaft_width shaft_depth door_width doors rise base position",
            "cabin_height rotation mirrored ifc_class schema",
        ),
        "drain": _esquema(
            "diameter rise base position",
            "extension walkable ventilation rotation mirrored ifc_class schema",
        ),
        "parameters_arq": _esquema("", "general defaults wall_types"),
    }
)


def faltantes(registro):
    tipo = registro.get("kind")
    if tipo not in ESQUEMAS:
        raise ValueError("Esquema desconocido: " + str(tipo))
    return sorted(ESQUEMAS[tipo].obligatorios - registro.keys())


def limpiar(registro, *, tipo=None):
    """Copia las extensiones y retira solo campos de variantes inactivas conocidas."""
    resultado = deepcopy(registro)
    esquema = ESQUEMAS.get(tipo or registro.get("kind"))
    if esquema is None:
        return resultado
    for variante in esquema.variantes:
        if variante.campo == "height_constraint":
            valor = registro.get(variante.campo, "fixed")
            if valor not in ("fixed", "level", "roof"):
                continue
        else:
            valor = registro.get(variante.campo)
        activa = valor in variante.valores
        if variante.alternativa is not None:
            # Un frente interno conserva las opciones del armario, sin activar
            # otra vez cabinet y provocar una generación recursiva del cuerpo.
            activa = activa or registro.get(variante.alternativa) in variante.valores
        if not activa:
            for campo in variante.exclusivos:
                resultado.pop(campo, None)
    if (
        registro.get("height_constraint") == "level"
        and registro.get("top_reference", "level") == "level"
    ):
        resultado.pop("top_slab_id", None)
    return resultado


def propiedades_clonado_muro(registro):
    """Solo argumentos constructivos de create_wall, sin identidad ni geometría nueva."""
    limpio = limpiar({**registro, "kind": "wall"})
    return {
        campo: limpio[campo]
        for campo in ESQUEMAS["wall"].clonables
        if campo in limpio and limpio[campo] is not None
    }


# Mobiliario y escaleras conservan su orden propia; no se derivan a forjados.
TIPOS_EDITABLES = tuple(
    tipo for tipo in ESQUEMAS if tipo not in ("furniture", "stair", "ramp", "elevator", "drain", "parameters_arq")
)
