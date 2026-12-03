# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: convierte a metros una copia del dibujo y sus datos dimensionales para exportar.
import json
import uuid
from copy import deepcopy

# Lista dimensional explícita: identificadores, conteos, pendientes, giros,
# vectores normales y datos que declaran mm o unidades físicas propias no cambian.
LONGITUDES = frozenset(
    [
        "profundidad",
        "facet_sagitta",
        "paralelismo",
        "length",
        "width",
        "depth",
        "height",
        "asiento_altura",
        "lavabo_altura",
        "diametro_barra",
        "thickness",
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
        "tapajuntas_ancho",
        "tapajuntas_espesor",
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
    ]
)
PUNTOS = frozenset(
    [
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
        "offset",
        "xy",
        "point",
        "points",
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
        "tramo_armario",
    ]
)
AREAS = frozenset(("area", "gross_area", "plan_area"))
VOLUMENES = frozenset(("volume", "net_volume", "gross_volume"))


def _coordenadas(valor, factor):
    if type(valor) in (int, float):
        return valor * factor
    if isinstance(valor, (list, tuple)):
        return [_coordenadas(v, factor) for v in valor]
    return escalar_datos(valor, factor)


def escalar_datos(valor, factor=0.001):
    """Los campos dimensionales se convierten; los valores adimensionales se conservan."""
    if isinstance(valor, (list, tuple)):
        return [escalar_datos(v, factor) for v in valor]
    if not isinstance(valor, dict):
        return deepcopy(valor)
    resultado = {}
    for clave, dato in valor.items():
        if clave == "facet_sagitta" and valor.get("kind") == "opening":
            # La ficha y normalise fijan este ajuste en metros, con límites SI;
            # no es una longitud guardada en las unidades del dibujo.
            resultado[clave] = deepcopy(dato)
        elif clave in LONGITUDES and type(dato) in (int, float):
            resultado[clave] = dato * factor
        elif clave in PUNTOS:
            resultado[clave] = _coordenadas(dato, factor)
        elif clave in AREAS and type(dato) in (int, float):
            resultado[clave] = dato * factor**2
        elif clave in VOLUMENES and type(dato) in (int, float):
            resultado[clave] = dato * factor**3
        elif clave == "layers" and isinstance(dato, list):
            resultado[clave] = [
                (
                    [capa[0] * factor, *deepcopy(capa[1:])]
                    if isinstance(capa, (list, tuple))
                    else escalar_datos(capa, factor)
                )
                for capa in dato
            ]
        elif clave == "thickness" and isinstance(dato, dict):
            resultado[clave] = {**deepcopy(dato), "value": dato["value"] * factor}
        else:
            resultado[clave] = escalar_datos(dato, factor)
    if valor.get("catalogue_code"):
        # La ficha nominal está en metros: su multiplicador debe cambiar junto
        # a width/height para que la sección conserve su designación y forma.
        resultado["section_scale"] = valor.get("section_scale", 1.0) * factor
    return resultado


def copia_en_metros(dibujo):
    """No escribe ni un marco en el origen: entidades, catálogos y niveles son de la copia."""
    from ezdxf.math import Matrix44

    from . import cubiertas, cubiertas_cad, levels, parameters_arq, slabs
    from .architectural import _xdata, metadata
    from .frame import reconcile

    if int(dibujo.header.get("$INSUNITS", 0)) != 4:
        raise ValueError("La conversión explícita solo admite milímetros ($INSUNITS=4)")
    copia = deepcopy(dibujo)
    if levels.KEY not in copia.rootdict:
        # El catálogo implícito deriva sus UUID del dibujo original. Se hace
        # explícito solo en la copia antes de darle otra identidad documental.
        texto = json.dumps(levels.load(copia), separators=(",", ":"))
        copia.rootdict.add_xrecord(levels.KEY).reset([(1, texto)])
    fuentes = []
    for entidad in copia.modelspace():
        registro = metadata(entidad)
        if not registro:
            continue
        if registro.get("kind") == "roof":
            registro = cubiertas_cad.leer(entidad)
        elif registro.get("kind") == "slab":
            registro = slabs.read(entidad)
        else:
            registro = reconcile(entidad, registro)
        fuentes.append((entidad, escalar_datos(registro)))
    # La geometría CAD y sus datos se llevan a las mismas unidades. Los INSERT
    # se escalan como entidades nativas; no se deforman las definiciones compartidas.
    matriz = Matrix44.scale(0.001)
    for entidad in copia.modelspace():
        try:
            entidad.transform(matriz)
        except (NotImplementedError, AttributeError) as error:
            raise ValueError(
                "No se puede convertir la entidad " + entidad.dxftype()
            ) from error
    for clave in (levels.KEY, parameters_arq.KEY):
        registro = copia.rootdict.get(clave)
        if registro is not None:
            datos = json.loads(
                "".join(str(t.value) for t in registro.tags if t.code in (1, 3))
            )
            texto = json.dumps(
                escalar_datos(datos), ensure_ascii=True, separators=(",", ":")
            )
            registro.reset([(1, texto[i : i + 240]) for i in range(0, len(texto), 240)])
    # La copia tiene otra identidad documental: evita aplicar propuestas en
    # metros al origen en mm. Las identidades BIM y sus vínculos no cambian.
    origen = str(dibujo.header.get("$FINGERPRINTGUID", ""))
    copia.header["$FINGERPRINTGUID"] = (
        "{"
        + str(uuid.uuid5(uuid.NAMESPACE_URL, "arq-copia-metros:" + origen)).upper()
        + "}"
    )
    copia.header["$INSUNITS"] = 6
    copia.header["$INSBASE"] = tuple(v * 0.001 for v in copia.header["$INSBASE"])
    for entidad, registro in fuentes:
        if registro.get("kind") == "roof":
            registro = cubiertas.resolver(registro)
        registro = levels.bind(copia, registro)
        _xdata(copia.modelspace(), entidad, registro)
    from .grids import axis_digest

    huella = axis_digest(copia)
    for entidad in copia.modelspace():
        registro = metadata(entidad) or {}
        if registro.get("kind") == "grid_symbol" and registro.get("role") == "sync":
            _xdata(copia.modelspace(), entidad, {**registro, "axis_digest": huella})
    return copia
