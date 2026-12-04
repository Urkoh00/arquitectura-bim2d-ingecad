# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la partición cambia recintos con el mismo motor, cantidades e identidades.
from copy import deepcopy
from itertools import pairwise

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_defensas_y_particiones import _box
from tests.test_wall_tools import Session, draw

plugin = integracion.plugin


def caso(plugin, tmp_path, techo=False, planta=False):
    sesion = Session(plugin)
    _box(sesion)
    draw(sesion.tool("PARTICIONVIRTUAL"), (3, 0), (3, 5))
    for p in ((1.5, 2.5), (6, 2.5)):
        sesion.tool("RECINTO").on_point(p)
    if techo:
        entidad = next(
            e
            for e in sesion.document.doc.modelspace()
            if (sesion.meta(e) or {}).get("kind") == "space"
        )
        registro = sesion.meta(entidad)
        sesion.history.execute(
            modulo(plugin, "architectural_v10").EditArchitecturalCommand(
                entidad,
                {**registro, "ceiling": True, "height": 2.6, "height_mode": "manual"},
            )
        )
    if planta:
        lv = modulo(plugin, "levels")
        catalogo = lv.load(sesion.document)
        catalogo["levels"].append({"id": "alta", "name": "Alta", "elevation": 3})
        ctx = sesion.tool("MURO").ctx
        lv.apply(ctx, catalogo)
        puntos = [(0, 0), (8, 0), (8, 5), (0, 5), (0, 0)]
        for a, b in pairwise(puntos):
            sesion.history.execute(
                modulo(plugin, "architectural_v10").create_wall(
                    a, b, 0.3, 3, base=3, level_id="alta", level="Alta"
                )
            )
        muros, pilares, _, _ = modulo(plugin, "exchange").read_model(
            sesion.document.doc
        )
        red = modulo(plugin, "geom.bands").solve_records(muros, pilares)
        room, _ = modulo(plugin, "geom.spaces").space_at(
            modulo(plugin, "geom.spaces").network_at(red, 3), (4, 2.5)
        )
        sesion.history.execute(
            modulo(plugin, "wall_tools").create_space(
                (4, 2.5),
                room,
                name="Recinto alto",
                number="3",
                height=3,
                base=3,
                level="Alta",
                level_id="alta",
            )[0]
        )
    return sesion, sesion.export(tmp_path)


@pytest.mark.parametrize("techo", (False, True))
def test_areas_y_volumenes_analiticos_y_sin_tocar_otros_elementos(
    plugin, tmp_path, techo
):
    _sesion, contrato = caso(plugin, tmp_path, techo)
    recalcular = modulo(plugin, "recintos_virtuales").recalcular
    antes = deepcopy(contrato)
    virtuales = deepcopy(contrato["virtual_partitions"])
    virtuales[0]["points"] = [[4, 0], [4, 5]]
    nuevo = recalcular(contrato, contrato["roundtrip"], virtuales)
    assert contrato == antes
    recintos = [e for e in nuevo["elements"] if e["ifc_class"] == "IfcSpace"]
    previos = {e["id"]: e for e in contrato["elements"]}
    for indice, recinto in enumerate(recintos):
        assert recinto["guid"] == previos[recinto["id"]]["guid"]
        assert recinto["level_id"] == previos[recinto["id"]]["level_id"]
        assert recinto["plan_area"] == pytest.approx((4 - 0.15) * (5 - 0.30), abs=1e-8)
        altura = 2.6 if techo and indice == 0 else 3
        assert recinto["volume"] == pytest.approx(
            recinto["plan_area"] * altura, abs=1e-8
        )
        assert recinto["quantities"]["NetVolume"] == recinto["volume"]
        assert recinto["psets"]["ARQ_Recinto"]["NetFloorArea"] == recinto["plan_area"]
    for elemento in nuevo["elements"]:
        if elemento["ifc_class"] != "IfcSpace" and not elemento["id"].endswith(
            "-techo"
        ):
            assert elemento == previos[elemento["id"]]
    modulo(plugin, "exchange")
    from tests.test_c1_d2 import bridge

    bridge().validate_contract(nuevo)


def test_recalcular_sin_cambio_y_restituir_la_geometria_es_idempotente(
    plugin, tmp_path
):
    _, contrato = caso(plugin, tmp_path)
    recalcular = modulo(plugin, "recintos_virtuales").recalcular
    assert (
        recalcular(contrato, contrato["roundtrip"], contrato["virtual_partitions"])
        == contrato
    )
    vp = deepcopy(contrato["virtual_partitions"])
    vp[0]["points"] = [[4, 0], [4, 5]]
    nuevo = recalcular(contrato, contrato["roundtrip"], vp)
    assert (
        recalcular(nuevo, contrato["roundtrip"], contrato["virtual_partitions"])
        == contrato
    )


def test_recintos_hasta_cara_interior_de_muro_y_particion_real(plugin, tmp_path):
    sesion, _ = caso(plugin, tmp_path)
    sesion.history.execute(
        modulo(plugin, "architectural_v10").create_wall((0, 4), (8, 4), 0.2, 3)
    )
    contrato = sesion.export(tmp_path)
    virtuales = deepcopy(contrato["virtual_partitions"])
    virtuales[0]["points"] = [[4, 0], [4, 5]]
    nuevo = modulo(plugin, "recintos_virtuales").recalcular(
        contrato, contrato["roundtrip"], virtuales
    )
    recintos = [e for e in nuevo["elements"] if e["ifc_class"] == "IfcSpace"]
    assert len(recintos) == 2
    for recinto in recintos:
        # Muro exterior de 30 cm y partición real de 20 cm: se descuenta
        # su semiespesor desde los ejes. El límite virtual no resta superficie.
        assert recinto["plan_area"] == pytest.approx((4 - 0.15) * (4 - 0.15 - 0.10))
        assert recinto["quantities"]["NetVolume"] == pytest.approx(14.4375 * 3)
        puntos = [p for exterior, _ in recinto["footprint"] for p in exterior]
        assert min(p[1] for p in puntos) == pytest.approx(0.15)
        assert max(p[1] for p in puntos) == pytest.approx(3.90)


def test_particion_que_deja_recintos_superpuestos_se_rechaza_sin_mutar(
    plugin, tmp_path
):
    _, contrato = caso(plugin, tmp_path)
    antes = deepcopy(contrato)
    vp = deepcopy(contrato["virtual_partitions"])
    vp[0]["points"] = [[3, 1], [3, 4]]
    with pytest.raises(ValueError, match="superpuest"):
        modulo(plugin, "recintos_virtuales").recalcular(
            contrato, contrato["roundtrip"], vp
        )
    assert contrato == antes


@pytest.mark.parametrize("limite", ["manual", "forjado", "pilar"])
def test_el_resultado_coincide_con_una_nueva_exportacion_del_editor(
    plugin, tmp_path, limite
):
    from ezdxf.math import Matrix44

    sesion, _ = caso(plugin, tmp_path)
    if limite == "forjado":
        sesion.history.execute(
            modulo(plugin, "slabs").create(
                [(0, 0), (8, 0), (8, 5), (0, 5)], top=2.8, thickness=0.2
            )
        )
    if limite == "pilar":
        sesion.history.execute(
            modulo(plugin, "columns").column_command(
                (1, 1),
                {"shape": "rect", "width": 0.05, "depth": 0.05, "height": 3, "base": 0},
            )
        )
    contrato = sesion.export(tmp_path)
    nuevos = deepcopy(contrato["virtual_partitions"])
    nuevos[0]["points"] = [[4, 0], [4, 5]]
    calculado = modulo(plugin, "recintos_virtuales").recalcular(
        contrato, contrato["roundtrip"], nuevos
    )
    entidad = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "virtual_partition"
    )
    entidad.transform(Matrix44.translate(1, 0, 0))
    exportado = sesion.export(tmp_path)
    assert [e for e in calculado["elements"] if e["ifc_class"] == "IfcSpace"] == [
        e for e in exportado["elements"] if e["ifc_class"] == "IfcSpace"
    ]


def test_la_otra_planta_conserva_su_definicion_completa(plugin, tmp_path):
    _, contrato = caso(plugin, tmp_path, planta=True)
    vp = deepcopy(contrato["virtual_partitions"])
    vp[0]["points"] = [[4, 0], [4, 5]]
    nuevo = modulo(plugin, "recintos_virtuales").recalcular(
        contrato, contrato["roundtrip"], vp
    )
    originales = {e["id"]: e for e in contrato["elements"]}
    for elemento in nuevo["elements"]:
        if elemento["ifc_class"] == "IfcSpace" and elemento["level"] == "Alta":
            assert elemento == originales[elemento["id"]]
