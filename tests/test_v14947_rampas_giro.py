# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: rampas en L, en U y curvas, y pasamanos en 3D (v1.49.47).
import math

import pytest
from core import actions
from ezdxf.math import Matrix44

from arquitectura_ingecad import rampa_tools as RT
from arquitectura_ingecad import rampas as R
from arquitectura_ingecad import rampas_pasamanos as RP
from arquitectura_ingecad import rampas_trazado as T
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.geom.solids import face_volume
from arquitectura_ingecad.geom.soldadura import es_estanco
from tests.escenario_auditoria4 import Sesion
from tests.test_v14927_unidades import LUGARES

TIPOS = [("l", {}), ("l", {"landing": 1.20}), ("u", {"gap": 0.30}), ("u", {"gap": 0.0, "waist": 0.40}),
         ("curva", {"radius": 5.0}), ("curva", {"radius": 9.0, "waist": 0.10, "rise": 1.5})]


def _datos(tipo, **valores):
    return {**R.normalizar({"ramp_type": tipo, "rise": 0.9, **valores}), "position": [0.0, 0.0], "rotation": 0.0}


def _estados(datos):
    return {criterio: estado for criterio, _v, _l, estado in R.comprobaciones(datos)}


@pytest.mark.parametrize("tipo,valores", TIPOS)
@pytest.mark.parametrize("grados,origen", LUGARES)
@pytest.mark.parametrize("espejo", [False, True])
def test_un_solo_solido_cerrado_de_cota_a_cota(tipo, valores, grados, origen, espejo):
    d = {**_datos(tipo, **valores), "position": list(origen), "rotation": grados, "mirrored": espejo}
    caras = R.caras(d)
    assert es_estanco(caras) == (True, 0)
    assert face_volume(caras) > 0
    z = [p[2] for cara, _h in caras for p in cara]
    assert (min(z), max(z)) == pytest.approx((d["base"], d["base"] + d["rise"]))
    for lado in RP.puestos(d):
        tubos, largo = RP.solidos(d, lado)
        assert es_estanco(tubos) == (True, 0) and face_volume(tubos) > 0 and largo > 0


def test_en_l_y_en_u_cada_brazo_lleva_la_mitad():
    d = _datos("l", rise=0.9, slope=6.0)                    # 15 m: dos brazos de 7,5 m
    f = T.disposicion(d)
    tramos = [p for p in f["piezas"] if p["tipo"] == "tramo"]
    assert [p["largo"] for p in tramos] == pytest.approx([7.5, 7.5])
    assert [p["d"] for p in tramos] == [(1.0, 0.0), (0.0, 1.0)]
    assert R.tramos(d) == 2 and R.tipo_ifc(d) == "QUARTER_TURN_RAMP"
    largo = _datos("u", rise=1.5, slope=6.0)                # 25 m: dos tramos por brazo
    assert R.tramos(largo) == 4 and R.tipo_ifc(largo) == "USERDEFINED"
    u = T.disposicion(_datos("u", gap=0.3))
    segundo = [p for p in u["piezas"] if p["tipo"] == "tramo"][1]
    assert segundo["d"] == (-1.0, 0.0) and segundo["o"][1] == pytest.approx(1.2 + 0.3)


def test_la_pisada_sube_sin_saltos_y_las_mesetas_son_horizontales():
    for tipo, valores in TIPOS:
        d = _datos(tipo, **valores)
        for lado, borde in T.disposicion(d)["bordes"].items():
            cotas = [p[2] for p in borde]
            assert cotas[0] == 0.0 and cotas[-1] == pytest.approx(d["rise"]), (tipo, lado)
            assert all(b >= a - 1e-12 for a, b in zip(cotas, cotas[1:])), (tipo, lado)


def test_curva_comprueba_el_borde_interior_y_el_radio():
    d = _datos("curva", radius=5.0, slope=6.0)
    assert R.pendiente_desfavorable(d) == pytest.approx(6.0 * 5.0 / 4.4)
    estados = _estados(d)
    assert estados["Pendiente en el borde interior"] == "INCUMPLE"
    assert estados["Radio de curvatura"] == "INCUMPLE"
    amplia = _estados(_datos("curva", radius=30.0, slope=5.0))
    assert amplia["Pendiente en el borde interior"] == amplia["Radio de curvatura"] == "CUMPLE"
    assert "Radio de curvatura" not in _estados(_datos("curva", radius=5.0, accessible=False))


def test_meseta_de_giro():
    assert _estados(_datos("l", landing=1.50))["Meseta de cambio de dirección"] == "CUMPLE"
    assert _estados(_datos("l", landing=1.20))["Meseta de cambio de dirección"] == "INCUMPLE"   # giro de 1,50
    assert _estados(_datos("u", landing=1.20, accessible=False, width=1.2,
                           handrails="ninguno"))["Meseta de cambio de dirección"] == "CUMPLE"


def test_una_curva_de_una_vuelta_o_un_radio_imposible_se_rechazan():
    with pytest.raises(ValueError, match="vuelta"):
        R.normalizar({"ramp_type": "curva", "rise": 3.0, "slope": 6.0, "radius": 3.0})
    with pytest.raises(ValueError, match="radio"):
        R.normalizar({"ramp_type": "curva", "radius": 0.65, "width": 1.2})


# --- pasamanos ----------------------------------------------------------------------

def test_pasamanos_a_su_altura_sobre_la_pisada_y_prolongados():
    d = _datos("recta", rise=0.5, slope=6.0, handrails="ambos", accessible=True)
    puntos = RP.recorrido(d, "izquierdo", d["handrail_height"])
    assert puntos[0] == pytest.approx((-0.30, 0.6 - RP.RETRANQUEO, 0.95))
    assert puntos[-1][0] == pytest.approx(0.5 / 0.06 + 0.30) and puntos[-1][2] == pytest.approx(0.5 + 0.95)
    assert RP.alturas(d) == [0.95, 0.70]
    assert RP.alturas({**d, "accessible": False}) == [0.95]
    assert RP.puestos({**d, "handrails": "un_lado"}) == ["izquierdo"]


def test_en_u_el_pasamanos_interior_rodea_el_ojo():
    d = _datos("u", gap=0.30, handrails="ambos")
    interior = RP.recorrido(d, "izquierdo", 0.95)
    xe = 7.5
    # Pasa por la meseta a la altura de la meseta más el pasamanos, metido en ella.
    en_meseta = [p for p in interior if abs(p[2] - (0.45 + 0.95)) < 1e-9]
    assert en_meseta and all(p[0] == pytest.approx(xe + RP.RETRANQUEO) for p in en_meseta)


def test_altura_y_prolongacion_del_pasamanos_se_comprueban():
    estados = _estados(_datos("recta", handrail_height=1.15, handrail_extend=0.20))
    assert estados["Altura del pasamanos"] == estados["Prolongación del pasamanos"] == "INCUMPLE"
    with pytest.raises(ValueError):
        R.normalizar({"handrail_height": 0.3})


# --- en el dibujo y en el contrato -------------------------------------------------------

def _rampas(s):
    return [e for e in s.d.doc.modelspace() if (metadata(e) or {}).get("kind") == "ramp"]


@pytest.mark.parametrize("tipo,valores", TIPOS[::2])
def test_contrato_con_la_rampa_y_sus_pasamanos(tipo, valores):
    from tests.test_c1_d2 import bridge

    with Sesion() as s:
        RT.insertar(s.ctx, (2.0, 3.0), 25.0, {"ramp_type": tipo, "rise": 0.9, **valores})
        contrato = s.contrato()
    rampa = next(e for e in contrato["elements"] if e["ifc_class"] == "IfcRamp")
    pasamanos = [e for e in contrato["elements"] if e.get("host") == rampa["id"]]
    assert {p["ifc_class"] for p in pasamanos} == {"IfcRailing"} and len(pasamanos) == 2
    assert es_estanco(rampa["faces"]) == (True, 0)
    assert rampa["enums"]["PredefinedType"] == {"l": "QUARTER_TURN_RAMP", "u": "HALF_TURN_RAMP",
                                                "curva": "SPIRAL_RAMP"}[tipo]
    assert rampa["volume"] == pytest.approx(face_volume([(c["outer"], c["holes"]) for c in rampa["faces"]]))
    bridge().validate_contract(contrato)


def test_editar_cambia_el_tipo_y_conserva_la_identidad():
    with Sesion() as s:
        entidad = RT.insertar(s.ctx, (0.0, 0.0), 0.0, {"rise": 0.6}).entity
        identidad = R.leer(entidad)["id"]
        s.aplicar(RT.EditarRampa(entidad, {"ramp_type": "u", "gap": 0.2}))
        datos = R.leer(entidad)
        assert (datos["id"], datos["ramp_type"]) == (identidad, "u")
        assert entidad.dxf.name == R.nombre_bloque(datos)
        s.h.undo()
        assert R.leer(entidad)["ramp_type"] == "recta"


def test_escalar_conserva_la_forma_de_la_curva():
    with Sesion() as s:
        entidad = RT.insertar(s.ctx, (5.0, 5.0), 0.0, {"ramp_type": "curva", "radius": 6.0, "rise": 0.4}).entity
        s.h.execute(actions.TransformCommand("SCALE", [entidad], Matrix44.scale(2, 2, 2)))
        d = R.leer(entidad)
        # La altura y la prolongación del pasamanos son medidas de uso: no se escalan, como en la escalera.
        assert [d["radius"], d["handrail_height"], d["handrail_extend"]] == pytest.approx([12.0, 0.95, 0.30])


def test_por_linea_de_ordenes_en_u():
    with Sesion() as s:
        s.ctx.prompt = s.avisos.append
        s.ctx.finish = lambda: None
        herramienta = RT.RampaTexto(s.ctx)
        herramienta.start()
        assert herramienta.on_option("TI")
        herramienta.on_option("u")
        herramienta.on_option("0,25")            # el ojo: solo se pregunta en una U
        herramienta.on_point((0.0, 0.0))
        herramienta.on_point((1.0, 0.0))
        datos = R.leer(_rampas(s)[0])
        assert (datos["ramp_type"], datos["gap"]) == ("u", 0.25)


def test_ifc_directo_con_rampa_en_l_y_pasamanos(tmp_path):
    pytest.importorskip("ifcopenshell")
    from tests.test_v14934_ifc_directo import _geometria, _modelo

    with Sesion() as s:
        RT.insertar(s.ctx, (702345.0, 4301234.0), 33.0, {"ramp_type": "l", "rise": 0.9})
        contrato, modelo, _avisos = _modelo(s, tmp_path / "rampa_l.ifc")
        _geometria(contrato, modelo)
    rampa, = modelo.by_type("IfcRamp")
    assert rampa.PredefinedType == "QUARTER_TURN_RAMP"
    assert len(modelo.by_type("IfcRailing")) == 2
    assert math.isclose(sum(1 for _ in modelo.by_type("IfcRamp")), 1)
