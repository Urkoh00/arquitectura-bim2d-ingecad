# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cubiertas XDATA y muros recortados comparten medición, identidad e historial nativos.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_r28b_b0_cubiertas import cargar
from tests.test_wall_tools import Session

plugin = anfitrion.plugin
reactor_on = anfitrion.reactor_on


def crear_caso(plugin, numero=7):
    sesion = Session(plugin)
    niveles = modulo(plugin, "levels")
    catalogo = niveles.load(sesion.document)
    datos = cargar(numero)["model"]
    datos.update(level_id=catalogo["active"], base_offset=3.0, mode="automatic", solution=None)
    cubiertas = modulo(plugin, "cubiertas_cad")
    orden = cubiertas.crear(datos)
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, orden, kind="roof"
    )
    return sesion, orden.entity


def test_crear_leer_guardar_cubierta_con_planta_y_solido(plugin, tmp_path):
    from core.document import Document

    sesion, cubierta = crear_caso(plugin)
    C = modulo(plugin, "cubiertas")
    cad = modulo(plugin, "cubiertas_cad")
    datos = cad.leer(cubierta)
    assert datos["kind"] == "roof" and datos["schema"] == "arq.cubierta/v1"
    assert C.medir(datos)["area_planta"] == pytest.approx(48.0)
    lineas = [
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "roof_edge"
    ]
    assert len(lineas) == 1
    nombre = cad.PREFIJO_GRUPO + cubierta.dxf.handle
    assert set(sesion.document.doc.groups.get(nombre)) == {cubierta, *lineas}
    ruta = tmp_path / "cubierta_sintetica.dxf"
    sesion.document.save_as(ruta)
    doc = Document.load(ruta)
    releida = next(e for e in doc.doc.modelspace() if (sesion.meta(e) or {}).get("kind") == "roof")
    assert cad.leer(releida) == datos
    sesion.history.undo()
    assert not [
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") in ("roof", "roof_edge")
    ]
    sesion.history.redo()
    assert cad.leer(cubierta) == datos


def muro_bajo_cubierta(sesion, cubierta, a=(0, 0.1), b=(6, 0.1)):
    cambio = modulo(sesion.spec, "architectural_v10").create_wall(
        a, b, 0.2, height_constraint="roof", roof_id=sesion.meta(cubierta)["id"]
    )
    modulo(sesion.spec, "transactions").apply_architectural_change(sesion.tool("MURO").ctx, cambio)
    return cambio.entity


def test_muro_hasta_cubierta_cierra_pinon_y_sigue_pendiente_en_un_deshacer(plugin):
    sesion, cubierta = crear_caso(plugin)
    sesion.spec = plugin
    muro = muro_bajo_cubierta(sesion, cubierta)
    intercambio = modulo(plugin, "exchange")
    datos = intercambio.build(sesion.document.doc)
    elemento = next(e for e in datos["elements"] if e["id"] == sesion.meta(muro)["id"])
    assert elemento["params"]["height_constraint"] == "roof"
    assert elemento["quantities"]["Height"] == pytest.approx(4.3)
    assert elemento["volume"] == pytest.approx(6 * 0.2 * 2.8 + 4.5 * 0.2)
    assert max(p[2] for f in elemento["faces"] for p in f["outer"]) == pytest.approx(4.3)
    antes = deepcopy(datos)
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(cubierta)
    ids_panos = {f["id"] for f in modelo["solution"]["facets"]}
    for lado in modelo["edges"]:
        if lado["role"] == "eave":
            lado["slope"] = 1.0
    profundidad = sesion.history.depth
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(cubierta, modelo), kind="roof"
    )
    assert sesion.history.depth == profundidad + 1
    despues = intercambio.build(sesion.document.doc)
    editado = next(e for e in despues["elements"] if e["id"] == elemento["id"])
    assert editado["quantities"]["Height"] == pytest.approx(5.8)
    assert editado["volume"] == pytest.approx(6 * 0.2 * 2.8 + 9 * 0.2)
    assert {f["id"] for f in cad.leer(cubierta)["solution"]["facets"]} == ids_panos
    sesion.history.undo()
    assert intercambio.build(sesion.document.doc) == antes
    sesion.history.redo()
    assert intercambio.build(sesion.document.doc) == despues


@pytest.mark.parametrize("operacion", ["copia", "simetria", "matriz"])
def test_copiar_y_rehacer_cubiertas_conserva_todas_sus_identidades(plugin, reactor_on, operacion):
    from core import actions, modify

    sesion, cubierta = crear_caso(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    seleccion = list(sesion.document.doc.groups.get(cad.PREFIJO_GRUPO + cubierta.dxf.handle))
    if operacion == "copia":
        orden = actions.copy_entities(seleccion, 10, 0)
    elif operacion == "simetria":
        orden = actions.mirror_entities(seleccion, (8, 0), (8, 8), keep_source=True)
    else:
        orden = modify.array_rect(seleccion, 2, 2, 10, 10)
    sesion.history.execute(orden)

    def fuentes():
        return [
            cad.leer(e)
            for e in sesion.document.doc.modelspace()
            if (sesion.meta(e) or {}).get("kind") == "roof"
        ]

    despues = deepcopy(fuentes())
    assert len(despues) == (4 if operacion == "matriz" else 2)
    assert len({m["id"] for m in despues}) == len(despues)
    for _ in range(3):
        sesion.history.undo()
        assert len(fuentes()) == 1
        sesion.history.redo()
        assert fuentes() == despues
        for entidad in sesion.document.doc.modelspace():
            if (sesion.meta(entidad) or {}).get("kind") == "roof":
                assert entidad in list(
                    sesion.document.doc.groups.get(cad.PREFIJO_GRUPO + entidad.dxf.handle)
                )


def test_cambiar_nivel_actualiza_cubierta_y_muro_sin_modificar_sus_ids(plugin):
    sesion, cubierta = crear_caso(plugin)
    sesion.spec = plugin
    muro = muro_bajo_cubierta(sesion, cubierta)
    niveles = modulo(plugin, "levels")
    cad = modulo(plugin, "cubiertas_cad")
    catalogo = niveles.load(sesion.document)
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    catalogo["levels"][0]["elevation"] = 1.0
    niveles.apply(sesion.tool("MURO").ctx, catalogo)
    assert sesion.meta(muro)["height"] == pytest.approx(5.3)
    assert cubierta.dxf.elevation == pytest.approx(4.0)
    assert cad.leer(cubierta)["base_offset"] == 3.0
    despues = modulo(plugin, "exchange").build(sesion.document.doc)
    sesion.history.undo()
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes
    assert cubierta.dxf.elevation == pytest.approx(3.0)
    sesion.history.redo()
    assert modulo(plugin, "exchange").build(sesion.document.doc) == despues
    assert cubierta.dxf.elevation == pytest.approx(4.0)


def test_fallo_de_pendiente_o_dominio_no_deja_cambios_parciales(plugin):
    sesion, cubierta = crear_caso(plugin)
    sesion.spec = plugin
    muro_bajo_cubierta(sesion, cubierta)
    cad = modulo(plugin, "cubiertas_cad")
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    modelo = cad.leer(cubierta)
    modelo["base_offset"] = -2.0
    profundidad = sesion.history.depth
    with pytest.raises(ValueError, match="altura positiva"):
        modulo(plugin, "transactions").apply_architectural_change(
            sesion.tool("MURO").ctx, cad.editar(cubierta, modelo), kind="roof"
        )
    assert sesion.history.depth == profundidad
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes


def test_muro_bajo_faldon_tiene_techo_afin_y_hueco_pasante(plugin):
    sesion, cubierta = crear_caso(plugin)
    sesion.spec = plugin
    muro = muro_bajo_cubierta(sesion, cubierta, a=(1, 1), b=(1, 5))
    nuevo = modulo(plugin, "architectural_v10").create_opening(
        muro, 1.0, 1.0, 0.0, 2.0, kind="hueco"
    )
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, nuevo, kind="opening"
    )
    datos = modulo(plugin, "exchange").build(sesion.document.doc)
    elemento = next(e for e in datos["elements"] if e["id"] == sesion.meta(muro)["id"])
    assert elemento["quantities"]["Height"] == pytest.approx(3.35)
    assert elemento["quantities"]["GrossVolume"] == pytest.approx(4 * 0.2 * 3.3)
    assert elemento["quantities"]["NetVolume"] == pytest.approx(4 * 0.2 * 3.3 - 1 * 0.2 * 2.0)
    from arquitectura_ingecad.geom.soldadura import Soldador
    from tests.test_soldadura_lejos_del_origen import _cerrado

    assert _cerrado(elemento["faces"], Soldador)


def test_hueco_que_cabe_en_altura_maxima_pero_atraviesa_faldon_se_rechaza(plugin):
    sesion, cubierta = crear_caso(plugin)
    sesion.spec = plugin
    muro = muro_bajo_cubierta(sesion, cubierta, a=(1, 1), b=(1, 5))
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    cambio = modulo(plugin, "architectural_v10").create_opening(
        muro, 1.0, 1.0, 0.0, 3.3, kind="hueco"
    )
    with pytest.raises(ValueError, match="supera la superficie inferior"):
        modulo(plugin, "transactions").apply_architectural_change(
            sesion.tool("MURO").ctx, cambio, kind="opening"
        )
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes


def test_borrado_nativo_de_cubierta_referenciada_avisa_y_deshacer_recupera_modelo(
    plugin, reactor_on
):
    from types import SimpleNamespace

    from core import actions

    sesion, cubierta = crear_caso(plugin)
    sesion.spec = plugin
    muro_bajo_cubierta(sesion, cubierta)
    cad = modulo(plugin, "cubiertas_cad")
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    grupo = list(sesion.document.doc.groups.get(cad.PREFIJO_GRUPO + cubierta.dxf.handle))
    sesion.history.execute(actions.EraseCommand(grupo))
    avisos = []
    cad.notificar_pendientes(SimpleNamespace(document=sesion.document, echo=avisos.append))
    assert len(avisos) == 1 and "Use Deshacer" in avisos[0]
    assert "No se puede quitar una cubierta referenciada" in avisos[0]
    assert any(
        "Cubierta" in mensaje or "cubierta" in mensaje
        for mensaje in modulo(plugin, "quality").audit_architecture(sesion.document)["incidencias"]
    )
    sesion.history.undo()
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes


def test_propuesta_3d_no_permite_sustituir_por_un_numero_la_altura_hasta_cubierta(plugin):
    sesion, cubierta = crear_caso(plugin)
    sesion.spec = plugin
    muro = muro_bajo_cubierta(sesion, cubierta)
    origen = modulo(plugin, "roundtrip").export_snapshot(sesion.document.doc)
    with pytest.raises(ValueError, match="cubierta es derivada"):
        modulo(plugin, "roundtrip_model").propose(origen, sesion.meta(muro)["id"], {"height": 7.0})


def test_tomar_propiedades_de_un_muro_conserva_su_restriccion_superior(plugin):
    from types import SimpleNamespace

    sesion, cubierta = crear_caso(plugin)
    sesion.spec = plugin
    muro = muro_bajo_cubierta(sesion, cubierta)
    herramientas = []
    contexto = SimpleNamespace(
        document=sesion.document, start_tool=lambda nombre: herramientas.append(sesion.tool(nombre))
    )
    assert modulo(plugin, "double_click").crear_similar(contexto, muro)
    assert herramientas[0].bim["height_constraint"] == "roof"
    assert herramientas[0].bim["roof_id"] == sesion.meta(cubierta)["id"]


def test_forjado_soporte_no_se_copia_ni_se_suma_al_volumen_de_cubierta(plugin):
    sesion = Session(plugin)
    contexto = sesion.tool("MURO").ctx
    soporte = modulo(plugin, "slabs").apply_new(
        contexto, [(0, 0), (8, 0), (8, 6), (0, 6)], top_offset=3.0, thickness=0.2
    )
    modelo = cargar(5)["model"]
    modelo.update(
        mode="automatic",
        solution=None,
        base_offset=3.0,
        level_id=modulo(plugin, "levels").load(sesion.document)["active"],
        support_slab_id=sesion.meta(soporte.entity)["id"],
    )
    orden = modulo(plugin, "cubiertas_cad").crear(modelo)
    modulo(plugin, "transactions").apply_architectural_change(contexto, orden, kind="roof")
    elementos = modulo(plugin, "exchange").build(sesion.document.doc)["elements"]
    forjados = [e for e in elementos if e["ifc_class"] == "IfcSlab"]
    cubiertas = [e for e in elementos if e["ifc_class"] == "IfcRoof"]
    assert len(forjados) == len(cubiertas) == 1
    assert forjados[0]["id"] == sesion.meta(soporte.entity)["id"]
    assert forjados[0]["volume"] == pytest.approx(9.6)
    assert cubiertas[0]["volume"] == pytest.approx(12.6)
    assert cubiertas[0]["params"]["roof_source"]["support_slab_id"] == forjados[0]["id"]


def test_asignar_nivel_de_cubierta_conservando_cota_y_rechazar_eliminacion(plugin):
    sesion, cubierta = crear_caso(plugin)
    niveles = modulo(plugin, "levels")
    catalogo = niveles.load(sesion.document)
    catalogo["levels"].append({"id": "nivel-alto-sintetico", "name": "Primera", "elevation": 4.0})
    niveles.apply(sesion.tool("MURO").ctx, catalogo)
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    niveles.assign(sesion.tool("MURO").ctx, [cubierta], "nivel-alto-sintetico", keep_absolute=True)
    modelo = modulo(plugin, "cubiertas_cad").leer(cubierta)
    assert modelo["level_id"] == "nivel-alto-sintetico" and modelo["base_offset"] == -1.0
    despues = modulo(plugin, "exchange").build(sesion.document.doc)
    assert despues["elements"][0]["faces"] == antes["elements"][0]["faces"]
    assert despues["elements"][0]["id"] == antes["elements"][0]["id"]
    quitar = deepcopy(niveles.load(sesion.document))
    quitar["levels"] = [lv for lv in quitar["levels"] if lv["id"] != "nivel-alto-sintetico"]
    with pytest.raises(ValueError, match="cubiertas asociadas"):
        niveles.apply(sesion.tool("MURO").ctx, quitar)
    assert modulo(plugin, "exchange").build(sesion.document.doc) == despues
    sesion.history.undo()
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes
    sesion.history.redo()
    assert modulo(plugin, "exchange").build(sesion.document.doc) == despues


def test_defensa_no_admite_una_restriccion_que_su_generador_no_resuelve(plugin):
    sesion, cubierta = crear_caso(plugin)
    antes = modulo(plugin, 'exchange').build(sesion.document.doc)
    profundidad = sesion.history.depth
    orden = modulo(plugin, 'architectural_v10').create_wall(
        (1., 1.), (4., 1.), .2, wall_category='defensa',
        height_constraint='roof', roof_id=sesion.meta(cubierta)['id'])
    with pytest.raises(ValueError, match='defensas conservan su altura propia'):
        modulo(plugin, 'transactions').apply_architectural_change(sesion.tool('MURO').ctx, orden)
    assert sesion.history.depth == profundidad
    assert modulo(plugin, 'exchange').build(sesion.document.doc) == antes
