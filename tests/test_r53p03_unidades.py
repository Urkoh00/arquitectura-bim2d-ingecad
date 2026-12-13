# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: exportación confirmada de un modelo completo en milímetros sin tocar su dibujo original.
import json
from copy import deepcopy
from types import SimpleNamespace

import pytest

from tests import test_ingecad_integration as integracion
from tests import test_r29b_fichas_perfil as fichas
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin
qapp = fichas.qapp


def caso(plugin):
    sesion = Session(plugin)
    ctx = sesion.tool("MURO").ctx
    cambios = modulo(plugin, "transactions")
    niveles = modulo(plugin, "levels")
    catalogo = niveles.load(sesion.document)
    inferior = catalogo["active"]
    superior = "primera_mm"
    catalogo["levels"][0]["elevation"] = 1000
    catalogo["levels"].append({"id": superior, "name": "Primera", "elevation": 4000})
    sesion.history.execute(niveles.StoreCatalog(catalogo))
    forjado = modulo(plugin, "slabs").create(
        [(9000, 19000), (15000, 19000), (15000, 25000), (9000, 25000)],
        top=4000,
        thickness=200,
        level_id=superior,
    )
    cambios.apply_architectural_change(ctx, forjado)
    registro = sesion.meta(forjado.entity)
    muro = modulo(plugin, "architectural_v10").create_wall(
        (10000, 20000),
        (14000, 20000),
        200,
        3000,
        level_id=inferior,
        height_constraint="level",
        top_level_id=superior,
        top_reference="slab_underside",
        top_slab_id=registro["id"],
        base_offset=100,
        top_offset=20,
    )
    cambios.apply_architectural_change(ctx, muro, kind="wall")
    cubierta = modulo(plugin, "cubiertas").crear_fuente(
        [(20000, 0), (26000, 0), (26000, 8000), (20000, 8000)],
        nivel_id=superior,
        desfase=500,
        pendiente=0.5,
    )
    cubierta["thickness"]["value"] = 200
    cubierta["layers"] = []
    cubierta = modulo(plugin, "cubiertas_cad").crear(cubierta)
    cambios.apply_architectural_change(ctx, cubierta, kind="roof")
    rejilla = modulo(plugin, "grids").create_grid(
        (10000, 20000), {"x": "4000", "y": "3000", "extension": 1000}
    )
    cambios.apply_architectural_change(ctx, rejilla, kind="column")
    sesion.document.doc.header["$INSUNITS"] = 4
    contexto = SimpleNamespace(
        document=sesion.document, echo=sesion.out.append, host=None, services=None
    )
    return sesion, contexto, muro.entity, forjado.entity, cubierta.entity


def test_sin_confirmacion_aborta_con_ayuda_de_unidades(plugin, tmp_path):
    sesion, ctx, _muro, _forjado, _cubierta = caso(plugin)
    destino = tmp_path / "no_exportar.arqbim"
    assert modulo(plugin, "bim_export").exportar_bim(ctx, str(destino)) is None
    assert not destino.exists()
    assert any("UNITS" in texto and "0,001" in texto for texto in sesion.out)


def test_confirmacion_exporta_geometria_alturas_espesores_cotas_y_referencias(
    plugin, tmp_path
):
    sesion, ctx, muro, forjado, cubierta = caso(plugin)
    antes = {
        e.dxf.handle: deepcopy(sesion.meta(e)) for e in sesion.document.doc.modelspace()
    }
    historial = sesion.history.depth
    ruta = tmp_path / "metros.arqbim"
    datos = modulo(plugin, "bim_export").exportar_bim(ctx, str(ruta), escalar_mm=True)
    assert datos is not None, "\n".join(sesion.out)
    assert json.loads(ruta.read_text()) == json.loads(json.dumps(datos))
    assert datos["units"] == "m"
    # M-24: una copia escalada desde mm no es el origen editable; no ofrece
    # una edición de vuelta que no se podría aplicar.
    assert datos["roundtrip"] is None
    niveles = {n["id"]: n for n in datos["levels"]}
    assert niveles["primera_mm"]["elevation"] == pytest.approx(4)
    pared = next(e for e in datos["elements"] if e["id"] == sesion.meta(muro)["id"])
    assert pared["params"]["a"] == pytest.approx([10, 20])
    assert pared["params"]["thickness"] == pytest.approx(0.2)
    assert pared["params"]["base"] == pytest.approx(1.1)
    assert pared["params"]["height"] == pytest.approx(2.72)
    assert pared["params"]["base_offset"] == pytest.approx(0.1)
    assert pared["params"]["top_offset"] == pytest.approx(0.02)
    assert pared["params"]["top_slab_id"] == sesion.meta(forjado)["id"]
    assert pared["volume"] == pytest.approx(4 * 0.2 * 2.72)
    techo = next(e for e in datos["elements"] if e["id"] == sesion.meta(cubierta)["id"])
    fuente = techo["params"]["roof_source"]
    assert fuente["origin_xy"] == pytest.approx([0, 0])
    assert fuente["outer"]["vertices"][0]["xy"] == pytest.approx([20, 0])
    assert {f["id"] for f in fuente["solution"]["facets"]} == {
        f["id"] for f in sesion.meta(cubierta)["solution"]["facets"]
    }
    assert fuente["base_offset"] == pytest.approx(0.5)
    assert fuente["thickness"]["value"] == pytest.approx(0.2)
    assert fuente["edges"][0]["slope"] == pytest.approx(0.5)
    for rejilla in datos["reference_grids"]["grids"]:
        for eje in rejilla["axes"]:
            assert max(abs(c) for punto in eje["points"] for c in punto) < 30
    assert datos["roundtrip"] is None  # M-24
    # la altura del muro sí viaja convertida a metros en el contrato
    muro = next(e for e in datos["elements"] if e["id"] == pared["id"])
    assert muro["params"]["height"] == pytest.approx(2.72)
    assert sesion.document.doc.header["$INSUNITS"] == 4
    assert sesion.history.depth == historial
    assert {
        e.dxf.handle: sesion.meta(e) for e in sesion.document.doc.modelspace()
    } == antes


def test_variante_con_guion_solicita_confirmacion_y_no_abre_dialogos(
    plugin, monkeypatch, tmp_path
):
    from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox

    from tests.test_r27_creacion_texto import responder

    sesion, _ctx, _muro, _forjado, _cubierta = caso(plugin)

    def prohibido(*_args, **_kwargs):
        pytest.fail("Una variante con guion ha abierto un diálogo")

    for clase in (QDialog, QFileDialog, QMessageBox):
        monkeypatch.setattr(clase, "exec", prohibido)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", prohibido)
    destino = tmp_path / "linea.arqbim"
    orden = sesion.tool("-EXPORTARBIM")
    assert "escalar_mm" in {c.clave for c in orden._campos_texto}
    responder(orden, {"ruta": str(destino), "escalar_mm": True})
    assert destino.exists(), sesion.out


def test_copia_con_pilar_carpinteria_recinto_mueble_y_limite_virtual(plugin, tmp_path):
    sesion, ctx, muro, _forjado, _cubierta = caso(plugin)
    tx = modulo(plugin, "transactions")
    arquitectonico = modulo(plugin, "architectural_v10")
    crear = arquitectonico.create_opening(
        muro,
        1000,
        width=900,
        height=2100,
        kind="puerta",
        frame_width=40,
        frame_depth=70,
        leaf_thickness=35,
        handle_height=1050,
        tapajuntas_ancho=60,
        tapajuntas_espesor=15,
    )
    tx.apply_architectural_change(sesion.tool("MURO").ctx, crear, kind="opening")
    apertura = crear.entity
    crear = modulo(plugin, "columns").column_command(
        (12000, 23000),
        {"shape": "rect", "width": 300, "depth": 400, "base": 1100, "height": 2700},
    )
    tx.apply_architectural_change(sesion.tool("MURO").ctx, crear, kind="column")
    pilar = crear.entity
    datos = modulo(plugin, "muebles_catalogo").definicion("cama_individual")
    datos.update(width=900, depth=2000, height=900, base=1100)
    crear = modulo(plugin, "muebles").CrearMueble((15000, 23000), datos)
    tx.apply_architectural_change(sesion.tool("MURO").ctx, crear, kind="furniture")
    mueble = crear.entity
    crear = modulo(plugin, "particiones_virtuales").create(
        [(17000, 20000), (17000, 24000)]
    )
    tx.apply_architectural_change(sesion.tool("MURO").ctx, crear)
    espacio = sesion.document.doc.modelspace()
    puntos = [(18000, 20000), (22000, 20000), (22000, 23000), (18000, 23000)]
    recinto = espacio.add_lwpolyline(puntos, close=True)
    modulo(plugin, "architectural")._xdata(
        espacio,
        recinto,
        {
            "id": "recinto_mm",
            "kind": "space",
            "name": "Recinto",
            "seed": [20000, 21000],
            "height": 2800,
            "base": 1000,
            "boundary_mode": "polyline",
            "height_mode": "manual",
            "boundary": puntos,
        },
    )
    antes = {e.dxf.handle: list(e.dxfattribs().items()) for e in espacio}
    datos = modulo(plugin, "bim_export").exportar_bim(
        ctx, str(tmp_path / "completo.arqbim"), escalar_mm=True
    )
    assert datos is not None, "\n".join(sesion.out)
    por_id = {e["id"]: e for e in datos["elements"]}
    assert por_id[sesion.meta(apertura)["id"]]["params"][
        "handle_height"
    ] == pytest.approx(1.05)
    assert por_id[sesion.meta(apertura)["id"]]["params"][
        "frame_width"
    ] == pytest.approx(0.04)
    assert por_id[sesion.meta(pilar)["id"]]["params"]["width"] == pytest.approx(0.3)
    assert por_id[sesion.meta(mueble)["id"]]["params"]["position"] == pytest.approx(
        [15, 23]
    )
    assert por_id[sesion.meta(mueble)["id"]]["params"]["width"] == pytest.approx(0.9)
    assert por_id["recinto_mm"]["quantities"]["NetVolume"] == pytest.approx(12 * 2.8)
    assert datos["virtual_partitions"][0]["points"][0] == pytest.approx([17, 20])
    assert datos["virtual_partitions"][0]["base"] == pytest.approx(1)
    assert {e.dxf.handle: list(e.dxfattribs().items()) for e in espacio} == antes


def test_catalogo_implicito_conserva_sus_ids_en_la_copia(plugin, tmp_path):
    sesion = Session(plugin)
    niveles = modulo(plugin, "levels")
    dibujo = sesion.document.doc
    assert niveles.KEY not in dibujo.rootdict
    catalogo = niveles.load(dibujo)
    fuente = modulo(plugin, "cubiertas").crear_fuente(
        [(0, 0), (6000, 0), (6000, 8000), (0, 8000)],
        nivel_id=catalogo["active"],
        desfase=3000,
    )
    fuente["thickness"]["value"] = 200
    fuente["layers"] = []
    sesion.history.execute(modulo(plugin, "cubiertas_cad").crear(fuente))
    dibujo.header["$INSUNITS"] = 4
    copia = modulo(plugin, "unidades_exportacion").copia_en_metros(dibujo)
    assert niveles.load(copia)["active"] == catalogo["active"]
    contrato = modulo(plugin, "exchange").build(copia)
    assert contrato["elements"][0]["level_id"] == catalogo["active"]
    assert niveles.KEY not in dibujo.rootdict


def test_confirmacion_qt_usa_el_codigo_de_dialogo_de_la_clase(
    plugin, qapp, monkeypatch
):
    from PySide6.QtWidgets import QCheckBox, QDialog

    assert qapp is not None
    sesion = Session(plugin)
    contexto = sesion.tool("MURO").ctx
    dialogos = modulo(plugin, "bim_dialogs")
    monkeypatch.setattr(dialogos, "available", lambda _ctx: True)

    def aceptar(dialogo):
        dialogo.findChild(QCheckBox).setChecked(True)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", aceptar)
    assert modulo(plugin, "bim_export")._confirmar_milimetros(
        contexto, "Conversión confirmada"
    )


def test_muro_nativo_sin_catalogo_explicito_no_se_omite_al_convertir(plugin, tmp_path):
    sesion = Session(plugin)
    contexto = SimpleNamespace(
        document=sesion.document, echo=sesion.out.append, host=None, services=None
    )
    cambio = modulo(plugin, "architectural_v10").create_wall(
        (0, 0), (4000, 0), 200, 3000
    )
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cambio, kind="wall"
    )
    assert modulo(plugin, "levels").KEY not in sesion.document.doc.rootdict
    assert not sesion.meta(cambio.entity).get("level_id")
    sesion.document.doc.header["$INSUNITS"] = 4
    datos = modulo(plugin, "bim_export").exportar_bim(
        contexto, str(tmp_path / "muro_nativo.arqbim"), escalar_mm=True
    )
    assert datos is not None, "\n".join(sesion.out)
    assert len(datos["elements"]) == 1
    assert datos["elements"][0]["volume"] == pytest.approx(2.4)
    assert datos["issues"] == []


def test_alturas_internas_y_diametros_del_mobiliario_accesible_tambien_se_convierten(
    plugin, tmp_path
):
    sesion = Session(plugin)
    datos = modulo(plugin, "muebles_catalogo").definicion("inodoro_accesible")
    datos.update(width=400, depth=700, height=800, asiento_altura=470, base=0)
    orden = modulo(plugin, "muebles").CrearMueble((1000, 2000), datos)
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, orden, kind="furniture"
    )
    sesion.document.doc.header["$INSUNITS"] = 4
    contexto = SimpleNamespace(
        document=sesion.document, echo=sesion.out.append, host=None, services=None
    )
    resultado = modulo(plugin, "bim_export").exportar_bim(
        contexto, str(tmp_path / "accesible.arqbim"), escalar_mm=True
    )
    assert resultado is not None, "\n".join(sesion.out)
    mueble = next(
        e for e in resultado["elements"] if e["id"] == sesion.meta(orden.entity)["id"]
    )
    assert mueble["params"]["asiento_altura"] == pytest.approx(0.47)
    convertido = modulo(plugin, "unidades_exportacion").escalar_datos(
        {"lavabo_altura": 850, "diametro_barra": 35, "inclinacion": 10}
    )
    assert convertido == {
        "lavabo_altura": 0.85,
        "diametro_barra": 0.035,
        "inclinacion": 10,
    }


def test_desfase_vectorial_del_pilar_se_convierte_tambien_en_la_instantanea(
    plugin, tmp_path
):
    sesion, contexto, _muro, _forjado, _cubierta = caso(plugin)
    rejillas = modulo(plugin, "grids")
    punto, vinculo = rejillas.intersections(sesion.document.doc)[0]
    vinculo["offset"] = [200, 300]
    crear = modulo(plugin, "columns").column_command(
        (punto[0] + 200, punto[1] + 300),
        {
            "shape": "rect",
            "width": 300,
            "depth": 400,
            "base": 1100,
            "height": 2700,
            "grid_link": vinculo,
        },
    )
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, crear, kind="column"
    )
    datos = modulo(plugin, "bim_export").exportar_bim(
        contexto, str(tmp_path / "desfases.arqbim"), escalar_mm=True
    )
    assert datos is not None, "\n".join(sesion.out)
    ident = sesion.meta(crear.entity)["id"]
    elemento = next(e for e in datos["elements"] if e["id"] == ident)
    assert elemento["params"]["grid_link"]["offset"] == pytest.approx([0.2, 0.3])
    assert datos["roundtrip"] is None  # M-24: la copia escalada no lleva instantánea
    assert sesion.meta(crear.entity)["grid_link"]["offset"] == [200, 300]
