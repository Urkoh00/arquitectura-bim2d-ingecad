# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fijos laterales y montante superior de puertas y ventanas (v1.49.39).
import itertools
import math

import pytest

from arquitectura_ingecad import exchange as X
from arquitectura_ingecad import fijos as FJ
from arquitectura_ingecad import habitabilidad as HAB
from arquitectura_ingecad import openings as OP
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.geom import junctions as J
from arquitectura_ingecad.geom.soldadura import es_estanco
from tests.escenario_auditoria4 import Sesion
from tests.test_v14934_ifc_directo import _geometria, _modelo

FIJOS = {"fijo_inicio": 0.45, "fijo_final": 0.35, "fijo_superior": 0.5}


def _muro(grados=0.0, origen=(0.0, 0.0), espesor=0.3, curvo=False):
    a = math.radians(grados)
    fin = (origen[0] + 6 * math.cos(a), origen[1] + 6 * math.sin(a))
    if curvo:
        return J.walls_from_records([("m", {"id": "m", "a": list(origen), "b": list(fin), "thickness": espesor, "height": 3.0,
                                            "reference": "eje", "bulge": 0.2})])[0]
    return J.Wall("m", origen, fin, espesor, "eje")


def _rec(tipo="door", **extra):
    base = {"id": "x", "type": tipo, "offset": 1.0, "sill": 0.0, "height": 2.7, "width": 0.825 + 0.06 + 0.8}
    if tipo == "window":
        base.update(width=2.4, sill=0.4, height=2.0)
    return OP.normalise({**base, **FIJOS, **extra})


def _caja(p):
    if "box" in p:
        a, b, o0, o1, z0, z1 = p["box"]
        return a, b, o0, o1, z0, z1
    c, _h, o0, o1 = p["prism"]
    return min(v[0] for v in c), max(v[0] for v in c), o0, o1, min(v[1] for v in c), max(v[1] for v in c)


def test_la_hoja_es_la_del_modulo_y_el_hueco_el_de_todo():
    rec = _rec()
    assert rec["leaf"] == pytest.approx(0.825) and OP.clear_width(rec)[0] == pytest.approx(0.825)
    partes = OP.carpentry_parts(_muro(), rec, 0.0)
    (cerco,), (hoja,) = ([p for p in partes if p["role"] == r] for r in ("frame", "leaf"))
    assert _caja(cerco)[0] == 1.0 and _caja(cerco)[1] == pytest.approx(1.0 + rec["width"]) and _caja(cerco)[5] == 2.7
    assert len(cerco["prism"][1]) == 4
    assert _caja(hoja)[0] == pytest.approx(1.48, abs=1e-3) and _caja(hoja)[5] == pytest.approx(2.7 - .5 - .03, abs=1e-3)
    assert [p["name"] for p in partes if p["role"] == "glass"] == ["Vidrio fijo inicial", "Vidrio fijo final", "Vidrio del montante"]
    assert FJ.area_vidrio(rec) == pytest.approx(0.42 * 2.14 + 0.32 * 2.14 + (rec["width"] - .06) * 0.47)


@pytest.mark.parametrize("tipo", ("door", "window"))
def test_todas_las_combinaciones_dan_solidos_cerrados_sin_solapes(tipo):
    hechas = 0
    extras = [{}, {"tapajuntas_ancho": 0.07}, {"proteccion": "persiana", "face": "interior"}, {"proteccion": "contraventana"}]
    for operacion, lado, hojas, extra in itertools.product(OP.OPERATIONS[tipo], (1, -1), (1, 2), extras):
        for claves in (("fijo_inicio",), ("fijo_final",), ("fijo_superior",), FJ.CLAVES):
            rec = {"id": "x", "type": tipo, "offset": 1.0, "sill": 0.0 if tipo == "door" else 0.4, "height": 2.7 if tipo == "door" else 2.0,
                   "width": 2.6, "operation": operacion, "side": lado, "leaves": hojas, **extra, **{c: FIJOS[c] for c in claves}}
            rec = OP.normalise(rec)
            muro = _muro(33.0, (702345.1, 4301234.5))
            partes = OP.carpentry_parts(muro, rec, 0.0)
            caras, piezas, volumen = X._solidos(partes + OP.PT.piezas(muro, rec, 0.0), OP.carpentry_spec(muro, rec), 0.0)
            assert es_estanco(X._faces_json(caras))[0] and volumen > 0
            for a, b in itertools.combinations([p for p in partes if "box" in p and p["role"] in ("glass", "leaf", "trim", "sill")], 2):
                p, q = _caja(a), _caja(b)
                assert min(min(p[i + 1], q[i + 1]) - max(p[i], q[i]) for i in (0, 2, 4)) < 1e-9, (a["name"], b["name"], rec)
            assert OP.plan_symbol(muro, rec) and (operacion == "FIXED" or OP.simbolos_apertura_alzado(rec))
            hechas += 1
    assert hechas >= 128


def test_la_planta_ensena_los_laterales_y_no_el_montante():
    muro = _muro()
    sin = OP.plan_symbol(muro, OP.normalise(FJ.sin_fijos({**_rec(), "width": 0.885})))
    arriba = OP.plan_symbol(muro, OP.normalise({**FJ.sin_fijos(_rec()), "width": 0.885, "fijo_superior": 0.5}))
    assert len(arriba) == len(sin)
    assert len(OP.plan_symbol(muro, _rec())) == len(sin) + 4
    puntos = [p for item in OP.plan_symbol(muro, _rec("window", sill_kind="vierteaguas")) if item[0] == "poly" for p in item[1]]
    assert min(p[0] for p in puntos) == pytest.approx(1.0 - OP.SILL_OVERHANG) and max(p[0] for p in puntos) == pytest.approx(3.4 + OP.SILL_OVERHANG)


def test_en_un_muro_curvo_se_apoya_en_la_cuerda():
    muro = _muro(curvo=True)
    rec = OP.normalise({**_rec("window"), "chord": OP.chord_of(muro, 2.4)})
    partes = OP.carpentry_parts(muro, rec, 0.0)
    caras, _p, volumen = X._solidos(partes, OP.carpentry_spec(muro, rec), 0.0)
    assert es_estanco(X._faces_json(caras))[0] and volumen > 0 and OP.plan_symbol(muro, rec)


@pytest.mark.parametrize("extra,texto", (
    ({"fijo_inicio": -1}, "no válida"), ({"fijo_inicio": 0.06}, "mínimo"), ({"fijo_inicio": 1.4}, "sitio para la hoja"),
    ({"fijo_superior": 2.5}, "altura para la hoja"), ({"frame_width": 0.0}, "cerco"), ({"curve_mode": "curva"}, "plana"),
))
def test_lo_que_no_cabe_se_rechaza(extra, texto):
    registro = {"type": "door", "offset": 0, "sill": 0, "width": 1.7, "height": 2.7, "frame_width": 0.03, **FIJOS, **extra}
    with pytest.raises(ValueError, match=texto):
        FJ.validar(registro)
    if "curve_mode" not in extra:
        assert any(texto in p for p in OP.dimension_problems(registro))


def test_sin_fijos_nada_cambia():
    rec = OP.normalise({"type": "door", "offset": 0, "sill": 0, "width": 0.885, "height": 2.1, "fijo_inicio": 0.0})
    assert not set(FJ.CLAVES) & rec.keys() and FJ.modulo(rec) is rec
    hueco = OP.normalise({"type": "gap", "offset": 0, "sill": 0, "width": 0.885, "height": 2.1, "fijo_inicio": 0.4})
    assert not set(FJ.CLAVES) & hueco.keys()


def test_iluminan_pero_no_ventilan():
    rec = _rec("window", operation="SIDEHUNG")
    assert HAB.practicable(rec) == pytest.approx((2.4 - 0.8) * (2.0 - 0.5))
    assert HAB.practicable(_rec("window", operation="FIXED")) == 0.0


def test_en_el_dibujo_el_ifc_y_la_memoria(tmp_path):
    from arquitectura_ingecad.architectural_v10 import create_opening, edit_opening
    from arquitectura_ingecad.memoria_modelo import leer

    with Sesion() as s:
        muro = s.muro((0, 0), (8, 0), 0.3, 3.0)
        puerta = s.aplicar(create_opening(muro, 1.0, 1.685, 0.0, 2.7, "door", **FIJOS), kind="opening")
        ventana = s.aplicar(create_opening(muro, 4.0, 2.4, 0.4, 2.0, "window", **FIJOS), kind="opening")
        contrato, ifc, _avisos = _modelo(s, tmp_path / "fijos.ifc")
        _geometria(contrato, ifc)
        clases = {e["ifc_class"]: e for e in contrato["elements"]}
        assert clases["IfcDoor"]["params"]["fijo_superior"] == 0.5 and "Fijos" in clases["IfcWindow"]["psets"]["ARQ_IngeCAD"]
        v = ifc.by_type("IfcWindow")[0]
        assert v.PartitioningType == "USERDEFINED" and "fijos laterales" in v.UserDefinedPartitioningType
        assert ifc.by_type("IfcDoor")[0].OverallWidth == pytest.approx(1.685)
        definiciones = {p["prefijo"]: p["definicion"] for p in leer(s.d.doc)}
        assert definiciones["P"]["fijos"]["superior"] == 0.5 and definiciones["P"]["materiales"]["glass"] == "Vidrio"
        # quitarlos deja el registro como si nunca los hubiera tenido
        s.aplicar(edit_opening(puerta, **dict.fromkeys(FJ.CLAVES, 0.0)), kind="opening")
        assert not set(FJ.CLAVES) & metadata(puerta).keys()
        assert metadata(puerta)["leaf"] == pytest.approx(1.685 - 0.06)
        assert metadata(ventana)["fijo_inicio"] == 0.45
        s.h.undo()
        assert metadata(puerta)["fijo_inicio"] == 0.45


@pytest.mark.parametrize("tipo", ("door", "window"))
def test_la_ficha_los_lee_y_calcula_el_hueco(tipo):
    from PySide6.QtWidgets import QApplication

    from arquitectura_ingecad.bim_dialogs import carpentry_form

    app = QApplication.instance() or QApplication([])
    ficha, leer = carpentry_form(type("C", (), {"services": None})(), _rec(tipo))
    valores = leer()
    assert {c: valores[c] for c in FJ.CLAVES} == FIJOS
    if tipo == "door":
        ficha._arq["leaf"].setValue(0.925)
        assert leer()["width"] == pytest.approx(0.925 + 0.06 + 0.8)
    ficha._arq["fijo_inicio"].setValue(0.0)
    assert leer()["fijo_inicio"] == 0.0
    assert not ficha.grab().isNull()
    app.processEvents()


def test_por_texto_se_piden_y_se_aplican():
    from arquitectura_ingecad.linea_fichas import normalizar_carpinteria

    datos = {"type": "door", "leaves": 1, "leaf": 0.825, "leaf2": 0.0, "frame_width": 0.03, "height": 2.7, "sill": 0.0,
             "glass_material": "Vidrio laminado", **FIJOS}
    salida = normalizar_carpinteria(datos)
    assert salida["width"] == pytest.approx(1.685) and salida["glass_material"] == "Vidrio laminado"
