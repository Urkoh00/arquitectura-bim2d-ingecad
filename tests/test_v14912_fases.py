# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fases de reforma (1.49.12) — dato, capas de la planta, vistas, contrato e interferencias.
from copy import deepcopy

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_v14911_interferencias import _casa, _choques, _pilar
from tests.test_wall_tools import Session, draw


def _entidades(s, tipo):
    return [e for e in s.document.doc.modelspace() if (s.meta(e) or {}).get("kind") == tipo]


def _fase(s, entidades, opcion):
    t = s.tool("FASEARQ")
    t.on_selection(list(entidades))
    assert t.on_option(opcion)
    return t


def _muro_sur(s):
    return next(e for e in s.walls().values() if s.meta(e)["a"][1] == s.meta(e)["b"][1] == 0)


def _capas_contorno(s, muro):
    ident = s.meta(muro)["id"]
    return {e.dxf.layer for e in _entidades(s, "junction_edge") if ident in s.meta(e)["wall_ids"]}


def test_reglas_de_fase(plugin):
    F = modulo(plugin, "fases")
    assert F.fase_comun(["demoler", "nuevo", None]) == "nuevo"
    assert F.fase_comun(["demoler", "existente"]) == "existente"
    assert F.fase_comun([None, None]) is None
    assert F.capa("ARQ-MUROS", None) == "ARQ-MUROS"
    assert F.capa("ARQ-MUROS", "existente") == "ARQ-MUROS"
    assert F.capa("ARQ-MUROS", "demoler") == "ARQ-FASE-DEMOLER"
    with pytest.raises(ValueError):
        F.fase({"fase": "derribo"})
    assert F.fase({"fase": "derribo"}, estricta=False) is None
    # una carpintería sin fase sigue a su muro; con fase propia, la suya
    muro = {"kind": "wall", "fase": "demoler"}
    assert F.fase_efectiva({"kind": "opening"}, muro) == "demoler"
    assert F.fase_efectiva({"kind": "opening", "fase": "nuevo"}, muro) == "nuevo"
    # las capas de nivel de una fase se tratan con ella
    nombres = ["ARQ-MUROS", "ARQ-FASE-NUEVO", "ARQ-FASE-NUEVO@P01", "ARQ-FASE-DEMOLER@P00"]
    assert F.capas_por_estado(nombres, "actual") == {
        "ARQ-FASE-NUEVO": False, "ARQ-FASE-NUEVO@P01": False, "ARQ-FASE-DEMOLER@P00": True}
    assert F.vista_actual({"ARQ-FASE-NUEVO": True, "ARQ-FASE-DEMOLER": False}) == "reformado"
    assert F.vista_actual({"ARQ-MUROS": True}) is None
    # la entidad propia conserva el sufijo de nivel y vuelve a su capa al quitar la fase
    assert F.capa_propia("ARQ-PILARES@P00", {"kind": "column", "fase": "nuevo"}) == "ARQ-FASE-NUEVO@P00"
    assert F.capa_propia("ARQ-FASE-NUEVO@P00", {"kind": "column"}) == "ARQ-PILARES@P00"
    assert F.coexisten("DEMOLISH", "EXISTING") and not F.coexisten("NEW", "DEMOLISH")


def test_fase_no_valida_en_la_validacion_de_fuentes(plugin):
    V = modulo(plugin, "validacion_fuentes")
    registro = {"id": "x", "kind": "column", "center": [0, 0], "shape": "rect",
                "height": 2.7, "base": 0.0}
    assert V.problemas(registro) == []
    assert V.problemas({**registro, "fase": "nuevo"}) == []
    assert any("fase" in p for p in V.problemas({**registro, "fase": "derribo"}))


def test_muro_a_demoler_cambia_su_contorno_y_su_puerta_y_se_deshace(plugin):
    s = _casa(plugin)
    sur = _muro_sur(s)
    otros = [e for e in s.walls().values() if e is not sur]
    antes = {s.meta(e)["id"]: _capas_contorno(s, e) for e in otros}
    _fase(s, [sur], "Demoler")
    assert s.meta(sur)["fase"] == "demoler"
    assert _capas_contorno(s, sur) == {"ARQ-FASE-DEMOLER"}
    capa = s.document.doc.layers.get("ARQ-FASE-DEMOLER")
    assert capa.color == 2 and capa.description.startswith("Fase de reforma")
    # los demás muros siguen en su capa; la puerta del muro le sigue
    assert {s.meta(e)["id"]: _capas_contorno(s, e) for e in otros} == antes
    assert {e.dxf.layer for e in _entidades(s, "opening_symbol")} == {"ARQ-FASE-DEMOLER"}
    assert any("1 elemento(s) → A demoler" in str(linea) for linea in s.out)
    s.history.undo()
    assert "fase" not in s.meta(sur)
    assert "ARQ-FASE-DEMOLER" not in {e.dxf.layer for e in s.document.doc.modelspace()}
    assert "ARQ-FASE-DEMOLER" not in s.document.doc.layers
    s.history.redo()
    assert s.meta(sur)["fase"] == "demoler" and _capas_contorno(s, sur) == {"ARQ-FASE-DEMOLER"}


def test_puerta_nueva_en_muro_existente_y_pilar_nuevo(plugin):
    s = _casa(plugin)
    _pilar(s, 6.0, 4.0)
    sur = _muro_sur(s)
    _fase(s, [sur], "Existente")
    puerta = _entidades(s, "opening")[0]
    pilar = _entidades(s, "column")[0]
    _fase(s, [puerta, pilar], "n")
    assert _capas_contorno(s, sur) == {"ARQ-MUROS"}
    assert {e.dxf.layer for e in _entidades(s, "opening_symbol")} == {"ARQ-FASE-NUEVO"}
    assert pilar.dxf.layer == "ARQ-FASE-NUEVO"
    assert s.document.doc.layers.get("ARQ-FASE-NUEVO").color == 1
    _fase(s, [pilar], "Quitar")
    assert "fase" not in s.meta(pilar) and pilar.dxf.layer == "ARQ-PILARES"
    s.history.undo()
    assert pilar.dxf.layer == "ARQ-FASE-NUEVO"


def test_contrato_con_status_y_sin_choque_entre_demolido_y_nuevo(plugin):
    s = _casa(plugin)
    _pilar(s, 6.0, 4.0)
    _pilar(s, 6.1, 4.1)
    assert len(_choques(s)) == 1
    viejo, nuevo = _entidades(s, "column")
    _fase(s, [viejo], "Demoler")
    _fase(s, [nuevo], "Nuevo")
    assert _choques(s) == []                     # no están a la vez
    _fase(s, [viejo], "Existente")
    assert len(_choques(s)) == 1
    _fase(s, [_muro_sur(s)], "Demoler")
    contrato = modulo(plugin, "exchange").build(s.document.doc)
    por_id = {e["id"]: e for e in contrato["elements"]}
    assert por_id[s.meta(viejo)["id"]]["status"] == "EXISTING"
    assert por_id[s.meta(nuevo)["id"]]["status"] == "NEW"
    muro = por_id[s.meta(_muro_sur(s))["id"]]
    assert muro["status"] == "DEMOLISH"
    assert {h["status"] for h in muro["openings"]} == {"DEMOLISH"}
    puerta = por_id[s.meta(_entidades(s, "opening")[0])["id"]]
    assert puerta["status"] == "DEMOLISH"         # la carpintería sigue a su muro
    sin_fase = [e for e in contrato["elements"] if e["ifc_class"] == "IfcWall" and e is not muro]
    assert sin_fase and all("status" not in e for e in sin_fase)


def test_vistas_de_fases_con_deshacer(plugin):
    s = _casa(plugin)
    _pilar(s, 6.0, 4.0)
    _fase(s, [_muro_sur(s)], "Demoler")
    _fase(s, _entidades(s, "column"), "Nuevo")
    capas = s.document.doc.layers
    t = s.tool("VISTAFASESARQ")
    assert t.on_option("Actual")
    assert capas.get("ARQ-FASE-NUEVO").is_off() and capas.get("ARQ-FASE-DEMOLER").is_on()
    assert s.tool("VISTAFASESARQ").on_option("r")
    assert capas.get("ARQ-FASE-NUEVO").is_on() and capas.get("ARQ-FASE-DEMOLER").is_off()
    s.tool("VISTAFASESARQ")                      # al empezar dice la vista en curso
    assert "A demoler: 1, Nuevo: 1; vista: Estado reformado" in str(s.out[-2])
    s.history.undo()
    assert capas.get("ARQ-FASE-NUEVO").is_off() and capas.get("ARQ-FASE-DEMOLER").is_on()
    assert not s.tool("VISTAFASESARQ").on_option("Otra")


def test_vista_sin_capas_de_fase(plugin):
    s = Session(plugin)
    t = s.tool("VISTAFASESARQ")
    assert "Ningún elemento tiene fase" in str(s.out[0])
    assert t.on_option("Comparativa")
    assert "no hay capas de fase" in str(s.out[-2])


def test_capas_de_nivel_llevan_la_fase(plugin):
    s = Session(plugin)
    catalogo = modulo(plugin, "levels")
    datos = deepcopy(catalogo.load(s.document))
    datos["layer_managed"] = True
    s.history.execute(catalogo.StoreCatalog(datos))
    draw(s.tool("MURO"), (0, 0), (8, 0), (8, 6), (0, 6), (0, 0))
    sufijo = modulo(plugin, "level_layers").suffix(catalogo.load(s.document), datos["active"])
    sur = _muro_sur(s)
    _fase(s, [sur], "Demoler")
    assert _capas_contorno(s, sur) == {"ARQ-FASE-DEMOLER" + sufijo}
    s.tool("VISTAFASESARQ").on_option("Reformado")
    assert s.document.doc.layers.get("ARQ-FASE-DEMOLER" + sufijo).is_off()


def test_ifc_lleva_el_status_de_cada_fase(plugin, tmp_path):
    """La fase llega al Status del Pset común en el IFC de IngeTrazo (validar_ifc)."""
    import json
    import os

    pytest.importorskip("ifcopenshell")
    if not os.environ.get("INGETRAZO_SRC"):
        pytest.skip("requiere INGETRAZO_SRC con las fuentes de IngeTrazo")
    from tests.test_v14911_validar_ifc import _validar

    s = _casa(plugin)
    _pilar(s, 6.0, 4.0)
    _fase(s, [_muro_sur(s)], "Demoler")
    _fase(s, _entidades(s, "column"), "Nuevo")
    _fase(s, [e for e in s.walls().values() if e is not _muro_sur(s)], "Existente")
    ruta = tmp_path / "reforma.arqbim"
    modulo(plugin, "exchange").write(s.document.doc, str(ruta))
    ifc = tmp_path / "reforma.ifc"
    proceso = _validar(ruta, "--ifc", str(ifc))
    assert proceso.returncode == 0, proceso.stdout[-3000:] + proceso.stderr[-3000:]
    informe = json.loads(proceso.stdout)
    assert informe["errores"] == []
    contrato = json.loads(ruta.read_text(encoding="utf-8"))
    assert informe["con_fase"] == sum(1 for e in contrato["elements"] if e.get("status"))
    import ifcopenshell
    import ifcopenshell.util.element as U

    estados, fichero = {}, ifcopenshell.open(str(ifc))
    for clase in ("IfcWall", "IfcColumn", "IfcDoor"):
        for e in fichero.by_type(clase):
            estados.setdefault(clase, set()).update(
                U.get_psets(e, psets_only=True)[f"Pset_{clase[3:]}Common"]["Status"])
    assert estados == {"IfcWall": {"DEMOLISH", "EXISTING"}, "IfcColumn": {"NEW"}, "IfcDoor": {"DEMOLISH"}}


def test_ifc_status_en_ventanas_forjados_y_escaleras(plugin, tmp_path):
    """E15: la fase llega también a IfcWindow, IfcSlab e IfcStair (o se informa qué clase no la admite)."""
    import json
    import os

    pytest.importorskip("ifcopenshell")
    if not os.environ.get("INGETRAZO_SRC"):
        pytest.skip("requiere INGETRAZO_SRC con las fuentes de IngeTrazo")
    from tests.test_v14910_escaleras import _insertar
    from tests.test_v14911_validar_ifc import _validar
    from tests.test_wall_tools import draw

    s = _casa(plugin)
    s.history.execute(modulo(plugin, "architectural_v10").create_opening(
        _muro_sur(s), 6.0, width=1.2, height=1.2, kind="ventana", sill=0.9))
    _insertar(s, arranque=(1.0, 1.2), subida=(5.0, 1.2))
    forjado = s.tool("FORJADO")
    draw(forjado, (0, 0), (8, 0), (8, 6), (0, 6))
    forjado.on_enter()
    ventana = [e for e in _entidades(s, "opening") if s.meta(e).get("type") == "window"]
    assert ventana, [s.meta(e) for e in _entidades(s, "opening")]
    _fase(s, ventana, "Demoler")
    _fase(s, _entidades(s, "slab"), "Nuevo")
    _fase(s, _entidades(s, "stair"), "Existente")
    ruta = tmp_path / "reforma.arqbim"
    modulo(plugin, "exchange").write(s.document.doc, str(ruta))
    ifc = tmp_path / "reforma.ifc"
    proceso = _validar(ruta, "--ifc", str(ifc))
    assert proceso.returncode == 0, proceso.stdout[-3000:] + proceso.stderr[-3000:]
    assert json.loads(proceso.stdout)["errores"] == []
    import ifcopenshell
    import ifcopenshell.util.element as U

    estados, fichero = {}, ifcopenshell.open(str(ifc))
    for clase in ("IfcWindow", "IfcSlab", "IfcStair"):
        for e in fichero.by_type(clase):
            estados.setdefault(clase, set()).update(
                U.get_psets(e, psets_only=True).get(f"Pset_{clase[3:]}Common", {}).get("Status") or ["(sin Status)"])
    assert estados == {"IfcWindow": {"DEMOLISH"}, "IfcSlab": {"NEW"}, "IfcStair": {"EXISTING"}}, estados
