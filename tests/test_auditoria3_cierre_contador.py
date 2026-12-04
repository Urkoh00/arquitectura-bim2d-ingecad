# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ARQDIAG cuenta fuentes completas y no sus representaciones gráficas.
from copy import deepcopy

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_auditoria3_p3_modelo_completo import modelo_completo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def test_cuatro_muebles_de_planta_no_se_muestran_como_cero(plugin):
    sesion = Session(plugin)
    niveles = modulo(plugin, "levels")
    catalogo = niveles.load(sesion.document)
    catalogo["levels"].append({"id": "alta", "name": "Alta", "elevation": 3})
    niveles.apply(sesion.tool("MURO").ctx, catalogo)
    muebles = modulo(plugin, "muebles")
    for i, tipo in enumerate(
        ("mesa_comedor", "mesa_redonda", "mesa_ovalada", "armario_exento")
    ):
        datos = modulo(plugin, "muebles_catalogo").definicion(tipo)
        datos.update(level_id="alta", level="Alta", base=3)
        muebles.insertar(sesion.tool("MURO").ctx, (i * 4, 0), datos)
    antes = deepcopy([sesion.meta(e) for e in sesion.document.doc.modelspace()])
    profundidad = sesion.history.depth
    resultado = modulo(plugin, "diagnostico").elementos(sesion.document.doc)
    assert resultado["total"] == 4 and resultado["por_tipo"] == {"Mobiliario": 4}
    alta = next(p for p in resultado["por_nivel"] if p["id"] == "alta")
    assert alta["por_tipo"] == {"Mobiliario": 4}
    assert [sesion.meta(e) for e in sesion.document.doc.modelspace()] == antes
    assert sesion.history.depth == profundidad


def test_todos_los_tipos_fuente_sin_doblar_vistas_y_cubiertas(plugin):
    sesion = modelo_completo(plugin)
    diagnostico = modulo(plugin, "diagnostico")
    originales = [sesion.meta(e) or {} for e in sesion.document.doc.modelspace()]
    esperados = [
        d
        for d in originales
        if d.get("kind")
        in {
            "wall",
            "column",
            "opening",
            "space",
            "slab",
            "roof",
            "arq_view",
            "furniture",
        }
    ]
    for tipo in (
        "roof_edge",
        "roof_slope",
        "arq_view_detail",
        "opening_symbol",
        "column_detail",
    ):
        entidad = sesion.document.doc.modelspace().add_point((0, 0))
        modulo(plugin, "architectural")._xdata(
            sesion.document.doc.modelspace(), entidad, {"kind": tipo}
        )
    resultado = diagnostico.elementos(sesion.document.doc)
    assert resultado["total"] == len(esperados)
    assert resultado["por_tipo"]["Cubiertas inclinadas"] == 1
    assert resultado["por_tipo"]["Vistas derivadas"] == 1
    assert resultado["por_tipo"]["Mobiliario"] == 1
    assert (
        sum(sum(p["por_tipo"].values()) for p in resultado["por_nivel"])
        == resultado["total"]
    )
