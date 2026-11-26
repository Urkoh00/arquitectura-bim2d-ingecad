# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las dos interfaces conservan perfiles ocultos y generan desde la misma definición.
from copy import deepcopy

import pytest

from tests import test_r29b_fichas_perfil as perfiles
from tests import test_r34_estructura_cad as casos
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
    pytest.fail("No termina la configuración de estructura por texto")


@pytest.mark.parametrize("perfil", ["planos", "bim", "termico"])
def test_campos_y_csv_se_ofrecen_segun_perfil_sin_cambiar_el_modelo(
    plugin, qapp, monkeypatch, perfil
):
    sesion, techo = casos.crear_estructura(plugin)
    monkeypatch.setenv("ARQ_PERFIL", perfil)
    fuente = modulo(plugin, "cubiertas_cad").leer(techo)
    ficha = modulo(plugin, "cubiertas_estructura_tools")
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    cuadro, leer = ficha.formulario(sesion.tool("MURO").ctx, fuente)
    assert ("par.width" in cuadro._arq) == (perfil != "planos")
    assert ("par.material" in cuadro._arq) == (perfil != "planos")
    acciones = [
        cuadro._arq["action"].itemData(i) for i in range(cuadro._arq["action"].count())
    ]
    assert ("csv" in acciones) == (perfil != "planos")
    assert (
        ficha.configurar(fuente, leer())["profiles"] == fuente["structure"]["profiles"]
    )
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes
    cuadro.close()
    cuadro.deleteLater()


def test_guion_reutiliza_configuracion_y_no_pierde_densidad_personalizada(
    plugin, qapp, monkeypatch
):
    sesion, techo = casos.crear_estructura(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    fuente = cad.leer(techo)
    fuente["structure"]["profiles"]["par"]["density"] = 620.0
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, fuente), kind="roof"
    )
    fuente = cad.leer(techo)
    ficha = modulo(plugin, "cubiertas_estructura_tools")
    cuadro, leer = ficha.formulario(sesion.tool("MURO").ctx, fuente)
    esperado = ficha.configurar(fuente, leer())
    cuadro.close()
    cuadro.deleteLater()

    def prohibido(*_a, **_k):
        raise AssertionError("La variante con guion no abre cuadros ni selectores")

    monkeypatch.setattr(ficha, "formulario", prohibido)
    herramienta = sesion.tool("-ESTRUCTURACUBIERTA")
    herramienta.on_selection([casos.miembros(sesion)[0]])
    responder(herramienta)
    assert cad.leer(techo)["structure"] == esperado
    assert cad.leer(techo)["structure"]["profiles"]["par"]["density"] == 620.0


def test_cuadro_espera_el_punto_y_se_crea_con_la_reticula_en_un_deshacer(
    plugin, monkeypatch
):
    monkeypatch.setenv("ARQ_PERFIL", "planos")
    sesion, techo = casos.crear_estructura(plugin)
    antes = deepcopy(sesion.meta(techo))
    profundidad = sesion.history.depth
    herramienta = sesion.tool("-ESTRUCTURACUBIERTA")
    herramienta.on_selection([techo])
    responder(herramienta, {"action": "Cuadro en planta"})
    assert herramienta.pendiente_cuadro and sesion.history.depth == profundidad
    herramienta.on_point((12.0, 0.0))
    assert sesion.history.depth == profundidad + 1
    textos = [
        e.dxf.text
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "roof_schedule"
    ]
    assert textos and not any(
        "material" in texto or "madera" in texto for texto in textos
    )
    sesion.history.undo()
    assert sesion.meta(techo) == antes


def test_csv_recibe_ruta_escrita_sin_modificar_el_modelo_ni_el_historial(
    plugin, tmp_path
):
    sesion, techo = casos.crear_estructura(plugin)
    fuente = deepcopy(sesion.meta(techo))
    profundidad = sesion.history.depth
    ruta = tmp_path / "despiece_propietario_sintetico.csv"
    herramienta = sesion.tool("-ESTRUCTURACUBIERTA")
    herramienta.on_selection([techo])
    responder(herramienta, {"action": "CSV", "path": str(ruta)})
    assert ruta.is_file() and "cumbrera" in ruta.read_text(encoding="utf-8-sig")
    assert sesion.history.depth == profundidad and sesion.meta(techo) == fuente


def test_retirar_y_deshacer_conserva_la_cubierta_y_sus_identidades(plugin):
    sesion, techo = casos.crear_estructura(plugin)
    ids = {sesion.meta(e)["id"] for e in casos.miembros(sesion)}
    herramienta = sesion.tool("-ESTRUCTURACUBIERTA")
    herramienta.on_selection([techo])
    responder(herramienta, {"action": "Retirar estructura"})
    assert casos.miembros(sesion) == []
    sesion.history.undo()
    assert {sesion.meta(e)["id"] for e in casos.miembros(sesion)} == ids


def test_cambiar_material_propone_densidad_y_la_ayuda_cubre_las_ordenes(plugin):
    _sesion, techo = casos.crear_estructura(plugin)
    ficha = modulo(plugin, "cubiertas_estructura_tools")
    fuente = modulo(plugin, "cubiertas_cad").leer(techo)
    _campos, valores = ficha.campos(fuente)
    ficha.cambiar("par.material", "acero", valores)
    assert valores["par.density"] == 7850.0
    ayuda = modulo(plugin, "ayuda")
    assert {"ESTRUCTURACUBIERTA", "-ESTRUCTURACUBIERTA"} <= ayuda.ordenes()
