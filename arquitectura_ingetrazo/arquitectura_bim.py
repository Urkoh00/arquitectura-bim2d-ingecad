# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: extensión de IngeTrazo. Valida el contrato .arqbim (clases, niveles, sólidos cerrados,
#   relaciones) y crea en IngeTrazo los grupos, capas y materiales de cada elemento BIM.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""IngeTrazo extension: open ``.arqbim`` files written by the IngeCAD
Arquitectura plugin.

Install: copy the arquitectura_ingetrazo package folder to IngeTrazo's plugins folder (Extensions > Open
plugins folder). It runs inside IngeTrazo's own interpreter, so it works
with the installed or portable IngeTrazo: no Python, no source checkout and
no CONFIGIGZ on the user's side.

Imported faces come from the contract; R21 proposals reuse the exact bundled
plugin geometry. The source contract is built by
the IngeCAD plugin from the same footprints as the plan. Here we only build
IngeTrazo meshes with the official ``Mesh``/``Group`` classes, tag them with
``group.ifc`` (class, name, stable GlobalId, storey, material, type,
property sets, openings) and keep the full record in ``group.ext``.

The file is opened through IngeTrazo's own path (written as IGZ with
``formats.igz.save_scene`` and inserted with ``import_igz``), so the
insertion is one undo step and goes through the official reader.

Headless use (tests, batch):
    python arquitectura_bim.py model.arqbim model.igz [model.ifc]
run from an IngeTrazo source folder (or with it on PYTHONPATH).
"""

from __future__ import annotations

import json
import logging
import math
import tempfile
from functools import cache
from pathlib import Path

#: Lo que una acción de la extensión captura para avisar al usuario sin perderla;
#: el mismo criterio que ERRORES_ORDEN en arquitectura_ingecad/incidencias_ejecucion.py
#: (un error de programación de otra clase no se oculta).
ERRORES_ACCION = (
    ValueError,
    TypeError,
    KeyError,
    IndexError,
    AttributeError,
    ArithmeticError,
    RuntimeError,
    OSError,
    ImportError,
)

SUFFIX = ".arqbim"
SUPPORTED = (1, 2, 3)
#: key of this extension's data in the document (``scene.plugin_data``):
#: never the loader's file name, which the host would use by default
DATA_KEY = "arquitectura_ingecad"  # la identidad del plugin (antes «arquitectura»)


#: what each class may carry (possible finding 26 of the independent audit:
#: a space with wall layers made the IFC writer produce an invalid file)
@cache
def _clases_mobiliario():
    # Usa el cargador de la extensión: también funciona al cargarla por ruta,
    # sin suponer que su carpeta se ha añadido al sys.path del anfitrión.
    import importlib.util

    ruta = Path(__file__).with_name("arq_shared") / "clases_mobiliario.py"
    spec = importlib.util.spec_from_file_location("_arq_clases_mobiliario", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo.CLASES_MOBILIARIO


ONLY_FOR = {
    "material_layers": {"IfcWall"},
    "openings": {"IfcWall", "IfcSlab", "IfcRoof"},
    "fills": {"IfcDoor", "IfcWindow"},
    "host": {
        "IfcDoor",
        "IfcWindow",
        "IfcBuildingElementProxy",
        "IfcCovering",
        "IfcShadingDevice",
        "IfcRailing",
        "IfcWall",
        "IfcRoof",
    },
    "parts": {"IfcDoor", "IfcWindow", "IfcBuildingElementProxy", "IfcShadingDevice"},
}

# colours of the carpentry's pieces by the material's name (the plugin sends
# names: «Madera», «Aluminio», «Vidrio»...). A material the document already
# has keeps its own look.
PART_LOOKS = (
    ("vidrio", (0.62, 0.76, 0.90), 0.35),
    ("glass", (0.62, 0.76, 0.90), 0.35),
    ("madera", (0.69, 0.48, 0.28), None),
    ("wood", (0.69, 0.48, 0.28), None),
    ("alumin", (0.70, 0.72, 0.74), None),
    ("acero", (0.55, 0.57, 0.60), None),
    ("pvc", (0.94, 0.94, 0.92), None),
    ("piedra", (0.85, 0.82, 0.77), None),
    ("hormig", (0.78, 0.78, 0.75), None),
    ("marmol", (0.90, 0.89, 0.86), None),
    ("mármol", (0.90, 0.89, 0.86), None),
)


# Los colaboradores reciben las capturas al llamar: los cambios de widgets y frentes siguen siendo actuales.
def _contrato_numeros_finitos(value, depth, *, math, finite_tree):
    if depth > 60:
        raise ValueError("Contrato demasiado profundo")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Número no finito")
    if isinstance(value, dict):
        for v in value.values():
            finite_tree(v, depth + 1)
    elif isinstance(value, list):
        for v in value:
            finite_tree(v, depth + 1)


def _contrato_identidad(obj, *, ids, re, guids):
    if not isinstance(obj, dict):
        raise ValueError("Elemento que no es un objeto")
    ident, guid = obj.get("id"), obj.get("guid")
    if not isinstance(ident, str) or not ident or ident in ids:
        raise ValueError("Identificador ausente o repetido: %r" % ident)
    if (
        not isinstance(guid, str)
        or not re.fullmatch(r"[0-3][0-9A-Za-z_$]{21}", guid)
        or guid in guids
    ):
        raise ValueError("GlobalId no válido o repetido: %r" % guid)
    ids.add(ident)
    guids.add(guid)


def _contrato_contorno(faces, who, *, Counter, vertices, math):
    if not isinstance(faces, list) or not faces:
        raise ValueError("%s sin caras" % who)
    # cada vértice se identifica por soldadura con tolerancia, no por
    # redondeo: dos copias del mismo punto a 1e-10 m pueden caer a ambos
    # lados de una frontera de round() (pasaba lejos del origen y con giro)
    soldador = _soldador()
    edges, directions = Counter(), Counter()
    for face in faces:
        if not isinstance(face, dict):
            raise ValueError("%s: cara no válida" % who)
        for loop in [face.get("outer")] + list(face.get("holes") or []):
            if not isinstance(loop, list) or len(loop) < 3:
                raise ValueError("%s: contorno de cara incompleto" % who)
            keys = []
            for pt in loop:
                if (
                    not isinstance(pt, (list, tuple))
                    or len(pt) != 3
                    or any(type(v) not in (int, float) or not math.isfinite(v) for v in pt)
                ):
                    raise ValueError("%s: vértice no válido" % who)
                keys.append(soldador.indice(pt))
                vertices[0] += 1
                if vertices[0] > 2000000:
                    raise ValueError("Demasiados vértices")
            if len(set(keys)) != len(keys):
                raise ValueError("%s: vértices repetidos en una cara" % who)
            for a, b in zip(keys, keys[1:] + keys[:1]):
                key = tuple(sorted((a, b)))
                edges[key] += 1
                directions[key] += 1 if a < b else -1
    if any(n != 2 for n in edges.values()) or any(directions.values()):
        raise ValueError("%s: sólido abierto o caras mal orientadas" % who)


def _contrato_elementos(
    *, allowed, boundary, by_id, clases_mobiliario, data, identity, level_ids, levels, math, voids
):
    for el in data["elements"]:
        identity(el)
        by_id[el["id"]] = el
        cls = el.get("ifc_class")
        who = "%s %s" % (cls, el.get("name") or el["id"])
        if cls not in allowed:
            raise ValueError("Clase no admitida: %r" % cls)
        if cls == "IfcSlab" and data["version"] != 3:
            raise ValueError("Los forjados necesitan contrato v3")
        if el.get("level") is not None and levels and el["level"] not in levels:
            raise ValueError("%s: planta %r inexistente" % (who, el["level"]))
        if data["version"] == 3 and (
            el.get("level_id") not in level_ids
            or level_ids[el["level_id"]]["name"] != el.get("level")
        ):
            raise ValueError("Referencia de nivel incoherente: " + who)
        for key, classes in ONLY_FOR.items():
            permitidas = classes | clases_mobiliario if key == "parts" else classes
            if el.get(key) and cls not in permitidas:
                raise ValueError(
                    "%s: «%s» solo es válido en %s" % (who, key, ", ".join(sorted(classes)))
                )
        if (el.get("enums") or {}).get("PredefinedType") == "CEILING" and cls != "IfcCovering":
            raise ValueError("%s: el tipo CEILING solo es válido en IfcCovering" % who)
        if type(el.get("volume")) not in (int, float) or el["volume"] <= 0:
            raise ValueError("%s: volumen no válido" % who)
        params = el.get("params")
        if not isinstance(params, dict):
            raise ValueError("%s: faltan sus parámetros" % who)
        boundary(el.get("faces"), who)
        if el.get("parts") is not None:
            parts = el["parts"]
            if not isinstance(parts, list) or not all(
                isinstance(p, dict) and isinstance(p.get("name"), str) for p in parts
            ):
                raise ValueError("%s: piezas no válidas" % who)
            for face in el["faces"]:
                k = face.get("part")
                if k is not None and (type(k) is not int or not 0 <= k < len(parts)):
                    raise ValueError("%s: cara de una pieza inexistente" % who)
        for op in el.get("openings", []):
            identity(op)
            boundary(op.get("faces"), "Hueco de " + who)
            voids[op["guid"]] = el["id"]
            q = op.get("params", {})
            if any(
                type(q.get(k)) not in (int, float) for k in ("offset", "width", "sill", "height")
            ):
                continue  # a hole described only by its faces
            if q["offset"] < -1e-7 or q["sill"] < -1e-7 or min(q["width"], q["height"]) <= 0:
                raise ValueError("Hueco de %s con medidas no válidas" % who)
            height = params.get("height")
            if type(height) in (int, float) and q["sill"] + q["height"] > height + 1e-7:
                raise ValueError("Hueco de %s fuera de su altura" % who)
            if "a" in params and "b" in params:
                length = math.dist(params["a"][:2], params["b"][:2])
                bulge = float(params.get("bulge") or 0)
                if bulge:
                    sweep = 4 * math.atan(bulge)
                    length = length / (2 * math.sin(abs(sweep) / 2)) * abs(sweep)
                if q["offset"] + q["width"] > length + 1e-7:
                    raise ValueError("Hueco de %s fuera de su muro" % who)


def _contrato_particiones(*, data, identity, levels, math):
    particiones = data.get("virtual_partitions", [])
    if not isinstance(particiones, list) or len(particiones) > 200000:
        raise ValueError("Lista de particiones virtuales no válida")
    for particion in particiones:
        identity(particion)
        puntos = particion.get("points")
        if (
            particion.get("ifc_class") != "IfcVirtualElement"
            or particion.get("level") not in levels
            or type(particion.get("base")) not in (int, float)
            or type(particion.get("height")) not in (int, float)
            or particion["height"] <= 0
            or not isinstance(puntos, list)
            or len(puntos) < 2
        ):
            raise ValueError("Partición virtual no válida")
        if any(
            not isinstance(punto, list)
            or len(punto) != 2
            or any(type(valor) not in (int, float) for valor in punto)
            for punto in puntos
        ):
            raise ValueError("Puntos de partición virtual no válidos")
        if any(math.dist(a, b) <= 1e-6 for a, b in zip(puntos, puntos[1:])):
            raise ValueError("Tramo degenerado de partición virtual")


def _contrato_plantas_referencia(*, data, identity, levels):
    plantas = data.get("plan_references", [])
    if not isinstance(plantas, list) or len(plantas) > 1000:
        raise ValueError("Plantas de referencia no válidas")
    for planta in plantas:
        identity(planta)
        segmentos = planta.get("segments") if isinstance(planta, dict) else None
        if (
            not isinstance(planta, dict)
            or planta.get("level") not in levels
            or type(planta.get("elevation")) not in (int, float)
            or not isinstance(segmentos, list)
            or len(segmentos) > 200000
            or any(
                not isinstance(s, list)
                or len(s) != 4
                or any(type(v) not in (int, float) for v in s)
                for s in segmentos
            )
        ):
            raise ValueError("Planta de referencia no válida")


def _contrato_rejillas(*, by_id, data, ids, math):
    refs = data.get("reference_grids", {})
    if not isinstance(refs, dict):
        raise ValueError("Referencias de rejilla no válidas")
    if refs.get("ifc_grid_exported", False) is not False:
        raise ValueError("IfcGrid no está soportado por este contrato")
    if type(refs.get("grids", [])) is not list or type(refs.get("column_links", [])) is not list:
        raise ValueError("Faltan colecciones de ejes y vínculos")
    ref_axes = {}
    grid_ids = set()
    for grid in refs.get("grids", []):
        if (
            not isinstance(grid, dict)
            or not isinstance(grid.get("id"), str)
            or not grid["id"]
            or grid["id"] in grid_ids
        ):
            raise ValueError("Rejilla duplicada o sin identidad")
        grid_ids.add(grid["id"])
        labels = set()
        if not isinstance(grid.get("axes"), list):
            raise ValueError("Faltan los ejes de rejilla")
        for axis in grid["axes"]:
            if (
                not isinstance(axis, dict)
                or not isinstance(axis.get("id"), str)
                or not axis["id"]
                or axis["id"] in ref_axes
                or axis["id"] in ids
            ):
                raise ValueError("Identidad de eje no válida o duplicada")
            points = axis.get("points")
            label = axis.get("label")
            family = axis.get("family")
            if (
                not isinstance(points, list)
                or len(points) != 2
                or any(
                    not isinstance(p, list)
                    or len(p) != 2
                    or any(type(v) not in (float, int) for v in p)
                    for p in points
                )
                or math.dist(*points) < 1e-6
            ):
                raise ValueError("Geometría de eje no válida")
            if (
                not isinstance(label, str)
                or not label
                or len(label) > 64
                or family not in ("U", "V", "S")
            ):
                raise ValueError("Marca o familia de eje no válida")
            if (family, label) in labels:
                raise ValueError("Etiqueta de eje repetida")
            labels.add((family, label))
            ref_axes[axis["id"]] = (grid["id"], family, label)
    bound = set()
    for link in refs.get("column_links", []):
        if not isinstance(link, dict) or link.get("column_id") in bound:
            raise ValueError("Vínculo de pilar duplicado o inválido")
        bound.add(link.get("column_id"))
        column = by_id.get(link.get("column_id"), {})
        u, v = ref_axes.get(link.get("u")), ref_axes.get(link.get("v"))
        if (
            column.get("ifc_class") != "IfcColumn"
            or not u
            or not v
            or u[0] != v[0]
            or u[0] != link.get("grid_id")
            or u[1] != "U"
            or v[1] != "V"
        ):
            raise ValueError("Vínculo con eje o pilar inexistente")
        if link.get("mark") != v[2] + "-" + u[2]:
            raise ValueError("Marca de ubicación desactualizada")
        if (
            not isinstance(link.get("offset"), list)
            or len(link["offset"]) != 2
            or any(type(v) not in (float, int) for v in link["offset"])
        ):
            raise ValueError("Desfase de pilar no válido")
        if column.get("params", {}).get("grid_link") != {
            k: v for k, v in link.items() if k != "column_id"
        }:
            raise ValueError("El vínculo de pilar no coincide con la definición de rejilla")


def validate_contract(data):
    """Check the whole contract before anything enters IngeTrazo: format,
    identities (unique ids and GUIDs), levels, classes and what each may
    carry, finite numbers, closed and well-oriented solids, holes inside
    their wall and coherent host/fills relations.  Raises ValueError with
    the first problem (independent audit of v1.15, ARQ-AUD-0012; adapted
    from the correction delivered with it)."""
    import math
    import re
    from collections import Counter

    if not isinstance(data, dict) or data.get("format") != "arqbim":
        raise ValueError("No es un archivo arqbim")
    if type(data.get("version")) is not int or data["version"] not in SUPPORTED:
        raise ValueError("No es un archivo arqbim compatible (versión %r)" % data.get("version"))
    if data.get("units") != "m":
        raise ValueError("Unidades no soportadas: %r" % data.get("units"))
    if not isinstance(data.get("elements"), list) or not isinstance(data.get("levels", []), list):
        raise ValueError("Faltan las listas de elementos o de plantas")
    if len(data["elements"]) > 200000:
        raise ValueError("Demasiados elementos")
    ids, guids, voids = set(), set(), {}
    vertices = [0]

    def finite_tree(value, depth=0):
        return _contrato_numeros_finitos(
            value,
            depth,
            math=math,
            finite_tree=finite_tree,
        )

    finite_tree(data)

    def identity(obj):
        return _contrato_identidad(
            obj,
            ids=ids,
            re=re,
            guids=guids,
        )

    def boundary(faces, who):
        return _contrato_contorno(
            faces,
            who,
            Counter=Counter,
            vertices=vertices,
            math=math,
        )

    levels = {}
    level_ids = {}
    for lv in data.get("levels", []):
        if (
            not isinstance(lv, dict)
            or not isinstance(lv.get("name"), str)
            or type(lv.get("elevation")) not in (int, float)
        ):
            raise ValueError("Planta no válida: %r" % lv)
        if lv["name"] in levels:
            raise ValueError("Planta repetida: %s" % lv["name"])
        levels[lv["name"]] = lv["elevation"]
        if data["version"] == 3:
            identity(lv)
            level_ids[lv["id"]] = lv
    if data["version"] == 3 and data.get("active_level_id") not in level_ids:
        raise ValueError("Nivel activo no válido")
    allowed = {
        "IfcBeam",
        "IfcMember",
        "IfcRoof",
        "IfcWall",
        "IfcColumn",
        "IfcDoor",
        "IfcWindow",
        "IfcSpace",
        "IfcCovering",
        "IfcSlab",
        "IfcBuildingElementProxy",
        "IfcRailing",  # defensas (barandillas), v1.29
        "IfcStair",  # escaleras, v1.49.10
        "IfcRamp",  # rampas, v1.49.46
        "IfcTransportElement",  # ascensores, v1.49.28
        "IfcPipeSegment",  # bajantes de residuales, v1.49.31; y de pluviales, v1.49.53
        "IfcWasteTerminal",  # cazoletas de cubierta, v1.49.53
        "IfcShadingDevice",
    }  # contraventanas y persianas, v1.49.36
    clases_mobiliario = _clases_mobiliario()
    allowed |= clases_mobiliario
    by_id = {}
    _contrato_elementos(
        allowed=allowed,
        boundary=boundary,
        by_id=by_id,
        clases_mobiliario=clases_mobiliario,
        data=data,
        identity=identity,
        level_ids=level_ids,
        levels=levels,
        math=math,
        voids=voids,
    )
    for el in data["elements"]:
        if el.get("host") and el["host"] not in by_id:
            raise ValueError("%s: su muro anfitrión no está en el modelo" % el["id"])
        if el.get("fills") and voids.get(el["fills"]) != el.get("host"):
            raise ValueError("%s: no rellena un hueco de su muro" % el["id"])
    _contrato_particiones(
        data=data,
        identity=identity,
        levels=levels,
        math=math,
    )
    _contrato_plantas_referencia(
        data=data,
        identity=identity,
        levels=levels,
    )
    _contrato_rejillas(
        by_id=by_id,
        data=data,
        ids=ids,
        math=math,
    )
    return data


def read_contract(path):
    if Path(path).stat().st_size > 64 * 1024 * 1024:
        raise ValueError("El contrato supera 64 MiB")

    def reject(token):
        raise ValueError("Número no finito en el contrato: " + token)

    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=reject)
    except (RecursionError, UnicodeError) as exc:
        raise ValueError("Contrato ilegible o demasiado profundo") from exc
    return validate_contract(data)


def survey_offset(data):
    """IngeTrazo's own rule for far coordinates (formats/recenter.py: beyond
    100 km, whole metres from the low corner), or None.  The same rule its
    importers apply, so an arqbim lands like any other file would."""
    import math

    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for el in data["elements"]:
        for f in el["faces"]:
            for p in f["outer"]:
                for i in range(3):
                    lo[i] = min(lo[i], float(p[i]))
                    hi[i] = max(hi[i], float(p[i]))
    try:
        from formats.recenter import survey_offset as official
    except ImportError:  # an IngeTrazo without it
        if not all(map(math.isfinite, lo + hi)) or max(abs(c) for c in lo + hi) <= 100_000.0:
            return None
        return tuple(float(int(c)) for c in lo)
    return official(lo, hi)


def definition(data, source=""):
    """The architectural definition kept in the IGZ (``plugin_data``): every
    element's identity, class, parameters, properties and relations, and the
    building's classifications — everything but the faces, which are the
    meshes themselves. JSON-safe, so IngeTrazo saves it with the document
    and another tool can read the model without rebuilding it."""
    keep = (
        "id",
        "guid",
        "ifc_class",
        "name",
        "level",
        "material_layers",
        "type_name",
        "material",
        "params",
        "psets",
        "quantities",
        "openings_ids",
        "fills",
        "host",
        "enums",
        "attributes",
        "parts",
        "level_id",
        "status",
    )
    elements = []
    for el in data.get("elements", []):
        rec = {k: el[k] for k in keep if k in el}
        if el.get("openings"):
            rec["openings"] = [
                {k: o[k] for k in ("id", "guid", "name", "kind", "params") if k in o}
                for o in el["openings"]
            ]
        elements.append(rec)
    return {
        "schema": 1,
        "format": data.get("format"),
        "version": data.get("version"),
        "generator": data.get("generator"),
        "project": data.get("project"),
        "units": data.get("units"),
        "source_insunits": data.get("source_insunits"),
        "levels": data.get("levels"),
        "active_level_id": data.get("active_level_id"),
        "source": str(source),
        "elements": elements,
        "reference_grids": data.get("reference_grids", {}),
        "virtual_partitions": data.get("virtual_partitions", []),
        "virtual_partitions_origen": json.loads(json.dumps(data.get("virtual_partitions", []))),
        "editing": __import_edit().initialise(data),
    }


def _version_compartida():
    from importlib import import_module

    paquete = __import_edit().shared().__package__
    return import_module(paquete + ".version_ingetrazo")


def _version_modelador():
    """Aquí core.version es el del proceso de IngeTrazo, no el del editor 2D."""
    try:
        from core.version import __version__
        from core import turkiye_delivery
    except ImportError:
        return None
    if not callable(getattr(turkiye_delivery, "object_issues", None)):
        return None
    return _version_compartida().analizar(__version__)


def _preparar_capas_muro(etiqueta, elemento):
    """Describe el apilado en el marco LOCAL del muro; no prueba que el IFC lo admita."""
    import copy

    capas = etiqueta.get("material_layers")
    if not capas:
        return
    for capa in capas:
        nombre = capa.get("material")
        espesor = capa.get("thickness")
        if not isinstance(nombre, str) or not nombre.strip():
            raise ValueError("Capa de muro sin material definido")
        if type(espesor) not in (float, int) or not math.isfinite(espesor) or espesor < 0:
            raise ValueError("Espesor de capa de muro no válido")
    parametros = elemento["params"]
    total = float(parametros["thickness"])
    if abs(math.fsum(capa["thickness"] for capa in capas) - total) > _soldador().tolerancia:
        raise ValueError("Las capas no suman el espesor del muro")
    desplazamiento = etiqueta["layer_offset"]
    sentido = "POSITIVE"
    if parametros.get("orden_capas") == "exterior-interior":
        exterior = parametros.get("cara_exterior_resuelta")
        if exterior not in ("izquierda", "derecha"):
            etiqueta["layer_warning"] = "Capas IFC pendientes: cara exterior indeterminada"
            return
        if exterior == "izquierda":
            desplazamiento += total
            sentido = "NEGATIVE"
    etiqueta["layer"] = {
        "axis": "AXIS2",
        "sense": sentido,
        "offset": desplazamiento,
        "thickness": total,
    }
    etiqueta["layers"] = copy.deepcopy(capas)


def _problemas_capas_muro(datos):
    """La forma válida no basta: el escritor llama también a object_issues.

    En la publicación 0.6.4.1 esta segunda comprobación todavía rechaza los
    muros multicapa. Nunca se cambia la regla del anfitrión para eludirla.
    """
    from types import SimpleNamespace

    try:
        from core.turkiye_delivery import layer_issues, object_issues
    except ImportError:
        return ["No se puede comprobar la capacidad de capas de muro del escritor"]
    problemas = list(layer_issues(datos))
    objeto = {
        "name": "Muro multicapa",
        "class": "IfcWall",
        "group": SimpleNamespace(ifc={"class": "IfcWall", "delivery": datos}),
    }
    for esquema in ("IFC4", "IFC4X3_ADD2"):
        problemas.extend(
            problema["message"]
            for problema in object_issues(objeto, schema=esquema, required=False)
        )
    return list(dict.fromkeys(problemas))


def _etiqueta_material_muro(etiqueta, elemento):
    """Transmite capas y sitúa su primera cara respecto a la referencia del muro."""
    import copy

    if elemento["ifc_class"] != "IfcWall":
        return
    parametros = elemento["params"]
    if "reference" not in parametros:
        return  # una pared de buhardilla no tiene eje ni capas
    espesor = float(parametros["thickness"])
    referencia = parametros["reference"]
    if referencia not in ("eje", "izquierda", "derecha"):
        raise ValueError("Referencia del muro no válida para sus capas")
    if "material_layers" in elemento:
        etiqueta["material_layers"] = copy.deepcopy(elemento["material_layers"])
    # El sólido usa la normal izquierda del recorrido a -> b. Sus caras ocupan
    # [-e/2, e/2], [0, e] o [-e, 0]. Para AXIS2 positivo, la primera cota es
    # el desplazamiento: se reutiliza la función que construye esa geometría.
    geometria = __import_edit().shared().J
    desplazamiento, _cara_final = geometria.offsets(espesor, referencia)
    etiqueta["layer_offset"] = desplazamiento
    if _version_compartida().admite_cadena_actual(_version_modelador()):
        _preparar_capas_muro(etiqueta, elemento)


def _reglas_entrega():
    """Clases y propiedades que el escritor IFC de IngeTrazo admite en el
    bloque ``delivery`` de cada objeto (0.6.3 en adelante). None si este
    IngeTrazo no lo tiene: entonces no se añade el bloque."""
    try:
        from core.turkiye_delivery import rules

        return rules()["classes"]
    except ImportError:  # IngeTrazo anterior a 0.6.3
        return None


def _valor_admitido(tipo, valor):
    if tipo == "IfcBoolean":
        return type(valor) is bool
    if tipo == "IfcLabel":
        return isinstance(valor, str) and bool(valor.strip())
    return type(valor) in (int, float) and math.isfinite(valor) and valor > 0


def _eje_recto_para_capas(etiqueta):
    """Un apilado plano necesita una referencia; no se adivina para un muro curvo."""
    eje = etiqueta.get("axis")
    if not isinstance(eje, dict):
        return False
    puntos = [eje.get("start"), eje.get("end")]
    for punto in puntos:
        if (
            not isinstance(punto, (list, tuple))
            or len(punto) != 3
            or any(type(valor) not in (float, int) or not math.isfinite(valor) for valor in punto)
        ):
            return False
    return math.dist(*puntos) > _soldador().tolerancia


def _entrega_ifc(elemento, etiqueta, reglas):
    """El bloque ``delivery`` que el escritor IFC oficial convierte en
    PredefinedType, ObjectType, Tag, material, capas de material y juegos de
    propiedades comunes, con los datos que el plugin ya exporta. Solo lo que
    IngeTrazo admite para esa clase: una clase o un valor que no admite haría
    fallar la exportación entera. Devuelve el bloque (vacío si no procede)."""
    clase = elemento["ifc_class"]
    regla = (reglas or {}).get(clase)
    if regla is None:
        return {}
    entrega = {}
    enumerados = elemento.get("enums") or {}
    atributos = elemento.get("attributes") or {}
    tipo = enumerados.get("PredefinedType")
    admitidos = set(regla["predefined_types"].get("IFC4", [])) & set(
        regla["predefined_types"].get("IFC4X3_ADD2", [])
    )
    tipo_objeto = atributos.get("ObjectType")
    if tipo in admitidos and (tipo != "USERDEFINED" or tipo_objeto):
        entrega["predefined_type"] = tipo
    if isinstance(tipo_objeto, str) and tipo_objeto.strip():
        entrega["object_type"] = tipo_objeto
    marca = (elemento.get("params") or {}).get("mark")
    if clase != "IfcSpace" and isinstance(marca, str) and marca.strip():
        entrega["tag"] = marca
    material = elemento.get("material")
    if clase != "IfcSpace" and isinstance(material, str) and material.strip():
        entrega["material"] = material
    if (
        clase == "IfcWall"
        and etiqueta.get("layer")
        and _version_compartida().admite_cadena_actual(_version_modelador())
    ):
        import copy

        candidato = {
            **entrega,
            "layer": copy.deepcopy(etiqueta["layer"]),
            "layers": copy.deepcopy(etiqueta["layers"]),
        }
        if not candidato.get("material"):
            candidato["material"] = " / ".join(capa["material"] for capa in candidato["layers"])
        problemas_capas = (
            _problemas_capas_muro(candidato)
            if _eje_recto_para_capas(etiqueta)
            else ["Se necesita un eje recto válido para orientar las capas"]
        )
        if problemas_capas:
            # Se conserva la propuesta en el IGZ y el contrato intacto. Enviar
            # este bloque haría fallar la exportación de todo el modelo.
            etiqueta["layer_warning"] = "Capas IFC pendientes: " + "; ".join(problemas_capas)
        else:
            entrega.update(candidato)
    propiedades = {}
    for juego, campos in regla.get("psets", {}).items():
        origen = (elemento.get("psets") or {}).get(juego) or {}
        valores = {
            nombre: origen[nombre]
            for nombre, tipo_valor in campos.items()
            if nombre in origen and _valor_admitido(tipo_valor, origen[nombre])
        }
        if valores:
            propiedades[juego] = valores
    if propiedades:
        entrega["psets"] = propiedades
    return entrega


def _etiqueta_eje_muro(etiqueta, elemento, desplazamiento):
    """Sitúa la línea dibujada en las mismas coordenadas que los vértices."""
    if elemento["ifc_class"] != "IfcWall":
        return
    parametros = elemento["params"]
    if parametros.get("bulge") or "a" not in parametros:
        return  # curvo, o pared de buhardilla sin eje
    cota_base = float(parametros["base"])
    etiqueta["axis"] = {}
    for extremo, nombre in (("a", "start"), ("b", "end")):
        punto = (*parametros[extremo][:2], cota_base)
        etiqueta["axis"][nombre] = [
            float(valor) - origen for valor, origen in zip(punto, desplazamiento)
        ]


def _contorno_hueco_forjado(elemento, hueco):
    """Lee el contorno propio; si falta footprint, reconstruye la tapa del prisma."""
    indice = next(
        (
            i
            for i, registro in enumerate(elemento.get("openings", []))
            if registro.get("guid") == hueco.get("guid")
        ),
        None,
    )
    contornos = [
        contorno for componente in (elemento.get("footprint") or []) for contorno in componente[1]
    ]
    if indice is not None and indice < len(contornos):
        return contornos[indice]
    caras = hueco.get("faces", [])
    puntos = [punto for cara in caras for punto in cara.get("outer", [])]
    if not puntos:
        return []
    cota_superior = max(punto[2] for punto in puntos)
    soldador = _soldador()
    aristas = {}
    for cara in caras:
        contorno = cara.get("outer", [])
        if not contorno or any(
            abs(punto[2] - cota_superior) > soldador.tolerancia for punto in contorno
        ):
            continue
        indices = [soldador.indice((punto[0], punto[1], 0.0)) for punto in contorno]
        for inicio, final in zip(indices, indices[1:] + indices[:1]):
            if inicio != final:
                clave = tuple(sorted((inicio, final)))
                aristas[clave] = aristas.get(clave, 0) + 1
    vecinos = {}
    for (inicio, final), cantidad in aristas.items():
        if cantidad == 1:
            vecinos.setdefault(inicio, []).append(final)
            vecinos.setdefault(final, []).append(inicio)
    if not vecinos or any(len(opciones) != 2 for opciones in vecinos.values()):
        return []
    inicio = next(iter(vecinos))
    recorrido = [inicio]
    anterior = None
    actual = inicio
    while True:
        # Con dos tramos entre los mismos dos puntos no hay «otro» vecino: no es un contorno.
        siguiente = next((punto for punto in vecinos[actual] if punto != anterior), None)
        if siguiente is None:
            return []
        if siguiente == inicio:
            break
        if siguiente in recorrido:
            return []
        recorrido.append(siguiente)
        anterior, actual = actual, siguiente
    if len(recorrido) != len(vecinos):
        return []
    return [soldador.representantes[indice][:2] for indice in recorrido]


def _medidas_contorno_hueco(contorno):
    """Mide lados reales de rectángulos; en otros polígonos devuelve su área."""
    soldador = _soldador()
    indices = []
    for punto in contorno:
        indice = soldador.indice((float(punto[0]), float(punto[1]), 0.0))
        if not indices or indice != indices[-1]:
            indices.append(indice)
    if len(indices) > 1 and indices[0] == indices[-1]:
        indices.pop()
    puntos = [soldador.representantes[indice][:2] for indice in indices]
    if len(puntos) < 3:
        return {}
    origen_x, origen_y = puntos[0]
    # La traslación evita cancelar productos enormes en coordenadas topográficas.
    locales = [(x - origen_x, y - origen_y) for x, y in puntos]
    aristas = [
        (final[0] - inicio[0], final[1] - inicio[1])
        for inicio, final in zip(locales, locales[1:] + locales[:1])
    ]
    longitudes = [math.hypot(x, y) for x, y in aristas]
    tolerancia = soldador.tolerancia
    rectangulo = len(puntos) == 4 and len(set(indices)) == 4
    rectangulo = rectangulo and all(lado > tolerancia for lado in longitudes)
    if rectangulo:
        for i in range(4):
            lado = aristas[i]
            siguiente = aristas[(i + 1) % 4]
            producto = lado[0] * siguiente[0] + lado[1] * siguiente[1]
            if abs(producto) > tolerancia * max(longitudes[i], longitudes[(i + 1) % 4]):
                rectangulo = False
        if (
            abs(longitudes[0] - longitudes[2]) > tolerancia
            or abs(longitudes[1] - longitudes[3]) > tolerancia
        ):
            rectangulo = False
    if rectangulo:
        return {"Width": max(longitudes), "Height": min(longitudes)}
    area = (
        abs(
            math.fsum(
                inicio[0] * final[1] - inicio[1] * final[0]
                for inicio, final in zip(locales, locales[1:] + locales[:1])
            )
        )
        / 2
    )
    return {"Area": area} if area > 0 else {}


def _etiqueta_hueco(elemento, hueco, local):
    """Conserva la caja y añade medidas de origen, sin inventar envolventes."""
    parametros = hueco.get("params", {})
    espesor = float(elemento["params"]["thickness"])
    etiqueta = {
        "guid": hueco["guid"],
        "name": hueco.get("name", "Hueco"),
        "faces": [
            {
                "outer": [list(local(punto)) for punto in cara["outer"]],
                "holes": [
                    [list(local(punto)) for punto in agujero] for agujero in cara.get("holes", [])
                ],
            }
            for cara in hueco["faces"]
        ],
    }
    profundidad = parametros.get("niche_depth")
    nicho = (
        elemento["ifc_class"] == "IfcWall"
        and isinstance(profundidad, (int, float))
        and not isinstance(profundidad, bool)
        and math.isfinite(profundidad)
        and 0 < profundidad < espesor
    )
    etiqueta["predefined"] = "RECESS" if nicho else "OPENING"
    cantidades = {"Depth": float(profundidad) if nicho else espesor}
    if elemento["ifc_class"] == "IfcSlab":
        contorno = _contorno_hueco_forjado(elemento, hueco)
        cantidades.update(_medidas_contorno_hueco(contorno))
    else:
        for origen, destino in (("width", "Width"), ("height", "Height")):
            valor = parametros.get(origen)
            if (
                isinstance(valor, (int, float))
                and not isinstance(valor, bool)
                and math.isfinite(valor)
                and valor > 0
            ):
                cantidades[destino] = float(valor)
    etiqueta["quantities"] = cantidades
    return etiqueta


def _ocultar_costuras_coplanares(malla, originales):
    """Oculta solo triangulación interna; las limas y cumbreras siguen visibles.

    Se usan las coordenadas dobles del contrato para decidir coplanaridad,
    antes de la precisión de dibujo de QVector3D. No se altera la geometría.
    """
    tolerancia = _soldador().tolerancia
    planos = {}
    for cara, registro in originales.items():
        puntos = registro["outer"]
        origen = puntos[0]
        normal = [0.0, 0.0, 0.0]
        for a, b in zip(puntos, puntos[1:] + puntos[:1]):
            u = [a[i] - origen[i] for i in range(3)]
            v = [b[i] - origen[i] for i in range(3)]
            for i in range(3):
                normal[i] += u[(i + 1) % 3] * v[(i + 2) % 3] - u[(i + 2) % 3] * v[(i + 1) % 3]
        largo = math.sqrt(math.fsum(v * v for v in normal))
        if largo > tolerancia**2:
            planos[cara] = (origen, [v / largo for v in normal])
    for arista in malla.edges:
        incidentes = list(arista.faces)
        if len(incidentes) != 2 or any(c not in planos for c in incidentes):
            continue
        primero, segundo = incidentes
        a, na = planos[primero]
        b, nb = planos[segundo]
        if math.fsum(na[i] * nb[i] for i in range(3)) <= 0:
            continue
        coincide = all(
            abs(math.fsum((p[i] - a[i]) * na[i] for i in range(3))) <= tolerancia
            for p in originales[segundo]["outer"]
        )
        coincide = coincide and all(
            abs(math.fsum((p[i] - b[i]) * nb[i] for i in range(3))) <= tolerancia
            for p in originales[primero]["outer"]
        )
        if coincide:
            arista.hidden = True


#: Separador entre la familia y la planta en el nombre de capa (v1.49.55).
SEPARADOR_PLANTA = " · "
CAPA_PLANTAS = "ARQ-PLANTAS"


def _capas_por_planta(escena, cotas):
    """Una capa por familia y planta, dentro de la carpeta de la familia: «ARQ-MUROS ·
    Planta baja» en «ARQ-MUROS». Así se enciende o apaga cada planta del modelo. La capa
    hereda el color, la visibilidad y la opacidad de su familia; la de la familia se
    quita si ya no la usa nadie."""
    from core.layers import Layer

    familias = {capa.name: capa for capa in escena.layers}
    nuevas = {}
    for grupo in escena.groups:
        planta = ((grupo.ifc or {}).get("storey") or {}).get("name")
        familia = familias.get(grupo.layer)
        if not planta or familia is None:
            continue
        nombre = grupo.layer + SEPARADOR_PLANTA + planta
        if nombre not in nuevas:
            nuevas[nombre] = (
                familia.name,
                cotas.get(planta, 0.0),
                Layer(
                    nombre,
                    visible=familia.visible,
                    color=familia.color,
                    folder=familia.name,
                    opacity=familia.opacity,
                ),
            )
        grupo.layer = nombre
    if not nuevas:
        return
    usadas = {g.layer for g in escena.groups}
    orden = []
    for capa in escena.layers:
        if capa.name in usadas:
            orden.append(capa)
        orden += [
            c
            for _f, _z, c in sorted(
                (v for v in nuevas.values() if v[0] == capa.name), key=lambda v: (v[1], v[2].name)
            )
        ]
    escena.layers[:] = orden
    carpetas = list(getattr(escena, "layer_folders", None) or [])
    for capa in orden:
        if capa.folder and capa.folder not in carpetas:
            carpetas.append(capa.folder)
    escena.layer_folders = carpetas


def _crear_plantas_referencia(escena, plantas, local):
    """La planta 2D de cada nivel, a su cota, como aristas de un grupo sin etiqueta IFC:
    solo referencia en IngeTrazo, en la carpeta «ARQ-PLANTAS», una capa por planta."""
    from core.group import Group
    from core.layers import Layer
    from core.mesh import Mesh
    from PySide6.QtGui import QVector3D

    if not plantas:
        return
    carpetas = list(getattr(escena, "layer_folders", None) or [])
    if CAPA_PLANTAS not in carpetas:
        escena.layer_folders = carpetas + [CAPA_PLANTAS]
    for planta in sorted(plantas, key=lambda p: p["elevation"]):
        capa = CAPA_PLANTAS + SEPARADOR_PLANTA + planta["level"]
        escena.layers.append(Layer(capa, color=(0.35, 0.35, 0.38), folder=CAPA_PLANTAS))
        malla = Mesh()
        z = planta["elevation"] + 0.001  # 1 mm sobre el nivel: no se confunde con el suelo
        for x1, y1, x2, y2 in planta["segments"]:
            malla.add_edge(QVector3D(*local((x1, y1, z))), QVector3D(*local((x2, y2, z))))
        grupo = Group(malla, name="Planta " + planta["level"])
        grupo.layer = capa
        # Identidad propia por nivel: la reimportación la reconoce y no es un elemento BIM.
        grupo.ext = {
            "arquitectura_ingecad": {
                "schema": 3,
                "kind": "plan_reference",
                "level": planta["level"],
                "source_id": planta["id"],
                "level_id": planta.get("level_id"),
            }
        }
        escena.groups.append(grupo)


def _crear_ayudas_virtuales(escena, registros, local):
    """La lectura conserva el registro; solo la representación depende del escritor.

    El anfitrión vigente permite editar las aristas de un grupo abierto, pero
    todavía no escribir esta clase IFC. No se asigna etiqueta ni sólido ficticio.
    """
    from copy import deepcopy
    from itertools import pairwise

    from core.group import Group
    from core.layers import Layer
    from core.mesh import Mesh
    from PySide6.QtGui import QVector3D

    if not registros:
        return
    capa = "ARQ-PARTICIONES-VIRTUALES"
    escena.layers.append(Layer(capa, color=(0.6, 0.3, 0.8)))
    for registro in registros:
        malla = Mesh()
        puntos = [QVector3D(*local([*punto, registro["base"]])) for punto in registro["points"]]
        for inicio, final in pairwise(puntos):
            malla.add_edge(inicio, final)
        grupo = Group(malla, name="Partición virtual")
        grupo.layer = capa
        grupo.ext = {
            "arquitectura_ingecad": {
                "schema": 3,
                "kind": "virtual_partition",
                "source_id": registro["id"],
                "record": deepcopy(registro),
            }
        }
        escena.groups.append(grupo)


def build_scene(data, offset=None):
    """A Scene with one tagged Group per element (IngeTrazo classes only).
    ``offset``: subtracted from every coordinate before it becomes single
    precision (``survey_offset``); kept in the document data."""
    from PySide6.QtGui import QVector3D as V

    validate_contract(data)
    ox, oy, oz = offset or (0.0, 0.0, 0.0)

    def local(p):
        return (float(p[0]) - ox, float(p[1]) - oy, float(p[2]) - oz)

    from core.group import Group
    from core.layers import Layer
    from core.mesh import Mesh
    from core.scene import Scene

    levels = {lv["name"]: float(lv["elevation"]) for lv in data.get("levels", [])}
    scene = Scene()
    # norte del proyecto (v1.34): el de Herramientas > Norte de IngeTrazo,
    # con su misma convención (grados en sentido horario desde +Y)
    north = (data.get("project") or {}).get("north_deg")
    if isinstance(north, (int, float)) and not isinstance(north, bool) and math.isfinite(north):
        scene.north_deg = float(north)
    layer_of = {
        "IfcBeam": "ARQ-ESTRUCTURA",
        "IfcMember": "ARQ-ESTRUCTURA",
        "IfcRoof": "ARQ-CUBIERTAS",
        "IfcWall": "ARQ-MUROS",
        "IfcColumn": "ARQ-PILARES",
        "IfcSpace": "ARQ-RECINTOS",
        "IfcCovering": "ARQ-PILARES",
        "IfcDoor": "ARQ-CARPINTERIA",
        "IfcWindow": "ARQ-CARPINTERIA",
        "IfcSlab": "ARQ-FORJADOS",
        "IfcBuildingElementProxy": "ARQ-ARMARIOS",
        "IfcRailing": "ARQ-DEFENSAS",
        "IfcStair": "ARQ-ESCALERAS",
        "IfcRamp": "ARQ-RAMPAS",
        "IfcTransportElement": "ARQ-ASCENSORES",
        "IfcPipeSegment": "ARQ-SANEAMIENTO",
        "IfcShadingDevice": "ARQ-PROTECCIONES",
    }
    if any(
        el["ifc_class"] == "IfcRailing" or (el.get("params") or {}).get("defense_type")
        for el in data["elements"]
    ):
        scene.layers.append(Layer("ARQ-DEFENSAS", color=(0.45, 0.47, 0.50)))
    if any(
        el["ifc_class"] == "IfcBuildingElementProxy"
        and not el.get("params", {}).get("drainage")
        and not el.get("params", {}).get("furniture_type")
        for el in data["elements"]
    ):
        scene.layers.append(Layer("ARQ-ARMARIOS", color=(0.62, 0.45, 0.30)))
    if any(el.get("params", {}).get("furniture_type") for el in data["elements"]):
        scene.layers.append(Layer("ARQ-MOBILIARIO", color=(0.72, 0.67, 0.56)))
    if any(el.get("params", {}).get("drainage") for el in data["elements"]):
        scene.layers.append(Layer("ARQ-PLUVIALES", color=(0.2, 0.65, 0.75)))
    if any(el["ifc_class"] == "IfcStair" for el in data["elements"]):
        scene.layers.append(Layer("ARQ-ESCALERAS", color=(0.60, 0.55, 0.50)))
    if any(el["ifc_class"] == "IfcRamp" for el in data["elements"]):
        scene.layers.append(Layer("ARQ-RAMPAS", color=(0.62, 0.60, 0.56)))
    if any(el["ifc_class"] == "IfcTransportElement" for el in data["elements"]):
        scene.layers.append(Layer("ARQ-ASCENSORES", color=(0.55, 0.60, 0.65)))
    if any(
        el["ifc_class"] == "IfcPipeSegment" and not (el.get("params") or {}).get("drainage")
        for el in data["elements"]
    ):
        scene.layers.append(Layer("ARQ-SANEAMIENTO", color=(0.75, 0.45, 0.20)))
    if any(el["ifc_class"] == "IfcShadingDevice" for el in data["elements"]):
        scene.layers.append(Layer("ARQ-PROTECCIONES", color=(0.55, 0.42, 0.28)))
    if any(el["ifc_class"] == "IfcRoof" for el in data["elements"]):
        scene.layers.append(Layer("ARQ-CUBIERTAS", color=(0.65, 0.28, 0.18)))
    if any(el["ifc_class"] in ("IfcBeam", "IfcMember") for el in data["elements"]):
        scene.layers.append(Layer("ARQ-ESTRUCTURA", color=(0.69, 0.48, 0.28)))
    for name in ("ARQ-MUROS", "ARQ-PILARES"):
        scene.layers.append(Layer(name, color=(0.72, 0.72, 0.70)))
    if any(el["ifc_class"] == "IfcSlab" for el in data["elements"]):
        scene.layers.append(Layer("ARQ-FORJADOS", color=(0.65, 0.65, 0.68)))
    if any((el.get("enums") or {}).get("PredefinedType") == "CEILING" for el in data["elements"]):
        scene.layers.append(Layer("ARQ-TECHOS", color=(0.92, 0.92, 0.88)))
    if any(el["ifc_class"] in ("IfcDoor", "IfcWindow") for el in data["elements"]):
        scene.layers.append(Layer("ARQ-CARPINTERIA", color=(0.62, 0.45, 0.30)))
    if any(el["ifc_class"] == "IfcSpace" for el in data["elements"]):
        # rooms are volumes of air: off and translucent, so walls stay in view
        scene.layers.append(
            Layer("ARQ-RECINTOS", visible=False, color=(0.55, 0.75, 0.95), opacity=0.35)
        )

    def paint(name):
        """Face attrs of a piece's material, created in the document once."""
        from core.materials import Material

        mats = scene.materials
        if name not in mats:
            low = name.lower()
            color, opacity = (0.75, 0.75, 0.72), None
            for key, c, op in PART_LOOKS:
                if key in low:
                    color, opacity = c, op
                    break
            mats[name] = Material(name, color=color, opacity=opacity)
        attrs = mats[name].face_attrs()
        if mats[name].opacity is not None:
            attrs["back"] = True  # glass: seen from both sides
        return attrs

    reglas_entrega = _reglas_entrega()
    for el in data["elements"]:
        mesh = Mesh()
        caras_originales = {}
        parts = el.get("parts") or []
        for f in el["faces"]:
            outer = [V(*local(p)) for p in f["outer"]]
            holes = [[V(*local(p)) for p in h] for h in f.get("holes", [])] or None
            face = mesh.add_face(outer, holes)
            if face is not None:
                caras_originales[face] = f
            k = f.get("part")
            if k is not None and parts[k].get("material") and face is not None:
                face.attrs = dict(paint(parts[k]["material"]))
        if not mesh.faces:
            raise ValueError("Elemento sin geometría: %s" % el["id"])
        if el["ifc_class"] == "IfcRoof" or el.get("params", {}).get("height_constraint") == "roof":
            _ocultar_costuras_coplanares(mesh, caras_originales)
        g = Group(mesh, name=el.get("name") or el["ifc_class"])
        g.layer = (
            "ARQ-PLUVIALES"
            if el.get("params", {}).get("drainage")
            else "ARQ-MOBILIARIO"
            if el.get("params", {}).get("furniture_type")
            else "ARQ-CUBIERTAS"
            if (el.get("params") or {}).get("roof_finish")
            else "ARQ-TECHOS"
            if (el.get("enums") or {}).get("PredefinedType") == "CEILING"
            else "ARQ-DEFENSAS"
            if (el.get("params") or {}).get("defense_type")
            else layer_of.get(el["ifc_class"])
        )
        tag = {"class": el["ifc_class"], "name": g.name, "guid": el["guid"]}
        if el.get("level"):
            tag["storey"] = {"name": el["level"], "elevation": levels.get(el["level"], 0.0)}
            if data["version"] == 3 and el.get("level_id"):
                row = next((v for v in data["levels"] if v.get("id") == el["level_id"]), None)
                if row is None:
                    raise ValueError("Nivel no encontrado en el contrato: " + str(el["level_id"]))
                tag["storey"].update(id=row["id"], guid=row["guid"])
        if el.get("material"):
            tag["material"] = el["material"]
        if el.get("type_name"):
            tag["type"] = el["type_name"]
        _etiqueta_material_muro(tag, el)
        _etiqueta_eje_muro(tag, el, (ox, oy, oz))
        entrega = _entrega_ifc(el, tag, reglas_entrega)
        if entrega:
            tag["delivery"] = entrega
        if el.get("psets"):
            tag["psets"] = el["psets"]
        if el.get("quantities"):
            tag["quantities"] = el["quantities"]
        if el.get("enums"):
            # enumerated attributes (IfcCovering .CEILING., door operation)
            tag["enums"] = el["enums"]
        if el.get("attributes"):
            tag["attributes"] = el["attributes"]
        if el.get("fills"):
            # IfcRelFillsElement: the hole (IfcOpeningElement) it fills
            tag["fills"] = el["fills"]
        if el.get("status"):
            # fase de reforma: IngeTrazo la escribe en el Status del Pset_*Common
            tag["status"] = el["status"]
        if el.get("openings"):
            tag["openings"] = [_etiqueta_hueco(el, hueco, local) for hueco in el["openings"]]
        g.ifc = tag
        record = {k: v for k, v in el.items() if k not in ("faces",)}
        if parts:
            # the Parts tray: the pieces and their sizes (a carpentry schedule)
            record["parts"] = [
                {k: p.get(k) for k in ("name", "role", "material", "volume")} for p in parts
            ]
        g.ext = {"arquitectura_ingecad": {"schema": 3, "source_id": el["id"], **record}}
        scene.groups.append(g)
    _capas_por_planta(scene, levels)
    _crear_plantas_referencia(scene, data.get("plan_references", []), local)
    _crear_ayudas_virtuales(scene, data.get("virtual_partitions", []), local)
    if data.get("virtual_partitions"):
        monitor = _auxiliar_revision("_arq_virtuales")
        for grupo in scene.groups:
            info = grupo.ext.get("arquitectura_ingecad", {})
            if info.get("kind") != "virtual_partition":
                info["virtual_geometry"] = monitor.firma_geometria(grupo)
    stored = {"models": {data.get("project", {}).get("name") or "modelo": definition(data)}}
    if offset:
        stored["survey_offset"] = list(offset)
    scene.plugin_data = {DATA_KEY: stored}
    return scene


def _grupos(grupos):
    """También recorre los contenedores de una importación sincronizada."""
    for grupo in grupos:
        yield grupo
        yield from _grupos(grupo.children or [])


def check_scene(scene, data):
    """Identity and quantity checks after the official reader."""
    from core.bim import collect_objects

    want = {el["id"]: el for el in data["elements"]}
    got = {}
    grupos = list(_grupos(scene.groups))
    for g in grupos:
        info = (getattr(g, "ext", None) or {}).get("arquitectura_ingecad") or {}
        uid = info.get("source_id")
        if uid is None:
            continue
        if info.get("kind") in ("virtual_partition", "plan_reference"):
            continue
        if uid in got:
            raise RuntimeError("Identificador BIM duplicado al releer: %s" % uid)
        got[uid] = g
    if set(got) != set(want):
        raise RuntimeError(
            "El IGZ no conserva los elementos: faltan %s" % sorted(set(want) - set(got))
        )
    esperadas = {p["id"]: p for p in data.get("virtual_partitions", [])}
    ayudas = [
        g
        for g in grupos
        if ((getattr(g, "ext", None) or {}).get("arquitectura_ingecad") or {}).get("kind")
        == "virtual_partition"
    ]
    identificadores = [g.ext["arquitectura_ingecad"]["source_id"] for g in ayudas]
    if len(identificadores) != len(set(identificadores)) or set(identificadores) != set(esperadas):
        raise RuntimeError("El IGZ no conserva las identidades de las particiones virtuales")
    for grupo in ayudas:
        registro = esperadas[grupo.ext["arquitectura_ingecad"]["source_id"]]
        if (
            grupo.ifc
            or grupo.mesh.faces
            or grupo.layer != "ARQ-PARTICIONES-VIRTUALES"
            or len(grupo.mesh.edges) != len(registro["points"]) - 1
            or grupo.ext["arquitectura_ingecad"].get("record") != registro
        ):
            raise RuntimeError("El IGZ no conserva la ayuda de partición virtual")
    report = []
    for obj in collect_objects(scene):
        g = obj["group"]
        el = want[g.ext["arquitectura_ingecad"]["source_id"]]
        if obj["volume"] is None:
            raise RuntimeError("Sólido no estanco en IngeTrazo: %s" % el["id"])
        # IngeTrazo keeps positions in single precision (QVector3D): allow
        # their float32 rounding, never a geometric difference. The volume
        # is measured here in double precision about the solid's own first
        # vertex: IngeTrazo's takeoff sums the triple products in float32
        # with world coordinates, which loses ~1e-4 m3 on a door 35 m from
        # the origin (REGISTRO_UPSTREAM T-09); that is not the model's error.
        vol = _volume64(obj["group"])
        offset = ((getattr(scene, "plugin_data", None) or {}).get(DATA_KEY) or {}).get(
            "survey_offset"
        )
        if abs(vol - el["volume"]) > _float32_volume_tolerance(el, offset):
            raise RuntimeError(
                "Volumen distinto en %s: %.6f != %.6f" % (el["id"], vol, el["volume"])
            )
        report.append((el["ifc_class"], el["id"], vol, el["volume"]))
    return report


def _volume64(group):
    """Enclosed volume of a top-level group's mesh, in double precision,
    with the coordinates taken from its first vertex (no cancellation)."""
    total, ref = 0.0, None
    for f in group.mesh.faces:
        for tri in f.triangulate():
            pts = [(float(p.x()), float(p.y()), float(p.z())) for p in tri]
            if ref is None:
                ref = pts[0]
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = [
                (x - ref[0], y - ref[1], z - ref[2]) for x, y, z in pts
            ]
            total += (
                ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
            ) / 6.0
    return abs(total)


def _float32_volume_tolerance(el, offset=None):
    """Bound of the volume change caused by rounding every vertex to
    float32: surface area x largest coordinate x 2^-23 (x2 for safety),
    with the coordinates IngeTrazo holds (after ``offset``)."""
    import math

    big, area = 1.0, 0.0
    ox, oy, oz = offset or (0.0, 0.0, 0.0)
    for f in el["faces"]:
        pts = [(p[0] - ox, p[1] - oy, p[2] - oz) for p in f["outer"]]
        big = max(big, *(abs(c) for p in pts for c in p))
        n = [0.0, 0.0, 0.0]
        for i in range(len(pts)):
            x0, y0, z0 = pts[i]
            x1, y1, z1 = pts[(i + 1) % len(pts)]
            n[0] += (y0 - y1) * (z0 + z1)
            n[1] += (z0 - z1) * (x0 + x1)
            n[2] += (x0 - x1) * (y0 + y1)
        area += 0.5 * math.sqrt(sum(c * c for c in n))
    return 2.0 * area * big * 2.0**-23


def to_igz(contract_path, igz_path, offset="auto"):
    """``offset``: "auto" (IngeTrazo's rule), None or an (x, y, z) to reuse
    (a second model in a document that was already moved)."""
    from core.scene import Scene
    from formats.igz import load_into, save_scene

    data = read_contract(contract_path)
    if offset == "auto":
        offset = survey_offset(data)
    scene = build_scene(data, offset)
    save_scene(scene, Path(igz_path))
    loaded = Scene()
    load_into(loaded, Path(igz_path))
    return data, loaded, check_scene(loaded, data)


# -- inside IngeTrazo ----------------------------------------------------------------------


def _soldador():
    """Un Soldador de geom/soldadura.py, de la copia compartida (arq_shared)."""
    import importlib

    __import_edit().shared()
    return importlib.import_module("_arquitectura_shared.geom.soldadura").Soldador()


@cache
def _paquete_auxiliares():
    """Una identidad de código por carpeta, independiente del nombre de instalación."""
    import hashlib
    import importlib.util
    import sys
    from importlib.machinery import ModuleSpec

    carpeta = Path(__file__).resolve().parent
    huella = hashlib.sha256(str(carpeta).encode("utf-8")).hexdigest()
    nombre = "_arquitectura_aux_" + huella
    especificacion = ModuleSpec(nombre, loader=None, is_package=True)
    especificacion.submodule_search_locations = [str(carpeta)]
    paquete = importlib.util.module_from_spec(especificacion)
    # El paquete solo identifica la carpeta: no conserva ventanas ni modelos.
    sys.modules.setdefault(nombre, paquete)
    return nombre


def __import_edit():
    return _auxiliar_revision("_arq_edit")


def _auxiliar_revision(nombre):
    """Reutiliza el código; Python serializa su carga y retira los módulos fallidos."""
    from importlib import import_module

    if not isinstance(nombre, str) or not nombre.isidentifier():
        raise ValueError("El auxiliar debe ser un módulo compañero de esta extensión")
    # El importador nativo mantiene sys.modules y su cerrojo. No se cachean
    # resultados de escena ni errores; una carga fallida se puede reintentar.
    return import_module("." + nombre, _paquete_auxiliares())


def setup(app):
    requeridos = (
        "_arqbim_sync.py",
        "_arq_virtuales.py",
        "_arq_virtuales_escena.py",
        "_arq_edit.py",
        "_arq_metrado.py",
        "_arq_revision.py",
        "_arq_presentacion.py",
        "arq_shared/perfiles.py",
    )
    for nombre in requeridos:
        if not (Path(__file__).parent / nombre).is_file():
            raise RuntimeError(
                "Falta "
                + nombre
                + ". Copie la carpeta arquitectura_ingetrazo completa y reinicie IngeTrazo."
            )
    app.key = DATA_KEY  # our data under our own key, whatever file loaded us

    def open_arqbim(path):
        if not Path(__file__).with_name("_arqbim_sync.py").is_file():
            raise RuntimeError(
                "Falta _arqbim_sync.py junto a arquitectura_bim.py en la carpeta de "
                "extensiones de IngeTrazo. Copie todos los ficheros y subcarpetas "
                "de la carpeta arquitectura_ingetrazo del ZIP."
            )
        if any(
            not Path(__file__).with_name(name).exists() for name in ("_arq_edit.py", "arq_shared")
        ):
            raise RuntimeError(
                "Instale arquitectura_ingetrazo completa, incluidos _arq_edit.py y arq_shared."
            )
        sync = _auxiliar_revision("_arqbim_sync")
        stored = __import_edit().leer(app)
        avisos, perdidas = [], []
        previo = (stored.get("models") or {}).get(Path(path).name) or {}
        anterior = previo.get("editing") or {}
        if anterior and anterior.get("current") != anterior.get("origin"):
            # La reimportación sustituye la revisión: las propuestas solo vuelven con Deshacer.
            perdidas.append(
                "Las propuestas de " + Path(path).name + " no exportadas a .arqcambios se "
                "descartan con la reimportación (Deshacer las recupera)."
            )
        if (previo.get("virtual_partitions") or []) != (
            previo.get("virtual_partitions_origen") or previo.get("virtual_partitions") or []
        ):
            perdidas.append(
                "Los límites virtuales movidos en IngeTrazo vuelven a la posición de "
                + Path(path).name
                + " (Deshacer los recupera)."
            )
        # a second model goes where the first one went (same offset)
        previous = stored.get("survey_offset")
        with tempfile.TemporaryDirectory(prefix="arqbim_") as directory:
            tmp = Path(directory) / (Path(path).stem + ".igz")
            data, scene, _report = to_igz(path, tmp, offset=tuple(previous) if previous else "auto")
            offset = ((scene.plugin_data or {}).get(DATA_KEY) or {}).get("survey_offset")
            command = sync.prepare(
                app.scene, scene, data, Path(path).name, definition(data, Path(path).name)
            )
            if command is not None:
                app.viewport.history.execute(command)
                if app.viewport.history.last_error:
                    raise RuntimeError(app.viewport.history.last_error)
                # Solo ahora es cierto: el mismo archivo, sin cambios, no descarta nada.
                avisos.extend(perdidas)
                if command.restaurados:
                    nombres = command.restaurados
                    avisos.append(
                        "%d elemento(s) movidos o editados en IngeTrazo vuelven a la geometría de "
                        "IngeCAD: %s%s."
                        % (len(nombres), ", ".join(nombres[:5]), "…" if len(nombres) > 5 else "")
                    )
                notify = getattr(app.viewport, "notify_scene_changed", None)
                if callable(notify):
                    notify()
                app.viewport.update()
        if offset:
            avisos.append(
                "Modelo desplazado cerca del origen (coordenadas lejanas, regla de IngeTrazo): "
                "desplazamiento %.0f, %.0f, %.0f m" % tuple(offset)
            )
        if avisos:
            note = " ".join(avisos)
            try:
                app.window.statusBar().showMessage(note, 10000)
            except ERRORES_ACCION:  # sin barra de estado el mismo aviso se imprime en consola
                pass
            print(note)
        return True

    def ask_and_open():
        from PySide6.QtWidgets import QFileDialog

        path, _ = QFileDialog.getOpenFileName(
            app.window, "Importar arquitectura IngeCAD", "", "Arquitectura BIM (*.arqbim)"
        )
        if path:
            try:
                return open_arqbim(path)
            except ERRORES_ACCION as exc:  # tell the user, do not fail silently
                # El menú informa una vez; la traza técnica queda disponible sin relanzar a Qt.
                logging.getLogger(__name__).exception("No se pudo importar %s", Path(path).name)
                from PySide6.QtWidgets import QMessageBox

                QMessageBox.warning(
                    app.window,
                    "Importar arquitectura IngeCAD",
                    "No se pudo importar %s:\n\n%s: %s"
                    % (Path(path).name, type(exc).__name__, exc),
                )
                return False
        return False

    import sys
    from types import SimpleNamespace

    if hasattr(app, "add_panel") and Path(__file__).with_name("_arq_edit.py").is_file():
        __import_edit().setup(app, SimpleNamespace(build_scene=build_scene))
        # El observador pertenece a la integración interactiva, igual que el
        # panel. La consulta de menús y metadatos no carga el núcleo del modelador.
        paquete_compartido = __import_edit().shared().__package__
        import importlib

        calculo_virtual = importlib.import_module(paquete_compartido + ".recintos_virtuales")
        soldadura = importlib.import_module(paquete_compartido + ".geom.soldadura")
        sincronizador = _auxiliar_revision("_arqbim_sync")
        _auxiliar_revision("_arq_virtuales").instalar(
            app,
            SimpleNamespace(
                build_scene=build_scene,
                definition=definition,
                recalcular=calculo_virtual.recalcular,
                digest=sincronizador.digest,
                recorrer=_grupos,
                leer=__import_edit().leer,
                tolerancia=soldadura.TOLERANCIA,
                escena=_auxiliar_revision("_arq_virtuales_escena"),
            ),
        )
    app.add_file_opener(SUFFIX, open_arqbim)
    app.add_menu_action("Importar arquitectura IngeCAD (.arqbim)…", ask_and_open)
    import importlib

    paquete = __import_edit().shared().__package__
    perfiles = importlib.import_module(paquete + ".perfiles")
    if perfiles.incluye(perfiles.perfil_activo(), perfiles.BIM):
        _auxiliar_revision("_arq_revision").setup(
            app, _auxiliar_revision("_arq_metrado"), _auxiliar_revision("_arq_presentacion")
        )


if __name__ == "__main__":
    import sys

    args = sys.argv[1:]
    if len(args) not in (2, 3):
        raise SystemExit(__doc__)
    sys.path.insert(0, str(Path.cwd()))
    data, scene, report = to_igz(args[0], args[1])
    print("IGZ releído con el lector oficial: %d elementos, todos estancos" % len(report))
    if len(args) == 3:
        from formats.ifc import save_ifc

        n = save_ifc(scene, args[2], project_name=data["project"]["name"])
        print("IFC escrito con formats.ifc: %d elementos" % n)
