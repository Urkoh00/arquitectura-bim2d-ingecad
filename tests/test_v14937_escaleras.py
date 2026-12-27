# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escalera por su recorrido, peldaños compensados, pasamanos y hueco del forjado (v1.49.37).
import itertools
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

from arquitectura_ingecad import escalera_tools as ET
from arquitectura_ingecad import escaleras as E
from arquitectura_ingecad import escaleras_hueco as H
from arquitectura_ingecad import escaleras_pasamanos as B
from arquitectura_ingecad import escaleras_trazado as T
from arquitectura_ingecad import exchange as X
from arquitectura_ingecad import levels as L
from arquitectura_ingecad import mediciones as M
from arquitectura_ingecad import slabs
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.escaleras_edicion import EditarEscalera
from arquitectura_ingecad.geom import polygon as P
from arquitectura_ingecad.geom import solids
from arquitectura_ingecad.geom.soldadura import es_estanco
from tests.escenario_auditoria4 import Sesion
from tests.test_v14934_ifc_directo import _geometria, _modelo

L_ = [(0, 0), (2.5, 0), (2.5, 2.5)]
RECORRIDOS = {"recta": [(0, 0), (4.3, 0)], "izquierda": L_, "derecha": [(0, 0), (2.5, 0), (2.5, -2.5)],
              "vuelta": [(0, 0), (2.6, 0), (2.6, 1.3), (0, 1.3)], "zeta": [(0, 0), (2.2, 0), (2.2, 2.4), (4.4, 2.4)],
              "oblicua": [(0, 0), (2.6, 0), (4.2, 1.6)], "tres": [(0, 0), (2, 0), (2, 2.6), (0, 2.6), (0, 1.6)]}


def _datos(**valores):
    return dict(E.normalizar({"rise": 2.8, "risers": 16, **valores}), position=[0.0, 0.0], id="e")


# --- Geometría -------------------------------------------------------------------------

@pytest.mark.parametrize("ancho", (0.8, 1.0, 1.2))
@pytest.mark.parametrize("nombre", sorted(RECORRIDOS))
def test_los_peldanos_llenan_la_escalera_sin_solaparse(nombre, ancho):
    eje = T.Trazado(RECORRIDOS[nombre], ancho)
    entera = P.area(eje.derecha.puntos + eje.izquierda.puntos[::-1])
    lineas, huella = T.compensada(eje, 16, 3)
    assert len(lineas) == 16 and huella == pytest.approx(lineas[-1].s / 15)
    piezas = [T.franja(eje, a, b) for a, b in zip(lineas, lineas[1:])]
    assert math.fsum(map(P.area, piezas)) == pytest.approx(entera, abs=1e-9)
    assert min(map(P.area, piezas)) > 0.05
    # arranque y llegada, perpendiculares a su tramo
    for linea, u in ((lineas[0], eje.u[0]), (lineas[-1], eje.u[-1])):
        v = (linea.izquierda[0] - linea.derecha[0], linea.izquierda[1] - linea.derecha[1])
        assert v[0] * u[0] + v[1] * u[1] == pytest.approx(0.0, abs=1e-9)


@pytest.mark.parametrize("ancho,esquina,pasamanos,reflejada", list(itertools.product(
    (0.8, 1.0, 1.2), ("meseta", "compensada"), ("pasamanos", "barandilla"), (False, True))))
def test_solidos_cerrados_y_volumen_exacto_lejos_del_origen(ancho, esquina, pasamanos, reflejada):
    casos = [("recta", []), ("l", []), ("u", []), *(("trazado", v) for v in RECORRIDOS.values())]
    for (tipo, recorrido), prolongar in itertools.product(casos, (0.0, 0.3)):
        datos = _datos(stair_type=tipo, path=recorrido, width=ancho, corner=esquina, handrail_inner=pasamanos,
                       handrail_outer=pasamanos, handrail_extend=prolongar, mirrored=reflejada, rotation=33.0, base=3.0)
        datos["position"] = [702345.12, 4301234.56]
        celdas = E.celdas(datos)
        caras = solids.boundary(celdas)
        assert es_estanco(X._faces_json(caras))[0]
        esperado = math.fsum(abs(P.area(c)) * (z1 - z0) for c, (z0, z1) in celdas)
        assert solids.face_volume(caras) == pytest.approx(esperado, abs=1e-5)
        for campo in ("handrail_inner", "handrail_outer"):
            caras, largo = B.solidos(datos, campo)
            assert es_estanco(X._faces_json(caras))[0] and solids.face_volume(caras) > 0
            assert largo > 3.0


def test_la_compensacion_ensancha_el_lado_estrecho():
    eje = T.Trazado(L_, 1.0)
    estrechos = []
    for n in (1, 2, 3, 4):
        lineas, _h = T.compensada(eje, 16, n)
        estrechos.append(min(T.huellas_a(eje, lineas, 0.0, "estrecho")))
        assert min(T.huellas_a(eje, lineas, 0.5, "estrecho")) == pytest.approx(lineas[1].s, abs=5e-5)
    assert estrechos == sorted(estrechos) and estrechos[2] > 0.17
    with pytest.raises(ValueError, match="se juntan"):
        T.compensada(eje, 16, 0)


def test_mesetas_absorben_lo_que_sobra():
    datos = _datos(stair_type="trazado", path=[(0, 0), (2.2, 0), (2.2, 2.6), (0, 2.6)], going=0.28)
    forma = E.disposicion(datos)
    assert sum(E.tramos(datos)) == 16 and len(forma["mesetas"]) == 2 and E.huella(datos) == 0.28
    assert all(t["largo"] == pytest.approx((t["peldanos"] - 1) * 0.28) for t in forma["tramos"])
    assert forma["camino"][0] == (0.0, 0.0) and math.dist(forma["camino"][-1], (0.0, 2.6)) < 1e-9
    # un lado corto entre dos esquinas es una sola meseta
    assert len(E.disposicion(_datos(stair_type="trazado", path=RECORRIDOS["vuelta"]))["mesetas"]) == 1
    # si no caben con la huella pedida, se usa la mayor que cabe
    corta = _datos(stair_type="trazado", path=[(0, 0), (2.2, 0), (2.2, 2.2)], going=0.28)
    assert 0.2 < E.huella(corta) < 0.28 and corta["going"] == 0.28


@pytest.mark.parametrize("valores,motivo", (
    ({"path": [(0, 0)]}, "dos puntos"), ({"path": [(0, 0), (3, 0), (0.5, 0.1)]}, "vuelve sobre"),
    ({"path": [(0, 0), (3, 0), (3, 0.5), (5, 0.5)]}, "más corto"), ({"path": [(0, 0), (1.0, 0)]}, "demasiado corto"),
    ({"path": [(0, 0), (0, 3)]}, r"\+x"), ({"path": [(0, 0), (float("nan"), 0)]}, "no válidas"),
    ({"path": [(0, 0), (4, 0), (4, 3), (1, 3), (1, -2)], "risers": 30}, "consigo mismo"),
    ({"path": L_, "winders": 50}, "compensados"), ({"path": L_, "handrail_height": 3}, "pasamanos"),
    ({"path": L_, "corner": "otra"}, "esquinas"), ({"path": L_, "slab_hole": "si"}, "forjado"),
))
def test_lo_que_no_se_puede_construir(valores, motivo):
    with pytest.raises(ValueError, match=motivo):
        E.normalizar({"stair_type": "trazado", **valores})


def test_las_escaleras_anteriores_no_cambian():
    for tipo in ("recta", "l", "u"):
        datos = E.normalizar({"stair_type": tipo})
        assert not E.por_trazado(datos) and E.tipo_ifc(datos) == E.TIPO_IFC[tipo] and E.huella(datos) == datos["going"]
        assert datos["slab_hole"] == datos["handrail_inner"] == "no" or datos["handrail_inner"] == "ninguno"


# --- DB-SUA 1, 4 -----------------------------------------------------------------------

def _estados(**valores):
    return {c: e for c, _v, _l, e in E.comprobaciones(_datos(**valores))}


def test_db_sua_de_los_tramos_curvos():
    ele = _estados(stair_type="l", corner="compensada")
    assert ele["Huella a 50 cm del borde interior"] == ele["2C + H a 50 cm de los dos bordes"] == "CUMPLE"
    assert ele["Huella en el lado ancho"] == "CUMPLE" and "Longitud de la meseta" not in ele
    assert _estados(stair_type="u", corner="compensada")["Huella en el lado ancho"] == "INCUMPLE"       # 0,456 > 0,44
    assert _estados(stair_type="l", corner="compensada", going=0.25)["Huella a 50 cm del borde interior"] == "INCUMPLE"
    assert _estados(stair_type="l", corner="compensada", public=True)["Tramo curvo en zona pública"] == "REVISAR"
    restringido = _estados(stair_type="l", corner="compensada", use="restringido", width=0.8, going=0.25, risers=14)
    assert restringido["Huella en el lado estrecho"] == restringido["Huella en el lado ancho"] == "CUMPLE"


def test_db_sua_del_pasamanos():
    dos = dict(handrail_inner="barandilla", handrail_outer="pasamanos")
    assert _estados()["Pasamanos"] == "REVISAR"
    assert _estados(**dos)["Pasamanos"] == "CUMPLE"
    assert _estados(handrail_inner="pasamanos")["Pasamanos"] == "REVISAR"                # sin ascensor, en los dos lados
    assert _estados(handrail_inner="pasamanos", lift=True)["Pasamanos"] == "CUMPLE"
    assert _estados(**dos, handrail_height=0.85)["Pasamanos"] == "INCUMPLE"
    assert _estados(**dos, handrail_extend=0.1)["Pasamanos"] == "REVISAR"


def test_el_pasamanos_va_a_su_altura_y_se_prolonga():
    datos = _datos(stair_type="recta", handrail_inner="pasamanos", handrail_height=0.9, handrail_extend=0.3)
    puntos = B.recorrido(datos, "handrail_inner")
    c = E.contrahuella(datos)
    assert puntos[0] == pytest.approx((-0.3, 0.43, 0.9)) and puntos[-1] == pytest.approx((15 * 0.28 + 0.3, 0.43, 2.8 + 0.9))
    assert puntos[1] == pytest.approx((0.0, 0.43, c + 0.9)) and len(puntos) == 4
    claros = [b[0][0][0] - a[0][1][0] for a, b in itertools.pairwise(B._barrotes({**datos, "handrail_inner": "barandilla"}, "handrail_inner"))]
    assert max(claros) <= 0.10 + 1e-9


# --- Orden -------------------------------------------------------------------------------

def _orden(s, **valores):
    tool = ET.EscaleraTexto.__new__(ET.EscaleraTexto)
    s.ctx.prompt, s.ctx.finish = (lambda t: s.avisos.append(t)), (lambda: s.avisos.append("<fin>"))
    tool.ctx = s.ctx
    tool.start()
    tool.values.update(valores)
    return tool


def _escaleras(s):
    return [e for e in s.d.doc.modelspace() if (metadata(e) or {}).get("kind") == "stair"]


@pytest.mark.parametrize("sitio", ("eje", "izquierda", "derecha"))
def test_dibujar_por_puntos_y_un_solo_deshacer(sitio):
    with Sesion() as s:
        hondo = s.h.depth
        tool = _orden(s, stair_type="trazado", corner="compensada", rise=2.8, risers=16, going=0.28)
        while tool.sitio != sitio:
            assert tool.on_option("Lado")
        for p in ((10, 5), (10, 8), (7, 8)):
            tool.on_point(p)
        assert "16 peldaños" in s.avisos[-1] or "faltan" in s.avisos[-1]
        assert tool.preview_segments((6.5, 8))
        tool.on_enter()
        [escalera] = _escaleras(s)
        datos = E.leer(escalera)
        assert s.h.depth == hondo + 1 and datos["rotation"] == pytest.approx(90.0)
        eje = [E.a_planta(datos, p) for p in datos["path"]]
        desfase = {"eje": 0.0, "izquierda": 0.5, "derecha": -0.5}[sitio]
        assert eje[0] == pytest.approx((10 + desfase, 5)) and eje[1] == pytest.approx((10 + desfase, 8 + desfase))
        s.h.undo()
        assert not _escaleras(s)


@pytest.mark.parametrize("esquina", ("meseta", "compensada"))
def test_ajustar_deja_la_huella_pedida(esquina):
    with Sesion() as s:
        tool = _orden(s, stair_type="trazado", corner=esquina, rise=2.8, risers=16, going=0.28)
        tool.on_point((0, 0))
        tool.on_point((2.5, 0))
        tool.on_point((2.5, 1.2))
        assert "faltan" in s.avisos[-1]
        assert tool.on_option("j")
        [escalera] = _escaleras(s)
        assert E.huella(E.leer(escalera)) == pytest.approx(0.28, abs=1e-9)
        assert s.d._arq_opciones_escalera["going"] == 0.28


def test_retroceder_cambiar_esquinas_y_tipo_sin_recorrido():
    with Sesion() as s:
        tool = _orden(s)
        tool.values["stair_type"] = "trazado"
        tool._prompt()
        assert "primer punto" in s.avisos[-1]
        tool.on_point((0, 0))
        tool.on_point((3, 0))
        assert tool.on_option("r") and len(tool.puntos) == 1
        assert tool.on_option("c") and tool.values["corner"] == "compensada"
        assert tool.on_option("m") and tool.values["corner"] == "meseta"
        tool.on_enter()
        assert not _escaleras(s) and s.avisos[-1] == "<fin>"


def test_escala_giro_y_edicion_conservan_el_recorrido():
    from core.actions import TransformCommand
    from ezdxf.math import Matrix44

    with Sesion() as s:
        _angulo = ET.en_local([(0, 0), (2.5, 0), (2.5, 2.5)])
        ET.insertar(s.ctx, (0, 0), 0, {"stair_type": "trazado", "corner": "compensada", "path": _angulo[2], "risers": 16, "rise": 2.8})
        [e] = _escaleras(s)
        huella = E.huella(E.leer(e))
        s.h.execute(TransformCommand("MOVER", [e], Matrix44.scale(0.8, 0.8, 0.8) @ Matrix44.z_rotate(math.pi / 2) @ Matrix44.translate(5, 6, 0)))
        datos = E.leer(e)
        assert datos["path"][1] == pytest.approx([2.0, 0.0], abs=1e-9) and E.huella(datos) == pytest.approx(0.8 * huella)
        s.h.undo()
        ident = metadata(e)["id"]
        s.aplicar(EditarEscalera(e, {"width": 0.9, "handrail_outer": "pasamanos"}))
        datos = E.leer(e)
        assert datos["id"] == ident and datos["width"] == 0.9 and len(datos["path"]) == 3


# --- Hueco del forjado ---------------------------------------------------------------------

def _con_forjado(s, **valores):
    catalogo = L.load(s.d)
    catalogo["levels"].append({"id": "n1", "name": "Planta primera", "elevation": 3.0})
    L.apply(s.ctx, catalogo)
    slabs.apply_new(s.ctx, [(0, 0), (10, 0), (10, 8), (0, 8)], thickness=0.3, top_offset=3.0)
    ET.insertar(s.ctx, (2, 2), 0, {"rise": 3.0, "risers": 18, "slab_hole": "todo", **valores})
    return _escaleras(s)[-1]


def _forjado(s):
    return slabs.read(next(e for e in s.d.doc.modelspace() if (metadata(e) or {}).get("kind") == "slab"))


@pytest.mark.parametrize("valores", (
    {}, {"stair_type": "l"}, {"stair_type": "u"}, {"stair_type": "u", "corner": "compensada"},
    {"stair_type": "l", "corner": "compensada"}), ids=("recta", "ele", "u", "u_compensada", "ele_compensada"))
def test_abre_sigue_y_cierra_el_hueco(valores):
    from core.actions import EraseCommand, TransformCommand
    from ezdxf.math import Matrix44

    with Sesion() as s:
        hondo = s.h.depth
        e = _con_forjado(s, **valores)
        forjado = _forjado(s)
        assert len(forjado["holes"]) == 1 and list(forjado["stair_holes"].values()) == [metadata(e)["id"]]
        ocupado = math.fsum(abs(P.area(p)) for p in E.huella_planta(E.leer(e)))
        assert abs(P.area(forjado["holes"][0])) >= ocupado - 1e-6                     # en U, también el ojo
        ident, antes = forjado["hole_ids"], forjado["holes"][0]
        assert not [i for i in s.contrato()["issues"] if "forjado" in i]
        s.h.execute(TransformCommand("MOVER", [e], Matrix44.translate(1.0, 0.5, 0)))
        forjado = _forjado(s)
        assert forjado["hole_ids"] == ident
        assert H._iguales(forjado["holes"][0], [(x + 1.0, y + 0.5) for x, y in antes])
        s.h.undo()
        assert H._iguales(_forjado(s)["holes"][0], antes)
        s.h.execute(EraseCommand([e]))
        assert _forjado(s)["holes"] == [] and "stair_holes" not in _forjado(s)
        s.h.undo()
        assert len(_forjado(s)["holes"]) == 1
        s.aplicar(EditarEscalera(e, {"slab_hole": "no"}))
        assert _forjado(s)["holes"] == []
        while s.h.depth > hondo:
            s.h.undo()
        assert not _escaleras(s)


def test_solo_donde_falta_altura():
    with Sesion() as s:
        e = _con_forjado(s, slab_hole="altura")
        datos, [hueco] = E.leer(e), _forjado(s)["holes"]
        entero = math.fsum(abs(P.area(p)) for p in E.huella_planta(datos))
        c = E.contrahuella(datos)
        # bajo el forjado quedan los peldaños con 2,20 m o más: cota ≤ 2,70 − 2,20
        assert entero - abs(P.area(hueco)) == pytest.approx(math.floor(0.5 / c + 1e-9) * 0.28, abs=1e-9)


def test_respeta_los_huecos_dibujados_a_mano():
    with Sesion() as s:
        e = _con_forjado(s, slab_hole="no")
        entidad = next(x for x in s.d.doc.modelspace() if (metadata(x) or {}).get("kind") == "slab")
        registro = slabs.read(entidad)
        registro["holes"].append([(1.5, 1), (8, 1), (8, 3), (1.5, 3)])
        s.aplicar(slabs.EditSlab(entidad, registro))
        s.aplicar(EditarEscalera(e, {"slab_hole": "todo"}))
        assert len(_forjado(s)["holes"]) == 1 and "stair_holes" not in _forjado(s)       # ya la cubre
        registro = slabs.read(entidad)
        registro["holes"] = [[(1.5, 1), (4, 1), (4, 3), (1.5, 3)]]
        registro["hole_ids"] = []
        s.aplicar(slabs.EditSlab(entidad, registro))
        assert len(_forjado(s)["holes"]) == 1
        assert "HUECOFORJADO" in H.motivo_de(s.d.doc, metadata(e)["id"])                # lo cruza: se avisa


def test_al_copiar_la_planta_cada_escalera_abre_su_forjado():
    from arquitectura_ingecad import copia_plantas as CP

    with Sesion() as s:
        catalogo = L.load(s.d)
        baja = catalogo["active"]
        catalogo["levels"] += [{"id": "n1", "name": "Planta primera", "elevation": 3.0}, {"id": "n2", "name": "Planta segunda", "elevation": 6.0}]
        L.apply(s.ctx, catalogo)
        slabs.apply_new(s.ctx, [(0, 0), (10, 0), (10, 8), (0, 8)], thickness=0.3)
        ET.insertar(s.ctx, (2, 2), 0, {"rise": 3.0, "risers": 18, "slab_hole": "todo", "stair_type": "u"})
        CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1", "n2"])
        leidos = {round(f["base"] + f["thickness"], 6): f for e in s.d.doc.modelspace()
                  if (metadata(e) or {}).get("kind") == "slab" for f in [slabs.read(e)]}
        suben = {round(d["base"] + d["rise"], 6): d["id"] for e in _escaleras(s) for d in [E.leer(e)]}
        assert {z: list((f.get("stair_holes") or {}).values()) for z, f in leidos.items()} == {
            0.0: [], 3.0: [suben[3.0]], 6.0: [suben[6.0]]}


# --- Contrato, IFC, mediciones e IngeTrazo ----------------------------------------------------

def _casa(s):
    e = _con_forjado(s, stair_type="u", corner="compensada", handrail_inner="barandilla", handrail_outer="pasamanos")
    ET.insertar(s.ctx, (2, 6), 0, {"stair_type": "trazado", "path": [[0, 0], [2.5, 0], [2.5, -2.5]], "rise": 1.4, "risers": 8,
                                   "handrail_inner": "pasamanos"})
    return e


def test_ifc_valido_con_pasamanos_y_hueco(tmp_path):
    with Sesion() as s:
        _casa(s)
        contrato, modelo, _avisos = _modelo(s, tmp_path / "e.ifc")
        _geometria(contrato, modelo)
        grupos, _issues = M.medir(s.d.doc)
    tipos = {e.PredefinedType for e in modelo.by_type("IfcStair")}
    assert tipos == {"HALF_WINDING_STAIR", "QUARTER_TURN_STAIR"}
    assert sorted(e.PredefinedType for e in modelo.by_type("IfcRailing")) == ["GUARDRAIL", "HANDRAIL", "HANDRAIL"]
    assert len(modelo.by_type("IfcRelVoidsElement")) == 1
    escalera = next(e for e in contrato["elements"] if e["ifc_class"] == "IfcStair" and e["params"]["corner"] == "compensada")
    datos = escalera["psets"]["Pset_StairCommon"]
    assert datos["TreadLengthAtOffset"] == pytest.approx(0.28) and 0.04 < datos["TreadLengthAtInnerSide"] < 0.1
    medidas = [g for g in grupos if g.clave.startswith("pasamanos|")]
    assert len(medidas) == 2 and sum(len(g.medidas) for g in medidas) == 3


def test_ingetrazo_la_recibe_y_la_exporta(tmp_path):
    if not os.environ.get("INGETRAZO_SRC"):
        pytest.skip("IngeTrazo no está disponible")
    with Sesion() as s:
        _casa(s)
        contrato = X.build(s.d.doc)
    ruta = tmp_path / "e.arqbim"
    ruta.write_text(json.dumps(contrato), encoding="utf-8")
    hecho = subprocess.run([sys.executable, "-X", "utf8", "-I", str(Path(__file__).with_name("escenario_v14937_escaleras.py")), str(ruta)],
                           capture_output=True, text=True, encoding="utf-8", timeout=180, check=False)
    assert hecho.returncode == 0, hecho.stderr[-1500:]
