# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha y texto comparten la receta sin perder datos al cambiar de perfil.
import pytest

from tests import test_r29b_fichas_perfil as perfiles
from tests import test_r35_cad as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin
qapp = perfiles.qapp


def responder(herramienta, respuestas=None):
    respuestas = respuestas or {}
    for _ in range(100):
        campos = getattr(herramienta, "_campos_texto", None)
        if campos is None:
            return
        clave = campos[herramienta._indice_texto].clave
        if clave in respuestas:
            herramienta.on_option(respuestas[clave])
        else:
            herramienta.on_enter()
    pytest.fail("No termina -PLUVIALCUBIERTA")


@pytest.mark.parametrize("perfil", ["planos", "bim", "termico"])
def test_perfiles_solo_cambian_la_oferta_y_preservan_datos(
    plugin, qapp, monkeypatch, perfil
):
    sesion, techo = casos.crear(plugin)
    monkeypatch.setenv("ARQ_PERFIL", perfil)
    ficha = modulo(plugin, "cubiertas_pluviales_tools")
    fuente = modulo(plugin, "cubiertas_cad").leer(techo)
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    cuadro, leer = ficha.formulario(sesion.tool("MURO").ctx, fuente)
    assert ("intensity" in cuadro._arq) == (perfil != "planos")
    assert ("material" in cuadro._arq) == (perfil != "planos")
    assert "max_run" in cuadro._arq
    assert ficha.configurar(fuente, leer()) == fuente["drainage"]
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes
    cuadro.close()
    cuadro.deleteLater()


def test_paridad_ficha_guion_no_abre_ventanas_ni_selectores(plugin, qapp, monkeypatch):
    sesion, techo = casos.crear(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    fuente = cad.leer(techo)
    fuente["drainage"]["intensity"] = 123.456
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, fuente), kind="roof"
    )
    ficha = modulo(plugin, "cubiertas_pluviales_tools")
    fuente = cad.leer(techo)
    cuadro, leer = ficha.formulario(sesion.tool("MURO").ctx, fuente)
    esperado = ficha.configurar(fuente, leer())
    cuadro.close()
    cuadro.deleteLater()

    def prohibido(*_args, **_kwargs):
        raise AssertionError("La variante con guion no puede abrir cuadros")

    monkeypatch.setattr(ficha, "formulario", prohibido)
    herramienta = sesion.tool("-PLUVIALCUBIERTA")
    herramienta.on_selection([techo])
    responder(herramienta)
    assert cad.leer(techo)["drainage"] == esperado


def test_cuadro_pide_insercion_y_csv_ruta_escrita_sin_historial(plugin, tmp_path):
    sesion, techo = casos.crear(plugin)
    profundidad = sesion.history.depth
    herramienta = sesion.tool("-PLUVIALCUBIERTA")
    herramienta.on_selection([techo])
    responder(herramienta, {"action": "Cuadro en planta"})
    assert herramienta.pendiente_cuadro and sesion.history.depth == profundidad
    herramienta.on_point((12, 5))
    assert sesion.history.depth == profundidad + 1
    ruta = tmp_path / "despiece.csv"
    herramienta = sesion.tool("-PLUVIALCUBIERTA")
    herramienta.on_selection([techo])
    responder(herramienta, {"action": "CSV", "path": str(ruta)})
    assert ruta.is_file() and sesion.history.depth == profundidad + 1


def test_retirar_deshacer_y_seleccion_por_derivado(plugin):
    sesion, _techo = casos.crear(plugin)
    exportar = modulo(plugin, "exchange")
    antes = exportar.build(sesion.document.doc)
    entidad = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "roof_drainage"
    )
    herramienta = sesion.tool("-PLUVIALCUBIERTA")
    herramienta.on_selection([entidad])
    responder(herramienta, {"action": "Retirar red"})
    assert not any(
        e["params"].get("drainage")
        for e in exportar.build(sesion.document.doc)["elements"]
    )
    sesion.history.undo()
    assert exportar.build(sesion.document.doc) == antes


def test_preajuste_cambia_intensidad_solo_si_se_pide_y_ayuda_registrada(plugin):
    _sesion, _techo = casos.crear(plugin)
    ficha = modulo(plugin, "cubiertas_pluviales_tools")
    valores = {"preset": "C", "intensity": 111}
    ficha.cambiar("preset", "C", valores)
    assert valores["intensity"] == 111
    ficha.cambiar("preset", "E", valores)
    assert valores["intensity"] == 160
    assert {"PLUVIALCUBIERTA", "-PLUVIALCUBIERTA"} <= modulo(plugin, "ayuda").ordenes()
