# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: convierte a metros una copia del dibujo y sus datos dimensionales para exportar.
import json
import uuid
from copy import deepcopy

from .esquemas_modelo import (
    AREAS, LONGITUDES, PUNTOS as PUNTOS, VOLUMENES, es_coordenada,
)

#: Valores de $INSUNITS que el plugin acepta como metros (0 = sin unidades).
UNIDADES_METRO = (0, 6)


def exigir_metros(dibujo, orden):
    """Cubiertas, pluviales, estructura y DB-HE trabajan en metros (datos, tablas y
    valores por defecto). Un dibujo en otra unidad se convierte explícitamente (UNITS)
    antes de modelar; solo EXPORTARBIM admite una copia escalada desde milímetros."""
    if int(dibujo.header.get("$INSUNITS", 0)) not in UNIDADES_METRO:
        raise ValueError(orden + " exige metros; convierta las unidades del dibujo explícitamente (UNITS)")


def _coordenadas(valor, factor):
    if type(valor) in (int, float):
        return valor * factor
    if isinstance(valor, (list, tuple)):
        return [_coordenadas(v, factor) for v in valor]
    return escalar_datos(valor, factor)


def escalar_datos(valor, factor=0.001, *, ruta=()):
    """Los campos dimensionales se convierten; los valores adimensionales se conservan."""
    if isinstance(valor, (list, tuple)):
        return [escalar_datos(v, factor, ruta=ruta) for v in valor]
    if not isinstance(valor, dict):
        return deepcopy(valor)
    from .magnitudes_modelo import unidad_propia

    resultado = {}
    for clave, dato in valor.items():
        if unidad_propia(valor, clave, ruta):
            resultado[clave] = deepcopy(dato)
        elif clave in LONGITUDES and type(dato) in (int, float):
            resultado[clave] = dato * factor
        elif es_coordenada(clave, ruta):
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
                    else escalar_datos(capa, factor, ruta=ruta + (clave,))
                )
                for capa in dato
            ]
        elif clave == "thickness" and isinstance(dato, dict):
            resultado[clave] = {**deepcopy(dato), "value": dato["value"] * factor}
        else:
            resultado[clave] = escalar_datos(dato, factor, ruta=ruta + (clave,))
    if valor.get("catalogue_code"):
        # La ficha nominal está en metros: su multiplicador debe cambiar junto
        # a width/height para que la sección conserve su designación y forma.
        resultado["section_scale"] = valor.get("section_scale", 1.0) * factor
    return resultado


def copia_en_metros(dibujo):
    """No escribe ni un marco en el origen: entidades, catálogos y niveles son de la copia."""
    from ezdxf.math import Matrix44

    from . import cubiertas, cubiertas_cad, levels, parameters_arq, slabs
    from .architectural import guardar_datos_bim as _xdata, metadata
    from .frame import reconcile

    if int(dibujo.header.get("$INSUNITS", 0)) != 4:
        raise ValueError("La conversión explícita solo admite milímetros ($INSUNITS=4)")
    copia = deepcopy(dibujo)
    if levels.KEY not in copia.rootdict:
        # El catálogo implícito deriva sus UUID del dibujo original. Se hace
        # explícito solo en la copia antes de darle otra identidad documental.
        texto = json.dumps(levels.load(copia), ensure_ascii=True, separators=(",", ":"))
        # Trozos de 240 caracteres, como StoreCatalog: un código 1 no admite más de 255.
        copia.rootdict.add_xrecord(levels.KEY).reset([(1, texto[i:i + 240]) for i in range(0, len(texto), 240)])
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
