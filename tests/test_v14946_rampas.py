# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: rampas BIM rectas (v1.49.46): tramos, sólido, DB-SUA 1, 4.3, edición, contrato, IngeTrazo e IFC.
import math

import pytest
from core import actions
from ezdxf.math import Matrix44

from arquitectura_ingecad import cumplimiento, interferencias
from arquitectura_ingecad import rampa_tools as RT
from arquitectura_ingecad import rampas as R
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.geom.solids import face_volume
from arquitectura_ingecad.geom.soldadura import es_estanco
from tests.escenario_auditoria4 import Sesion
from tests.test_v14927_unidades import LUGARES


def _rampas(s):
    return [e for e in s.d.doc.modelspace() if (metadata(e) or {}).get("kind") == "ramp"]


def _datos(**valores):
    return {**R.normalizar(valores), "position": [0.0, 0.0], "rotation": 0.0}


def _estados(datos):
    return {criterio: estado for criterio, _v, _l, estado in R.comprobaciones(datos)}


# --- geometría --------------------------------------------------------------------

def test_la_pendiente_da_la_longitud_y_los_tramos_no_pasan_del_maximo():
    d = _datos(rise=1.2, slope=6.0)                       # 20 m en planta, itinerario accesible: tramos ≤ 9 m
    assert R.longitud_inclinada(d) == pytest.approx(20.0)
    assert R.tramos(d) == 3
    tramos = [p for p in R.disposicion(d) if p["tipo"] == "tramo"]
    assert [p["x1"] - p["x0"] for p in tramos] == pytest.approx([20 / 3] * 3)
    assert [p["z1"] for p in tramos] == pytest.approx([0.4, 0.8, 1.2])
    assert R.longitud_total(d) == pytest.approx(20 + 2 * 1.5)
    assert R.tramos(_datos(rise=1.2, slope=6.0, accessible=False)) == 2          # 15 m
    assert R.tramos(_datos(rise=1.2, slope=6.0, accessible=False, use="vehiculos")) == 1
    assert R.tramos(_datos(rise=1.2, slope=6.0, max_run=5.0)) == 4


@pytest.mark.parametrize("valores", [{}, {"mirrored": True}, {"rise": 3.0, "slope": 8, "accessible": False},
                                     {"rise": 1.2, "waist": 0.1, "start_landing": 0, "end_landing": 0},
                                     {"rise": 0.1, "waist": 0.5}])
@pytest.mark.parametrize("grados,origen", LUGARES)
def test_solido_cerrado_con_el_volumen_de_su_seccion(valores, grados, origen):
    d = {**_datos(**valores), "position": list(origen), "rotation": grados}
    caras = R.caras(d)
    assert es_estanco(caras) == (True, 0)
    assert face_volume(caras) == pytest.approx(R.volumen(d), rel=1e-9)
    assert R.volumen(d) > 0
    z = [p[2] for cara, _h in caras for p in cara]
    assert (min(z), max(z)) == pytest.approx((d["base"], d["base"] + d["rise"]))


def test_la_seccion_es_la_pisada_con_su_losa_sin_bajar_del_suelo():
    d = _datos(rise=0.5, slope=6.0, waist=0.2)
    esperado = [(0.0, 0.0), (0.2 / 0.06, 0.0), (0.5 / 0.06, 0.3), (0.5 / 0.06, 0.5)]
    assert [c for p in R.perfil(d) for c in p] == pytest.approx([c for p in esperado for c in p])
    # Volumen: la cuña entera menos lo que queda bajo la losa.
    largo = 0.5 / 0.06
    assert R.volumen(d) == pytest.approx((largo * 0.5 / 2 - (largo - 0.2 / 0.06) * 0.3 / 2) * 1.2)


def test_datos_imposibles_se_rechazan():
    for valores in ({"slope": 0}, {"slope": 150}, {"width": -1}, {"rise": 0}, {"use": "bicis"},
                    {"accessible": "si"}, {"max_run": 0.2}, {"rise": 500, "slope": 1, "max_run": 0.5}):
        with pytest.raises(ValueError):
            R.normalizar(valores)


# --- DB-SUA 1, 4.3 ------------------------------------------------------------------

@pytest.mark.parametrize("rise,slope,estado", [
    (0.25, 10.0, "CUMPLE"),     # 2,50 m: hasta el 10 %
    (0.25, 11.0, "INCUMPLE"),
    (0.40, 8.0, "CUMPLE"),      # 5 m: hasta el 8 %
    (0.50, 8.0, "INCUMPLE"),    # 6,25 m: el 6 %
    (0.50, 6.0, "CUMPLE"),
])
def test_pendiente_maxima_en_itinerario_accesible(rise, slope, estado):
    assert _estados(_datos(rise=rise, slope=slope))["Pendiente"] == estado


def test_fuera_del_itinerario_accesible():
    d = _datos(rise=1.0, slope=12.0, accessible=False, width=1.0, handrails="un_lado")
    estados = _estados(d)
    assert estados["Pendiente"] == "CUMPLE" and estados["Anchura"] == "REVISAR"
    assert "Superficie horizontal al principio" not in estados
    assert _estados({**d, "slope": 13.0})["Pendiente"] == "INCUMPLE"
    assert _estados(_datos(rise=1.0, slope=16.0, accessible=False, use="vehiculos",
                           handrails="un_lado"))["Pendiente"] == "CUMPLE"


def test_anchura_mesetas_y_superficies_horizontales_accesibles():
    estados = _estados(_datos(rise=1.2, slope=6.0, width=1.10, landing=1.40, start_landing=1.0))
    assert estados["Anchura"] == estados["Longitud de las mesetas intermedias"] == "INCUMPLE"
    assert estados["Superficie horizontal al principio"] == "INCUMPLE"
    assert estados["Superficie horizontal al final"] == "CUMPLE"


@pytest.mark.parametrize("valores,exigido", [
    ({"rise": 0.18, "slope": 6.0}, "ninguno"),
    ({"rise": 0.30, "slope": 6.0}, "ambos"),
    ({"rise": 0.30, "slope": 5.0}, "ninguno"),
    ({"rise": 0.50, "slope": 8.0, "accessible": False}, "ninguno"),
    ({"rise": 0.60, "slope": 8.0, "accessible": False}, "un_lado"),
])
def test_pasamanos_exigidos(valores, exigido):
    d = _datos(**valores)
    assert R.pasamanos_exigido(d) == exigido
    if exigido != "ninguno":
        assert _estados({**d, "handrails": "ninguno"})["Pasamanos"] == "INCUMPLE"
        assert _estados({**d, "handrails": "ambos"})["Pasamanos"] == "CUMPLE"


# --- en el dibujo ---------------------------------------------------------------------

def test_insertar_en_un_deshacer_y_se_lee_igual():
    with Sesion() as s:
        orden = RT.insertar(s.ctx, (3.0, 4.0), 30.0, {"rise": 0.45, "slope": 6.0})
        entidad, = _rampas(s)
        datos = R.leer(entidad)
        assert (datos["id"], datos["rotation"]) == (orden.datos["id"], pytest.approx(30.0))
        assert datos["position"] == pytest.approx([3.0, 4.0])
        assert entidad.dxf.layer == R.CAPA and entidad.dxf.name == R.nombre_bloque(datos)
        s.h.undo()
        assert _rampas(s) == [] and R.CAPA not in s.d.doc.layers


def test_mover_girar_reflejar_y_escalar_siguen_a_la_rampa():
    with Sesion() as s:
        entidad = RT.insertar(s.ctx, (5.0, 5.0), 0.0, {"rise": 0.4, "slope": 8.0, "handrails": "un_lado"}).entity
        s.h.execute(actions.TransformCommand("MOVE", [entidad], Matrix44.translate(2, 1, 0)))
        assert R.leer(entidad)["position"] == pytest.approx([7.0, 6.0])
        s.h.execute(actions.TransformCommand("ROTATE", [entidad], Matrix44.z_rotate(math.pi / 2)))
        assert R.leer(entidad)["rotation"] == pytest.approx(90.0)
        s.h.execute(actions.TransformCommand("SCALE", [entidad], Matrix44.scale(2, 2, 2)))
        escalada = R.leer(entidad)
        assert [escalada["width"], escalada["rise"], escalada["slope"]] == pytest.approx([2.4, 0.8, 8.0])
        s.h.execute(actions.mirror_entities([entidad], (0, 0), (1, 0)))
        espejo = next(R.leer(e) for e in _rampas(s) if R.leer(e)["mirrored"])
        assert es_estanco(R.caras(espejo)) == (True, 0) and face_volume(R.caras(espejo)) > 0


def test_editar_cambia_la_pendiente_y_conserva_la_identidad():
    with Sesion() as s:
        entidad = RT.insertar(s.ctx, (0.0, 0.0), 0.0, {"rise": 0.5, "slope": 8.0}).entity
        identidad = R.leer(entidad)["id"]
        s.aplicar(RT.EditarRampa(entidad, {"slope": 6.0, "name": "Acceso"}))
        datos = R.leer(entidad)
        assert (datos["id"], datos["slope"], datos["name"]) == (identidad, 6.0, "Acceso")
        assert entidad.dxf.name == R.nombre_bloque(datos)
        s.h.undo()
        assert R.leer(entidad)["slope"] == 8.0


def test_por_linea_de_ordenes():
    with Sesion() as s:
        s.ctx.prompt = s.avisos.append
        s.ctx.finish = lambda: None
        herramienta = RT.RampaTexto(s.ctx)
        herramienta.start()
        assert herramienta.on_option("PE")
        herramienta.on_option("6")
        assert herramienta.on_option("d")
        herramienta.on_option("0,3")
        herramienta.on_point((1.0, 1.0))
        herramienta.on_point((1.0, 5.0))
        datos = R.leer(_rampas(s)[0])
        assert [datos["slope"], datos["rise"], datos["rotation"]] == pytest.approx([6.0, 0.3, 90.0])


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_contrato_ifcramp_con_solido_cerrado(grados, origen):
    with Sesion() as s:
        RT.insertar(s.ctx, origen, grados, {"rise": 1.2, "slope": 6.0, "accessible": True,
                                          "railing_type": "barandilla", "kerb": "ambos"})
        contrato = s.contrato()
        el = next(x for x in contrato["elements"] if x["ifc_class"] == "IfcRamp")
        assert el["enums"]["PredefinedType"] == "USERDEFINED"                  # 3 tramos
        assert el["attributes"]["ObjectType"] == "Recta, 3 tramos con mesetas"
        assert el["psets"]["Pset_RampCommon"] == {"RequiredSlope": pytest.approx(math.atan(0.06)),
                                                  "HandicapAccessible": True}
        assert el["psets"]["ARQ_Rampa"]["Tramos"] == 3 and el["psets"]["ARQ_Rampa"]["DBSUA"] == "CUMPLE"
        assert el["quantities"]["Length"] == pytest.approx(23.0)
        assert es_estanco(el["faces"]) == (True, 0)
        assert el["volume"] == pytest.approx(face_volume([(c["outer"], c["holes"]) for c in el["faces"]]))


def test_dos_tramos_son_two_straight_run_ramp():
    assert R.tipo_ifc(_datos(rise=0.8, slope=6.0)) == "TWO_STRAIGHT_RUN_RAMP"
    assert R.tipo_ifc(_datos(rise=0.5, slope=6.0)) == "STRAIGHT_RUN_RAMP"


def test_cumplimiento_cte_incluye_las_rampas():
    with Sesion() as s:
        RT.insertar(s.ctx, (0.0, 0.0), 0.0, {"rise": 0.5, "slope": 8.0})
        fila = cumplimiento.rampas(s.d.doc)
        assert fila["estado"] == "INCUMPLE" and "pendiente" in fila["detalle"][0]["texto"]


def test_interferencia_de_un_pilar_sobre_la_rampa():
    assert interferencias.NOMBRES["rampa"] == "Rampa"
    assert frozenset(("pilar", "rampa")) in interferencias.PARES


def test_la_extension_de_ingetrazo_la_admite():
    from tests.test_c1_d2 import bridge

    with Sesion() as s:
        RT.insertar(s.ctx, (0.0, 0.0), 0.0, {"rise": 0.5, "slope": 6.0})
        contrato = s.contrato()
    bridge().validate_contract(contrato)


def test_ifc_directo_valido_con_su_tipo(tmp_path):
    pytest.importorskip("ifcopenshell")
    from tests.test_v14934_ifc_directo import _geometria, _modelo

    with Sesion() as s:
        RT.insertar(s.ctx, (702345.0, 4301234.0), 33.0, {"rise": 0.5, "slope": 6.0})
        contrato, modelo, _avisos = _modelo(s, tmp_path / "rampa.ifc")
        _geometria(contrato, modelo)
    rampa, = modelo.by_type("IfcRamp")
    assert rampa.PredefinedType == "STRAIGHT_RUN_RAMP"
    from ifcopenshell.util.element import get_psets
    assert get_psets(rampa)["Pset_RampCommon"]["HandicapAccessible"] is True


def test_ficha_lee_y_no_deja_aceptar_lo_imposible():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QDialogButtonBox

    QApplication.instance() or QApplication([])
    with Sesion() as s:
        ficha, leer = RT.formulario(s.ctx, {"rise": 0.5, "slope": 6.0})
        controles = ficha._arq
        assert leer()["slope"] == 6.0 and "DB-SUA 1, 4.3" in controles["aviso"].text()
        controles["slope"].setValue(0.0)
        assert "pendiente" in controles["aviso"].text().lower()
        assert not ficha.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).isEnabled()
        ficha.deleteLater()
