# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas por perfil, selección por arista y paridad de CUBIERTAARQ sin diálogos ocultos.
from copy import deepcopy

import pytest

from tests import test_r29b_fichas_perfil as perfiles
from tests import test_r30_cubiertas_cad as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin
qapp = perfiles.qapp


@pytest.mark.parametrize("perfil", ["planos", "bim", "termico"])
def test_ficha_cubierta_ofrece_el_perfil_sin_filtrar_el_modelo(plugin, qapp, monkeypatch, perfil):
    monkeypatch.setenv("ARQ_PERFIL", perfil)
    sesion, cubierta = casos.crear_caso(plugin)
    ficha = modulo(plugin, "cubiertas_ficha")
    cad = modulo(plugin, "cubiertas_cad")
    antes = cad.leer(cubierta)
    cuadro, leer = ficha.formulario(sesion.tool("MURO").ctx, antes)
    controles = cuadro._arq_cubierta["campos"]
    assert ("name" in controles) == (perfil != "planos")
    assert ("material" in controles) == (perfil != "planos")
    assert "level_id" in controles and "thickness" in controles
    resuelto = leer()
    assert resuelto == antes
    assert cad.leer(cubierta) == antes
    cuadro.close()
    cuadro.deleteLater()


def test_variante_guion_reutiliza_los_campos_y_el_resolvedor_sin_abrir_ventanas(
    plugin, qapp, monkeypatch
):
    sesion, cubierta = casos.crear_caso(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    modulo_ficha = modulo(plugin, "cubiertas_ficha")
    modelo = cad.leer(cubierta)
    niveles = modulo(plugin, "levels").load(sesion.document)
    lista, valores = modulo_ficha.campos(modelo, niveles)
    esperado = modulo(plugin, "cubiertas").resolver(modulo_ficha.aplicar_campos(modelo, valores))

    def prohibido(*args, **kwargs):
        raise AssertionError("La variante con guion no puede abrir un cuadro")

    monkeypatch.setattr(modulo_ficha, "formulario", prohibido)
    herramienta = sesion.tool("-CUBIERTAARQ")
    herramienta.on_selection([cubierta])
    assert [(c.clave, c.titulo, c.tipo) for c in herramienta._campos_texto] == [
        (c.clave, c.titulo, c.tipo) for c in lista
    ]
    for _ in range(100):
        if herramienta._campos_texto is None:
            break
        herramienta.on_enter()
    else:
        pytest.fail("No termina la variante por texto")
    assert cad.leer(cubierta) == esperado


def test_ficha_del_muro_preserva_hasta_cubierta_y_muestra_altura_derivada(plugin, qapp):
    sesion, cubierta = casos.crear_caso(plugin)
    sesion.spec = plugin
    muro = casos.muro_bajo_cubierta(sesion, cubierta)
    registro = deepcopy(sesion.meta(muro))
    dialogos = modulo(plugin, "bim_dialogs")
    cuadro, leer = dialogos.wall_form(sesion.tool("MURO").ctx, registro)
    assert cuadro._arq["height_constraint"].currentData() == "roof"
    assert cuadro._arq["roof"].currentData() == registro["roof_id"]
    assert not cuadro._arq["height"].isEnabled()
    assert "4.3000" in cuadro._arq["resulting_height"].text()
    valores = leer()
    assert valores["height_constraint"] == "roof" and valores["roof_id"] == registro["roof_id"]
    assert valores["height"] == pytest.approx(4.3)
    cuadro.close()
    cuadro.deleteLater()


def test_designar_cumbrera_y_doble_clic_abren_la_ficha_de_su_cubierta(plugin, monkeypatch):
    sesion, cubierta = casos.crear_caso(plugin)
    cara = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "roof_edge"
    )
    propiedades = modulo(plugin, "arq_properties")
    assert propiedades.resolve_arch_entity(sesion.document, cara)[0] is cubierta
    llamadas = []
    monkeypatch.setattr(
        propiedades, "editar_propiedades", lambda ctx, e: llamadas.append(e) or True
    )
    from types import SimpleNamespace

    assert modulo(plugin, "double_click").on_double_click(
        SimpleNamespace(document=sesion.document), cara
    )
    assert llamadas == [cubierta]


def test_editar_coordenadas_fuente_preserva_ids_y_actualiza_la_solucion(plugin):
    sesion, cubierta = casos.crear_caso(plugin, numero=1)
    cad = modulo(plugin, "cubiertas_cad")
    C = modulo(plugin, "cubiertas")
    ficha = modulo(plugin, "cubiertas_ficha")
    modelo = cad.leer(cubierta)
    _campos, valores = ficha.campos(modelo, modulo(plugin, "levels").load(sesion.document))
    for vertice in modelo["outer"]["vertices"]:
        if vertice["xy"][0] == 8:
            valores[vertice["id"] + ".X"] = 10.0
    cambiado = C.resolver(ficha.aplicar_campos(modelo, valores))
    assert C.medir(cambiado)["volumen_bajo_cota_cero_local"] == pytest.approx(36.0)
    assert [v["id"] for v in cambiado["outer"]["vertices"]] == [
        v["id"] for v in modelo["outer"]["vertices"]
    ]
    assert [l["id"] for l in cambiado["edges"]] == [l["id"] for l in modelo["edges"]]
    assert {f["id"] for f in cambiado["solution"]["facets"]} == {
        f["id"] for f in modelo["solution"]["facets"]
    }
