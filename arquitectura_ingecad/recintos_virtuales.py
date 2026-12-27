# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recalcula recintos asociativos desde registros con los motores del editor.
import math
from copy import deepcopy
from itertools import pairwise

from . import cabinets as C
from . import space_envelope as SE
from . import superficies_calculo as SU
from .exchange import crear_techo as _ceiling
from .geom import junctions as J
from .geom import polygon as P
from .geom.bands import solve_records
from .geom.regiones import region
from .recintos_modelo import crear_elemento, vincular_nivel
from .sections import column_geometry


def _piezas(elemento):
    return [
        pieza
        for exterior, patios in elemento.get("footprint", [])
        for pieza in region(exterior, patios)["pieces"]
    ]


def _combinar(anterior, nuevo):
    resultado = {**deepcopy(anterior), **nuevo}
    resultado["params"] = {**deepcopy(anterior.get("params", {})), **nuevo["params"]}
    resultado["psets"] = deepcopy(anterior.get("psets", {}))
    for nombre, propiedades in nuevo["psets"].items():
        resultado["psets"][nombre] = {
            **resultado["psets"].get(nombre, {}),
            **propiedades,
        }
    if nuevo["ifc_class"] == "IfcSpace" and "virtual_boundaries" not in nuevo["params"]:
        resultado["params"].pop("virtual_boundaries", None)
    return resultado


def techo_generado(elemento, espacio_id):
    """Solo el derivado propio puede darse de baja; otros recubrimientos se conservan."""
    return (
        elemento["id"] == espacio_id + "-techo"
        and elemento["ifc_class"] == "IfcCovering"
        and elemento.get("psets", {}).get("ARQ_IngeCAD", {}).get("Recinto")
        == espacio_id
    )


def recalcular(contrato, snapshot, particiones):
    """Prepara una copia completa; nunca modifica la fuente ni sustituye un límite por una caja."""
    if particiones == contrato.get("virtual_partitions", []):
        return deepcopy(contrato)
    if not snapshot or "options" not in snapshot:
        raise ValueError(
            "Reexporte el modelo con los parámetros de cálculo de recintos actuales"
        )
    identidades = set()
    for particion in particiones:
        if particion["id"] in identidades:
            raise ValueError("Identidad repetida de partición virtual")
        identidades.add(particion["id"])
        if (
            not math.isfinite(particion["base"])
            or not math.isfinite(particion["height"])
            or particion["height"] <= 0
        ):
            raise ValueError("Altura o base de partición virtual no válida")
        puntos = particion["points"]
        if len(puntos) < 2 or any(
            len(p) != 2 or not all(math.isfinite(x) for x in p) for p in puntos
        ):
            raise ValueError("Puntos de partición virtual no válidos")
        if any(math.dist(a, b) <= 1e-8 for a, b in pairwise(puntos)):
            raise ValueError("Tramo degenerado de partición virtual")
    registros = snapshot["records"]
    muros = [(i, r) for i, r in registros.items() if r["kind"] == "wall"]
    pilares = [
        (i, {**r, "polygon": column_geometry(r["center"], r)["footprint"]})
        for i, r in registros.items()
        if r["kind"] == "column"
    ]
    frentes = [r for r in registros.values() if r.get("cabinet_mode") == "tabique"]
    red = C.red_recintos_desde_registros(
        solve_records(muros, pilares, particiones), frentes
    )
    especificaciones = J.walls_from_records(muros)
    red_util = SU.useful_result(
        especificaciones, pilares, records=muros, partitions=particiones
    )
    if red_util is not None:
        red_util = C.red_recintos_desde_registros(red_util, frentes)
    limites = [
        {
            **r,
            "pieces": region(r["outer"], r.get("holes", []))["pieces"],
            "limit_type": "forjado",
        }
        for r in registros.values()
        if r["kind"] == "slab"
    ]
    por_muro = {r["id"]: r for _, r in muros}
    specs = {e.id: e for e in especificaciones}
    armarios = []
    for r in registros.values():
        if (
            r.get("cabinet_mode") in ("adosado", "tabique")
            and r.get("wall_id") in specs
        ):
            base = float(por_muro[r["wall_id"]].get("base", 0)) + r["sill"]
            armarios.append(
                (C.footprint(specs[r["wall_id"]], r), base, base + r["height"], r["id"])
            )
    salida = deepcopy(contrato)
    originales = {e["id"]: e for e in contrato["elements"]}
    nuevos = {}
    recintos = []
    criterio_armarios = snapshot["options"]["armarios_superficie_util"]
    for anterior in contrato["elements"]:
        if anterior["ifc_class"] != "IfcSpace":
            continue
        identidad = anterior["id"]
        registro = registros.get(identidad)
        if registro is None:
            raise ValueError("Falta el registro original del recinto " + identidad)
        if registro.get("boundary_mode") == "polyline":
            continue
        recinto, motivo = SE.outline(registro, red)
        if recinto is None:
            raise ValueError(
                "El recinto no puede resolverse: " + identidad + " (" + motivo + ")"
            )
        envolvente = SE.resolve(registro, recinto, limites)
        efectivo = SE.effective(registro, envolvente)
        util = SE.outline(efectivo, red_util)[0] if red_util is not None else None
        obstaculos = C.obstacles(None, efectivo, recinto, armarios)
        elemento = crear_elemento(
            identidad,
            efectivo,
            recinto,
            envolvente,
            util,
            obstaculos,
            criterio_armarios,
            anterior.get("psets", {}).get("ARQ_Usos", {}),
            snapshot["options"]["usar_usos"],
            salida["issues"],
            snapshot.get("huecos_planta", ()),
        )
        nuevos[identidad] = _combinar(anterior, elemento)
        recintos.append(nuevos[identidad])
        if envolvente["ceiling_cells"]:
            techo = _ceiling(
                identidad,
                efectivo,
                recinto,
                efectivo["base"] + efectivo["height"],
                elemento["level"],
                envolvente["ceiling_cells"],
            )
            vincular_nivel(techo, {nivel["name"]: nivel for nivel in salida["levels"]})
            anterior = originales.get(techo["id"])
            if anterior is not None and not techo_generado(anterior, identidad):
                raise ValueError("El identificador del techo pertenece a otro elemento")
            nuevos[techo["id"]] = _combinar(anterior, techo) if anterior else techo
    # Un límite que ya no separa las semillas no puede dejar dos recintos que
    # se midan dos veces. Se rechaza la propuesta antes de tocar la escena.
    piezas_actuales = {e["id"]: _piezas(e) for e in recintos}
    piezas_previas = {e["id"]: _piezas(originales[e["id"]]) for e in recintos}
    cajas = {identidad: P.bbox(piezas) for identidad, piezas in piezas_actuales.items()}
    for indice, primero in enumerate(recintos):
        for segundo in recintos[:indice]:
            a, b = primero["id"], segundo["id"]
            if primero["level"] != segundo["level"] or P.boxes_apart(
                cajas[a], cajas[b]
            ):
                continue
            area = P.overlap_area(piezas_actuales[a], piezas_actuales[b])
            previa = P.overlap_area(piezas_previas[a], piezas_previas[b])
            if area > 1e-8 and previa <= 1e-8:
                raise ValueError(
                    "La partición deja recintos superpuestos; revise el límite y sus semillas"
                )
    espacios = {recinto["id"] for recinto in recintos}
    elementos = []
    for anterior in salida["elements"]:
        propietario = anterior.get("psets", {}).get("ARQ_IngeCAD", {}).get("Recinto")
        if propietario in espacios and techo_generado(anterior, propietario):
            continue
        identidad = anterior["id"]
        elementos.append(nuevos.get(identidad, anterior))
        # La exportación del editor sitúa el techo junto a su recinto. Ese
        # orden permite restituir exactamente el contrato al deshacer el límite.
        if identidad in espacios and identidad + "-techo" in nuevos:
            elementos.append(nuevos[identidad + "-techo"])
    salida["elements"] = elementos
    salida["virtual_partitions"] = deepcopy(particiones)
    return salida

crear_techo = _ceiling
