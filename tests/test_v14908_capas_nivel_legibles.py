# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las capas de nivel se llaman con el código del nivel (ARQ-MUROS@P00) y las anteriores se renombran.
import uuid

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


def _muro(sesion):
    cambio = modulo(sesion.plugin, "architectural_v10").create_wall((0, 0), (6, 0), 0.3, 2.7, 0)
    modulo(sesion.plugin, "transactions").apply_architectural_change(sesion.tool("MURO").ctx, cambio)
    return cambio.entity


def _con_niveles(plugin):
    sesion = Session(plugin)
    sesion.plugin = plugin
    muro = _muro(sesion)
    niveles = modulo(plugin, "levels")
    datos = niveles.load(sesion.document)
    datos["levels"] += [{"id": uuid.uuid4().hex, "name": "Planta primera", "elevation": 3.2},
                        {"id": uuid.uuid4().hex, "name": "Sótano", "elevation": -3.0}]
    niveles.apply(sesion.tool("MURO").ctx, datos)
    return sesion, muro, niveles.load(sesion.document)


def test_codigos_por_cota_y_estables_al_anadir_un_nivel(plugin):
    niveles = modulo(plugin, "levels")
    lista = [{"id": "b", "elevation": 0.0}, {"id": "a", "elevation": 3.0},
             {"id": "s", "elevation": -3.0}, {"id": "t", "elevation": 6.0}]
    niveles.completar_codigos(lista)
    assert {v["id"]: v["codigo"] for v in lista} == {"b": "P00", "a": "P01", "t": "P02", "s": "S01"}
    lista.append({"id": "entre", "elevation": 1.5})
    niveles.completar_codigos(lista)
    assert lista[-1]["codigo"] == "P03" and lista[0]["codigo"] == "P00"


def test_las_capas_de_nivel_llevan_el_codigo(plugin):
    sesion, muro, datos = _con_niveles(plugin)
    assert muro.dxf.layer == "ARQ-MUROS@P00"
    nombres = {capa.dxf.name for capa in sesion.document.doc.layers}
    assert {"ARQ-MUROS@P00", "ARQ-MUROS@P01", "ARQ-MUROS@S01"} <= nombres
    assert not [n for n in nombres if "@" in n and len(n.rsplit("@", 1)[-1]) == 12]


def test_las_capas_anteriores_se_renombran_con_su_estado_y_se_deshace(plugin):
    sesion, muro, datos = _con_niveles(plugin)
    capas = modulo(plugin, "level_layers")
    dibujo = sesion.document.doc
    baja = next(v["id"] for v in datos["levels"] if v["codigo"] == "P00")
    # Dibujo de una versión anterior: la capa del nivel con 12 cifras, inutilizada.
    anterior = "ARQ-MUROS" + capas.sufijo_anterior(baja)
    for capa in [c for c in dibujo.layers if c.dxf.name.endswith("@P00")]:
        for entidad in dibujo.modelspace():
            if entidad.dxf.layer == capa.dxf.name:
                entidad.dxf.layer = capa.dxf.name.replace("@P00", capas.sufijo_anterior(baja))
        dibujo.layers.new(capa.dxf.name.replace("@P00", capas.sufijo_anterior(baja)),
                          dxfattribs=capa.dxfattribs(drop={"handle", "owner", "name"}))
        dibujo.layers.remove(capa.dxf.name)
    dibujo.layers.get(anterior).freeze()
    assert muro.dxf.layer == anterior

    sesion.history.execute(capas.RouteLevels())
    assert muro.dxf.layer == "ARQ-MUROS@P00"
    assert dibujo.layers.get("ARQ-MUROS@P00").is_frozen()
    assert anterior not in dibujo.layers

    sesion.history.undo()
    assert muro.dxf.layer == anterior and dibujo.layers.get(anterior).is_frozen()
    sesion.history.redo()
    assert muro.dxf.layer == "ARQ-MUROS@P00" and anterior not in dibujo.layers
