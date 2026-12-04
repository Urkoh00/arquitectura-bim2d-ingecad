# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: un muro inválido no oculta los errores de otras carpinterías.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


@pytest.mark.parametrize("armario", [False, True])
def test_curva_invalida_no_oculta_hueco_de_otro_muro(plugin, armario):
    sesion = Session(plugin)
    arq = modulo(plugin, "architectural_v10")
    muro = arq.create_wall((0, 0), (4, 0), 0.3, 3)
    sesion.history.execute(muro)
    extra = (
        {"cabinet": True, "cabinet_mode": "nicho", "niche_depth": 0.2}
        if armario
        else {}
    )
    hueco = arq.create_opening(muro.entity, 1, width=0.9, **extra)
    sesion.history.execute(hueco)
    corrupto = arq.create_wall((10, 0), (14, 0), 0.3, 3)
    sesion.history.execute(corrupto)
    arch = modulo(plugin, "architectural")
    espacio = sesion.document.doc.modelspace()
    arch._xdata(espacio, hueco.entity, {**sesion.meta(hueco.entity), "offset": 3.8})
    arch._xdata(
        espacio, corrupto.entity, {**sesion.meta(corrupto.entity), "bulge": 100}
    )
    antes = deepcopy([sesion.meta(e) for e in espacio])
    problemas = modulo(plugin, "integrity").audit(sesion.document.doc)
    assert any(
        p["code"] == "hueco" and sesion.meta(hueco.entity)["id"] in p["ids"]
        for p in problemas
    )
    assert any(
        p["code"] == "datos" and sesion.meta(corrupto.entity)["id"] in p["ids"]
        for p in problemas
    )
    assert [sesion.meta(e) for e in espacio] == antes


def test_omite_solo_geometria_invalida_y_sus_huecos(plugin, tmp_path):
    sesion = Session(plugin)
    arq = modulo(plugin, "architectural_v10")
    pares = []
    for y in [0, 5]:
        muro = arq.create_wall((0, y), (4, y), 0.3, 3)
        sesion.history.execute(muro)
        puerta = arq.create_opening(muro.entity, 1, width=0.9)
        sesion.history.execute(puerta)
        pares.append((muro.entity, puerta.entity))
    malo, hueco_malo = pares[1]
    modulo(plugin, "architectural")._xdata(
        sesion.document.doc.modelspace(), malo, {**sesion.meta(malo), "bulge": 100}
    )
    integridad = modulo(plugin, "integrity")
    omitidos = integridad.omitted_handles(integridad.audit(sesion.document.doc))
    assert {malo.dxf.handle, hueco_malo.dxf.handle} <= omitidos
    assert not {e.dxf.handle for e in pares[0]} & omitidos
    contrato = sesion.export(tmp_path)
    ids = {e["id"] for e in contrato["elements"]}
    assert {sesion.meta(e)["id"] for e in pares[0]} <= ids
    assert not {sesion.meta(e)["id"] for e in pares[1]} & ids
