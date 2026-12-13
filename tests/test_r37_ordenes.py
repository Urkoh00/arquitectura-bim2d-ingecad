# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ejercita paridad de interfaces, persistencia y asignación en un solo Deshacer.
import csv
from copy import deepcopy

import ezdxf
import pytest

from tests import test_r34_estructura_cad as casos
from tests import test_r34_estructura_fichas as fichas
from tests.escenarios_r27 import modulo

plugin = casos.plugin
qapp = fichas.qapp


def preparado(plugin):
    sesion, techo = casos.crear_estructura(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(techo)
    modelo["layers"] = [
        {
            "id": "capa-ensayo",
            "material": "paquete",
            "thickness": modelo["thickness"]["value"],
        }
    ]
    config = modulo(plugin, "estructura_modelo").configuracion(modelo)
    config.update(snow=0.8, densities={"paquete": 300})
    modelo["structure"]["verification"] = config
    for perfil in modelo["structure"]["profiles"].values():
        perfil["resistance_class"] = "C24"
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
    )
    return sesion, techo


def test_ordenes_registradas_y_perfil_planos_no_las_ofrece(plugin, monkeypatch):
    assert {"ESTRUCTURAVERIFICAR", "-ESTRUCTURAVERIFICAR"} <= set(plugin.tools)
    perfiles = modulo(plugin, "perfiles")
    assert not perfiles.disponible("-ESTRUCTURAVERIFICAR", "planos")
    assert not perfiles.disponible("ESTRUCTURAVERIFICAR", "bim")
    assert perfiles.disponible("ESTRUCTURAVERIFICAR", perfiles.NORMATIVA)


def test_guion_no_abre_dialogos_y_verificar_no_modifica_el_modelo(plugin, monkeypatch):
    sesion, techo = preparado(plugin)
    tools = modulo(plugin, "estructura_tools")

    def prohibido(*_args, **_kwargs):
        pytest.fail("La variante con guion no abre cuadros ni selectores")

    monkeypatch.setattr(tools, "formulario", prohibido)
    desde = deepcopy(sesion.meta(techo))
    profundidad = sesion.history.depth
    herramienta = sesion.tool("-ESTRUCTURAVERIFICAR")
    herramienta.on_selection([casos.miembros(sesion)[0]])
    fichas.responder(herramienta)
    assert sesion.meta(techo) == desde and sesion.history.depth == profundidad
    assert any("SIN DATOS" in linea for linea in sesion.out)
    assert any("NO CUMPLE" in linea for linea in sesion.out)


def test_ficha_y_texto_comparten_configuracion_y_una_sola_transaccion(plugin, qapp):
    sesion, techo = preparado(plugin)
    tools = modulo(plugin, "estructura_tools")
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(techo)
    cuadro, leer = tools.formulario(sesion.tool("MURO").ctx, modelo, None)
    cuadro._arq["action"].setCurrentIndex(cuadro._arq["action"].findData("configurar"))
    cuadro._arq["section.par"].setCurrentIndex(
        cuadro._arq["section.par"].findData("C24 100x200")
    )
    esperado = tools.configurar(modelo, leer())
    cuadro.close()
    cuadro.deleteLater()
    profundidad = sesion.history.depth
    herramienta = sesion.tool("-ESTRUCTURAVERIFICAR")
    herramienta.on_selection([techo])
    fichas.responder(
        herramienta, {"action": "Configurar", "section.par": "C24 100x200"}
    )
    assert cad.leer(techo) == esperado
    assert sesion.history.depth == profundidad + 1
    sesion.history.undo()
    assert cad.leer(techo) == modelo
    sesion.history.redo()
    assert cad.leer(techo) == esperado


def test_proponer_no_asigna_y_aplicar_conserva_ids_con_deshacer_y_rehacer(plugin):
    sesion, techo = preparado(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(techo)
    ids = {sesion.meta(e)["id"] for e in casos.miembros(sesion)}
    profundidad = sesion.history.depth
    herramienta = sesion.tool("-ESTRUCTURAVERIFICAR")
    herramienta.on_selection([techo])
    fichas.responder(herramienta, {"action": "Proponer perfiles"})
    assert cad.leer(techo) == modelo and sesion.history.depth == profundidad
    herramienta = sesion.tool("-ESTRUCTURAVERIFICAR")
    herramienta.on_selection([techo])
    fichas.responder(herramienta, {"action": "Aplicar propuesta"})
    aplicado = cad.leer(techo)
    assert aplicado != modelo and sesion.history.depth == profundidad + 1
    assert {sesion.meta(e)["id"] for e in casos.miembros(sesion)} == ids
    informe = modulo(plugin, "estructura_modelo").verificar(aplicado)
    assert all(
        g["estado"] == "OK" for g in informe["grupos"] if g["papel"] in ("par", "lima")
    )
    sesion.history.undo()
    assert cad.leer(techo) == modelo
    sesion.history.redo()
    assert cad.leer(techo) == aplicado


def test_cuadro_csv_y_dxf_contienen_diagnostico_derivado(plugin, tmp_path):
    sesion, techo = preparado(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(techo)
    modelo["structure"].update(table_insert=[12.0, 0.0], table_include_bim=True)
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
    )
    assert any(
        "VERIFICACIÓN" in e.dxf.text
        for e in sesion.document.doc.modelspace()
        if e.dxftype() == "TEXT"
    )
    ruta = tmp_path / "subestructura.csv"
    herramienta = sesion.tool("-ESTRUCTURAVERIFICAR")
    herramienta.on_selection([techo])
    fichas.responder(herramienta, {"action": "CSV", "path": str(ruta)})
    with ruta.open(encoding="utf-8-sig", newline="") as entrada:
        filas = list(csv.DictReader(entrada, delimiter=";"))
    assert any(
        f["registro"] == "verificacion" and f["estado"] == "NO CUMPLE" for f in filas
    )
    destino = tmp_path / "modelo.dxf"
    sesion.document.doc.saveas(destino)
    dibujo = ezdxf.readfile(destino)
    otra = next(
        e for e in dibujo.modelspace() if (sesion.meta(e) or {}).get("kind") == "roof"
    )
    assert cad.leer(otra) == cad.leer(techo)


def test_cambio_tras_la_vista_previa_no_sobrescribe_el_modelo(plugin):
    sesion, techo = preparado(plugin)
    tools = modulo(plugin, "estructura_tools")
    cad = modulo(plugin, "cubiertas_cad")
    herramienta = sesion.tool("-ESTRUCTURAVERIFICAR")
    herramienta.on_selection([techo])
    nuevo = cad.leer(techo)
    nuevo["structure"]["verification"]["snow"] = 1.5
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, nuevo), kind="roof"
    )
    profundidad = sesion.history.depth
    _lista, valores = tools.campos(herramienta.modelo)
    valores["action"] = "aplicar"
    with pytest.raises(ValueError, match="invalidada"):
        herramienta._aceptar(valores)
    assert sesion.history.depth == profundidad
    assert cad.leer(techo)["structure"]["verification"]["snow"] == 1.5
