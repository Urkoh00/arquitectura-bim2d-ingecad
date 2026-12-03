# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: tabla y selección recalculan el maletero real y restauran altura de puertas.
from copy import deepcopy

import ezdxf
import pytest

from tests import test_ingecad_integration as integracion
from tests import test_r41_armarios as modelos
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def caso(plugin, modo):
    sesion = Session(plugin)
    muro = modelos.muro(sesion)
    cambios = modulo(plugin, "transactions")
    ctx = sesion.tool("MURO").ctx
    cambios.apply_architectural_change(
        ctx,
        modulo(plugin, "slabs").create(
            [(-1, -1), (4, -1), (4, 2), (-1, 2)], top=3, thickness=0.2
        ),
    )
    crear = modulo(plugin, "cabinets").create(
        muro,
        0.4,
        1.2,
        0.06 if modo == "nicho" else 0.6,
        2.1,
        2,
        "SLIDING",
        1,
        mode=modo,
        altura_puertas=2.1,
        maletero=False,
        altura_division=2.1,
    )
    cambios.apply_architectural_change(ctx, crear, kind="opening")
    return sesion, crear.entity


@pytest.mark.parametrize("modo", ["adosado", "nicho"])
@pytest.mark.parametrize("flujo", ["tabla", "seleccion"])
def test_activar_y_desactivar_maletero_comparten_altura_e_historial(
    plugin, modo, flujo, tmp_path
):
    sesion, armario = caso(plugin, modo)
    original = deepcopy(sesion.meta(armario))
    cuerpo = modulo(plugin, "cabinets")

    def editar(activar):
        valores = {"maletero": activar, "altura_division": 2.1, "operation": "SLIDING"}
        if flujo == "tabla":
            cuerpo.aplicar_tabla(sesion.tool("MURO").ctx, [(armario, valores)])
        else:
            herramienta = sesion.tool("ARMARIOBIM")
            herramienta.seleccion = [armario]
            herramienta.values.update(valores)
            herramienta.modificar_seleccion()

    for activar, altura in [(True, 2.8), (False, 2.1)]:
        antes = modulo(plugin, "exchange").build(sesion.document.doc)
        profundidad = sesion.history.depth
        editar(activar)
        datos = sesion.meta(armario)
        assert datos["height"] == pytest.approx(altura)
        assert datos["altura_puertas"] == 2.1
        assert datos["id"] == original["id"] and datos["wall_id"] == original["wall_id"]
        assert sesion.history.depth == profundidad + 1
        despues = modulo(plugin, "exchange").build(sesion.document.doc)
        sesion.history.undo()
        assert modulo(plugin, "exchange").build(sesion.document.doc) == antes
        sesion.history.redo()
        assert modulo(plugin, "exchange").build(sesion.document.doc) == despues
    ruta = tmp_path / "armario.dxf"
    sesion.document.doc.saveas(ruta)
    assert (
        modulo(plugin, "exchange").build(ezdxf.readfile(ruta))["elements"]
        == despues["elements"]
    )


def test_division_invalida_no_edita_ningun_armario(plugin):
    sesion, armario = caso(plugin, "adosado")
    antes = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth
    with pytest.raises(ValueError, match="división"):
        modulo(plugin, "cabinets").aplicar_tabla(
            sesion.tool("MURO").ctx,
            [(armario, {"maletero": True, "altura_division": 2.75})],
        )
    assert sesion.history.depth == profundidad
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == antes


@pytest.mark.parametrize('modo', ['adosado', 'nicho'])
def test_ficha_comparte_el_resolvedor_de_altura_sin_usar_el_alto_de_puertas(plugin, modo):
    from PySide6.QtWidgets import QApplication

    aplicacion = QApplication.instance() or QApplication([])
    sesion, armario = caso(plugin, modo)
    dialogo, leer = modulo(plugin, 'cabinets').form(sesion.tool('MURO').ctx, sesion.meta(armario))
    try:
        dialogo._arq['maletero'].setChecked(True)
        valores = leer()
        assert valores['height'] == valores['altura_puertas'] == 2.1
        cambio = modulo(plugin, 'arq_properties').opening_change(armario, valores)
        modulo(plugin, 'transactions').apply_architectural_change(
            sesion.tool('MURO').ctx, cambio, kind='opening')
        assert sesion.meta(armario)['height'] == pytest.approx(2.8)
        assert sesion.meta(armario)['altura_puertas'] == 2.1
    finally:
        dialogo.close()
        aplicacion.processEvents()
