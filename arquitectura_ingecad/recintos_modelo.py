# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera el mismo recinto y sus cantidades para la exportación y la revisión en el modelador.
from . import cabinets as C
from . import superficies_calculo as SU
from .huecos_planta import descontar


def vincular_nivel(elemento, niveles_por_nombre):
    """La asignación del techo y del resto del contrato usa el mismo catálogo."""
    nivel = niveles_por_nombre.get(elemento.get("level"))
    if nivel and nivel.get("id"):
        elemento["level_id"] = nivel["id"]
        elemento["params"]["level_offset"] = (
            float(elemento["params"].get("base", 0)) - nivel["elevation"]
        )


def crear_elemento(
    ident, m, room, envelope, room_u, obstacles, criterio_armarios, usos, by_use, issues, huecos=()
):
    from .exchange import crear_elemento as _element
    from .iluminacion_datos import datos_de

    iluminacion = datos_de(m)
    name = m.get("name") or "Recinto"
    level = m.get("level") or "Planta baja"
    height = m["height"]
    volume = gross_volume = envelope["volume"]
    faces = envelope["faces"]
    net_room = room
    el = _element(ident, "IfcSpace", m, faces, volume, room["area"], level)
    room_u = C.useful_by_criterion(room_u or room, obstacles, criterio_armarios)
    room_u, escalera = descontar(m, room_u, huecos)
    ev = SU.evaluate(m, room, room_u, by_use=by_use, escalera=escalera)
    exterior = (m.get("enclosure") or "interior") != "interior"
    # tipo IFC del recinto: INTERNAL, o EXTERNAL para terrazas y porches
    el["enums"] = {"PredefinedType": "EXTERNAL" if exterior else "INTERNAL"}
    el["psets"] = {
        "ARQ_Usos": {k: v for k, v in usos.items() if k != "TipoDeEdificio"},
        "Pset_SpaceCommon": {
            k: v
            for k, v in (
                ("Reference", m.get("number") or None),
                ("IsExternal", exterior),
            )
            if v is not None
        },
        "ARQ_Recinto": {
            k: v
            for k, v in (
                ("Uso", m.get("use") or None),
                ("Acondicionado", m.get("conditioned")),
                ("SourceId", ident),
                ("NetVolume", volume),
                ("NetFloorArea", net_room["area"]),
                ("Height", height),
                ("CriterioAltura", "máxima libre"),
                ("CriterioSuperficie", ev["criterion"]),
                ("SuperficieUtil", ev["useful"]),
                ("CoeficienteComputo", ev["factor"]),
                ("SuperficieArmarios", C.occupied_area(room, obstacles)),
                ("ArmariosEnSuperficieUtil", criterio_armarios),
                # La deducción geométrica conserva su precisión; cero significa que no hay.
                ("SuperficieEscalera", escalera),
                ("SuperficieComputable", ev["computable"]),
                ("Habitable", ev["habitable"]),
                ("Clase", m.get("enclosure") or "interior"),
                ("UnidadDeUso", m.get("unidad_uso") or None),
                ("TipoDeUnidad", m.get("unidad_tipo") or None),
                ("ViviendaAccesible", True if m.get("unidad_accesible") else None),
                ("CaudalAdmision", (m.get("ventilacion") or {}).get("admision")),
                ("CaudalExtraccion", (m.get("ventilacion") or {}).get("extraccion")),
                ("PotenciaIluminacion", iluminacion.get("potencia")),
                ("PotenciaIluminacionPorM2", iluminacion.get("densidad")),
                ("IluminanciaMedia", iluminacion.get("lux")),
                ("ControlIluminacion", iluminacion.get("control")),
                ("Techo", m["upper_limit"]),
                ("LimitantesSuperiores", ", ".join(m["upper_limit_ids"])),
                ("LimitantesInferiores", ", ".join(m["lower_limit_ids"])),
            )
            if v is not None
        },
    }
    try:
        from .cte_usos import pset as _cte_pset

        cte = _cte_pset(m.get("cte"))
    except ValueError as exc:
        issues.append(
            f"Recinto {name}: clasificación normativa no válida ({exc}); se omite"
        )
        cte = {}
    if cte:
        el["psets"]["ARQ_ClasificacionCTE"] = cte
    el["params"].update(seed=list(map(float, m["seed"])))
    el["footprint"] = [
        [
            [list(q) for q in room["outer"]],
            [[list(q) for q in h] for h in room["holes"]],
        ]
    ]
    if room.get("virtual_boundaries"):
        # particiones virtuales que lo limitan (contrato: virtual_partitions)
        el["params"]["virtual_boundaries"] = list(room["virtual_boundaries"])
    el["quantities"] = {
        "Height": height,
        "GrossFloorArea": room["area"],
        "NetFloorArea": net_room["area"],
        "GrossPerimeter": room["perimeter"],
        "NetPerimeter": net_room["perimeter"],
        "GrossVolume": gross_volume,
        "NetVolume": volume,
    }
    if envelope["ceiling_cells"]:
        # the room is the air below the false ceiling (Qto_SpaceBaseQuantities)
        el["quantities"]["FinishCeilingHeight"] = height
    return el
