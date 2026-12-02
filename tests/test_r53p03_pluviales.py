# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la capacidad excedida conserva cubierta y referencias sin fabricar piezas dimensionadas.
from copy import deepcopy

import ezdxf
import pytest

from tests import test_r29b_fichas_perfil as fichas
from tests import test_r35_cad as modelos
from tests.escenarios_r27 import modulo

plugin = modelos.plugin
qapp = fichas.qapp


def test_error_de_capacidad_es_especifico_y_no_un_error_de_entrada(plugin):
    hs = modulo(plugin, "pluviales_hs5")
    with pytest.raises(hs.CapacidadFueraDeTabla, match="4.7"):
        hs.canalon(1000, 100, 0.5)
    with pytest.raises(ValueError) as error:
        hs.canalon(-1, 100, 0.5)
    assert not isinstance(error.value, hs.CapacidadFueraDeTabla)


def test_fuera_de_tabla_no_aumenta_recogidas_en_silencio_ni_inventa_dn(plugin):
    _sesion, fuente = modelos.crear(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    cubiertas = modulo(plugin, "cubiertas")
    pluviales = modulo(plugin, "cubiertas_pluviales")
    modelo = cad.leer(fuente)
    geometria = cubiertas.solido(modelo)
    modelo["drainage"]["intensity"] = 1e8
    nuevo = cubiertas.resolver(modelo)
    resumen = pluviales.medir(nuevo)
    assert resumen["estado"] == "pendiente"
    assert resumen["avisos"]
    assert pluviales.generar(nuevo) == []
    assert resumen["despiece"] == []
    assert resumen["superficie_proyectada"] == pytest.approx(48)
    assert nuevo["drainage"]["sizing_status"]["state"] == "pendiente"
    assert nuevo["drainage"]["identities"] == modelo["drainage"]["identities"]
    for fila in resumen["tributarias"]:
        assert fila["segments"] == []
        assert "diametro_mm" not in fila and "downspout_mm" not in fila
    assert cubiertas.solido(nuevo) == geometria


def test_entrada_invalida_se_rechaza_y_no_pasa_a_pendiente(plugin):
    _sesion, fuente = modelos.crear(plugin)
    modelo = modulo(plugin, "cubiertas_cad").leer(fuente)
    original = deepcopy(modelo)
    modelo["drainage"]["section"] = "seccion_inexistente"
    with pytest.raises(ValueError, match="Sección"):
        modulo(plugin, "cubiertas").resolver(modelo)
    assert modelo["solution"] == original["solution"]


def test_pendiente_en_ficha_cuadro_contrato_y_dxf_con_un_deshacer(
    plugin, qapp, tmp_path
):
    from PySide6.QtWidgets import QLabel

    sesion, fuente = modelos.crear(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    original = cad.leer(fuente)
    nuevo = deepcopy(original)
    nuevo["drainage"].update(
        intensity=1e8, table_insert=[12, 8], table_include_bim=True
    )
    profundidad = sesion.history.depth
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(fuente, nuevo), kind="roof"
    )
    assert sesion.history.depth == profundidad + 1
    textos = [
        e.dxf.text for e in sesion.document.doc.modelspace() if e.dxftype() == "TEXT"
    ]
    assert any("PENDIENTE" in texto for texto in textos)
    contrato = modulo(plugin, "exchange").build(sesion.document.doc)
    techo = next(e for e in contrato["elements"] if e["id"] == original["id"])
    assert (
        techo["params"]["roof_source"]["drainage"]["sizing_status"]["state"]
        == "pendiente"
    )
    assert not any(e["params"].get("drainage") for e in contrato["elements"])
    dialogo, _leer = modulo(plugin, "cubiertas_pluviales_tools").formulario(
        sesion.tool("MURO").ctx, cad.leer(fuente)
    )
    try:
        assert any(
            "pendiente" in e.text().lower() for e in dialogo.findChildren(QLabel)
        )
    finally:
        dialogo.close()
    ruta = tmp_path / "pendiente.dxf"
    sesion.document.doc.saveas(ruta)
    reabierto = modulo(plugin, "exchange").build(ezdxf.readfile(ruta))
    assert reabierto["elements"] == contrato["elements"]
    sesion.history.undo()
    assert cad.leer(fuente) == original
    sesion.history.redo()
    assert cad.leer(fuente)["drainage"]["sizing_status"]["state"] == "pendiente"
