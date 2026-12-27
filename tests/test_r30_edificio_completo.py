# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las esquinas del edificio completo conservan todos los extremos y cierran el contrato 3D.
import ast
import os
from pathlib import Path

import pytest

from tests import test_r30_cubiertas_cad as casos
from tests.escenarios_r27 import modulo
from tests.test_c1_d2 import bridge
from tests.test_r28b_b0_cubiertas import cargar
from tests.test_wall_tools import Session

plugin = casos.plugin


@pytest.mark.parametrize("numero", list(range(1, 8)))
def test_edificio_completo_con_esquinas_importable_en_ingetrazo(plugin, monkeypatch, numero):
    sesion = Session(plugin)
    datos = cargar(numero)["model"]
    catalogo = modulo(plugin, "levels").load(sesion.document)
    datos.update(level_id=catalogo["active"], base_offset=3.0)
    if numero in (4, 6):
        datos["manual_facets"] = datos["solution"]["facets"]
    else:
        datos["mode"] = "automatic"
    # Control rojo opcional: usa la función exacta del primer commit, sin
    # sustituir geometría ni copiar sus resultados esperados en la prueba.
    anterior = os.environ.get("ARQ_R30_NODIFICADOR_PREVIO")
    if anterior:
        afin = modulo(plugin, "geom.solido_afin")
        arbol = ast.parse(Path(anterior).read_text(encoding="utf-8"))
        funcion = next(
            n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name == "_nodificar"
        )
        entorno = dict(vars(afin))
        exec(compile(ast.Module(body=[funcion], type_ignores=[]), str(anterior), "exec"), entorno)  # noqa: S102 -- fuente local del control de regresión
        monkeypatch.setattr(afin, "_nodificar", entorno["_nodificar"])
    transaccion = modulo(plugin, "transactions").apply_architectural_change
    orden = modulo(plugin, "cubiertas_cad").crear(datos)
    contexto = sesion.tool("MURO").ctx
    transaccion(contexto, orden, kind="roof")
    for a, b in modulo(plugin, "cubiertas").D.segmentos(
        [v["xy"] for v in datos["outer"]["vertices"]]
    ):
        cambio = modulo(plugin, "architectural_v10").create_wall(
            a,
            b,
            0.2,
            reference="izquierda",
            wall_category="fachada",
            height_constraint="roof",
            roof_id=datos["id"],
        )
        transaccion(contexto, cambio)
    contrato = modulo(plugin, "exchange").build(sesion.document.doc)
    bridge().validate_contract(contrato)
    assert not contrato["issues"]
    assert sum(e["ifc_class"] == "IfcRoof" for e in contrato["elements"]) == 1
