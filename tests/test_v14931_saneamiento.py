# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: aguas residuales del DB-HS 5: tablas, distancias, bajantes, ventilación y colector (v1.49.31).
import pytest

from arquitectura_ingecad import bajante_tools as BT
from arquitectura_ingecad import saneamiento_cte as S
from arquitectura_ingecad import saneamiento_hs5 as HS
from arquitectura_ingecad.pluviales_hs5 import CapacidadFueraDeTabla
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14931 import APARATOS, COMPLETOS, bajante, declarar, filas, mueble, torre
from tests.test_v14927_unidades import LUGARES

BANO = [a for a in APARATOS if a[0] in ("inodoro", "lavabo", "ducha")]


def _textos(f):
    return " | ".join(d["texto"] for d in f["detalle"])


# --- Tablas ------------------------------------------------------------------

@pytest.mark.parametrize("tipos,publico,flux,ud", [
    ([HS.LAVABO], False, False, 1), ([HS.LAVABO], True, False, 2), ([HS.INODORO], False, False, 4),
    ([HS.INODORO], True, True, 10), ([HS.FREGADERO, HS.LAVAVAJILLAS], False, False, 6), ([HS.LAVADERO], True, False, 3),
    ([HS.LAVABO, HS.INODORO, HS.DUCHA], False, False, 6), ([HS.LAVABO, HS.INODORO, HS.DUCHA], False, True, 8),
    ([HS.LAVABO, HS.INODORO, HS.BANERA, HS.BIDE], False, False, 7), ([HS.LAVABO, HS.INODORO, HS.BANERA, HS.BIDE], False, True, 8),
    ([HS.LAVABO, HS.INODORO, HS.DUCHA], True, False, 10),          # en uso público no hay cuarto completo: 2 + 5 + 3
    ([HS.LAVABO, HS.LAVABO, HS.INODORO, HS.DUCHA], False, False, 8),          # dos lavabos: la suma
    ([HS.LAVABO, HS.INODORO, HS.DUCHA, HS.BANERA], False, False, 10)])
def test_unidades_de_la_tabla_4_1(tipos, publico, flux, ud):
    assert HS.unidades(tipos, publico, flux) == ud


@pytest.mark.parametrize("ud,pendiente,diametro", [
    (1, 2, 32), (2, 2, 40), (3, 2, 50), (6, 2, 50), (7, 2, 63), (21, 2, 75), (22, 2, 90), (60, 2, 90), (61, 2, 110),
    (8, 4, 50), (6, 3.9, 50), (7, 3.9, 63), (47, 1, 90), (48, 1, 110), (1150, 2, 200)])
def test_ramales_de_la_tabla_4_3(ud, pendiente, diametro):
    assert HS.ramal(ud, pendiente) == diametro


def test_ramal_no_menor_que_la_derivacion_y_fuera_de_tabla():
    assert HS.ramal(4, 2, 100) == 110                              # no hay ramal de 100 en la tabla 4.3
    assert HS.ramal(4, 2, 50) == 50
    with pytest.raises(CapacidadFueraDeTabla):
        HS.ramal(1151, 2)
    with pytest.raises(ValueError, match="1 %"):
        HS.ramal(4, 0.9)


@pytest.mark.parametrize("ud,por_ramal,plantas,diametro", [
    (10, 6, 3, 50), (11, 6, 3, 63), (10, 7, 3, 63), (25, 6, 4, 50), (26, 6, 4, 63), (135, 70, 3, 90), (136, 70, 3, 110),
    (135, 71, 3, 110), (280, 53, 4, 90), (280, 54, 4, 110), (360, 181, 3, 110), (740, 134, 4, 110), (741, 134, 4, 125),
    (9240, 1650, 4, 315)])
def test_bajantes_de_la_tabla_4_4(ud, por_ramal, plantas, diametro):
    assert HS.bajante(ud, por_ramal, plantas) == diametro


def test_bajante_no_menor_que_sus_ramales_y_fuera_de_tabla():
    assert HS.bajante(6, 6, 1, 110) == 110
    with pytest.raises(CapacidadFueraDeTabla):
        HS.bajante(9241, 1, 4)


@pytest.mark.parametrize("ud,pendiente,diametro", [
    (20, 2, 50), (21, 2, 63), (96, 1, 90), (97, 1, 110), (321, 2, 110), (322, 2, 125), (382, 4, 110), (12000, 4, 350)])
def test_colectores_de_la_tabla_4_5(ud, pendiente, diametro):
    assert HS.colector(ud, pendiente) == diametro


def test_colector_mixto():
    assert HS.superficie_equivalente(250) == 90
    assert HS.superficie_equivalente(251) == pytest.approx(90.36)
    assert HS.colector_pluvial(88, 100, 2, 36) == 90               # 88 + 90 = 178 m², justo
    assert HS.colector_pluvial(88.1, 100, 2, 36) == 110
    assert HS.colector_pluvial(88, 110, 2, 36) == 110              # la intensidad corrige las dos superficies
    assert HS.colector_pluvial(10, 100, 2, 36, 160) == 160
    with pytest.raises(CapacidadFueraDeTabla):
        HS.colector_pluvial(4589, 100, 2, 1)


@pytest.mark.parametrize("bajante_,ud,longitud,columna", [
    (110, 180, 15, 63), (110, 180, 15.1, 65), (110, 181, 10, 63), (110, 181, 11, 65), (110, 740, 220, 100),
    (90, 65, 14, 50), (90, 66, 13, 63), (125, 300, 6, 63), (40, 8, 15, 32), (315, 9046, 10, 200)])
def test_columna_de_ventilacion_de_la_tabla_4_10(bajante_, ud, longitud, columna):
    assert HS.columna_de_ventilacion(bajante_, ud, longitud) == columna


def test_ventilacion_en_cada_planta_y_fuera_de_tabla():
    assert HS.columna_de_ventilacion(110, 9999, 999, True) == 63
    with pytest.raises(CapacidadFueraDeTabla):
        HS.columna_de_ventilacion(110, 741, 5)
    with pytest.raises(CapacidadFueraDeTabla):
        HS.columna_de_ventilacion(110, 740, 221)


@pytest.mark.parametrize("plantas,sobre,largo,tipo", [
    (6, False, False, "primaria"), (7, False, False, "secundaria"), (7, True, False, "primaria"), (10, True, False, "primaria"),
    (11, True, False, "secundaria"), (14, False, False, "secundaria"), (15, True, False, "terciaria"), (2, False, True, "terciaria")])
def test_ventilacion_necesaria(plantas, sobre, largo, tipo):
    assert HS.ventilacion_necesaria(plantas, sobre, largo) == tipo


def test_una_recta_solo_vale_si_tambien_vale_en_escuadra():
    assert [HS.seguro(v, 4.0) for v in (2.8, 2.9, 4.0, 4.1)] == ["CUMPLE", "REVISAR", "REVISAR", "INCUMPLE"]


# --- Modelo ------------------------------------------------------------------

@pytest.mark.parametrize("grados,origen", LUGARES)
def test_torre_completa_en_cualquier_posicion(grados, origen):
    with Sesion() as s:
        e = torre(s, 3, grados, origen)
        bajante(s, e["q"]((5.3, 3.7)))
        declarar(s, **COMPLETOS)
        f = filas(s)
        assert {k: v["estado"] for k, v in f.items()} == dict.fromkeys(("desagues", "bajantes", "ventilacion", "colector"), "CUMPLE")
        assert "3 plantas, 36 UD, hasta 12 por planta" in _textos(f["bajantes"])
        assert "ramal de 110 mm" in _textos(f["desagues"]) and "ramal de 50 mm" in _textos(f["desagues"])


def test_sin_aparatos_sin_bajantes_y_sin_declarar_no_cumple():
    with Sesion() as s:
        torre(s, 1, aparatos=())
        f = filas(s)
        assert {v["estado"] for v in f.values()} == {"PENDIENTE"}
        assert "Baño (0A), cota 0,00 m: sin aparatos dibujados" in _textos(f["desagues"])
    with Sesion() as s:
        torre(s, 1)
        f = filas(s)
        assert {v["estado"] for v in f.values()} == {"PENDIENTE"} and "BAJANTEARQ" in _textos(f["bajantes"])
    with Sesion() as s:
        for a, b in (((0, 0), (4, 0)), ((4, 0), (4, 4)), ((4, 4), (0, 4)), ((0, 4), (0, 0))):
            s.muro(a, b)
        s.recinto((2, 2), "Dormitorio")
        f = filas(s)
        assert [(k, v["estado"]) for k, v in f.items()] == [("desagues", "NO APLICA")]


def test_los_aparatos_que_faltan_dejan_la_bajante_pendiente():
    with Sesion() as s:
        e = torre(s, 1, aparatos=BANO)                                        # la cocina está vacía
        bajante(s, e["q"]((5.3, 3.7)))
        declarar(s, **COMPLETOS)
        assert {k: v["estado"] for k, v in filas(s).items()} == {
            "desagues": "PENDIENTE", "bajantes": "PENDIENTE", "ventilacion": "CUMPLE", "colector": "PENDIENTE"}


@pytest.mark.parametrize("tipo,estado", [("vivienda", "6 UD"), ("otro", "10 UD")])
def test_uso_privado_solo_en_vivienda(tipo, estado):
    with Sesion() as s:
        torre(s, 1, aparatos=BANO, tipo=tipo)
        assert f"Baño (0A), cota 0,00 m: {estado}" in _textos(filas(s)["desagues"])


def test_cuentan_los_aparatos_de_solo_planta_y_no_los_que_se_demuelen():
    from arquitectura_ingecad.architectural import _xdata, metadata

    with Sesion() as s:
        torre(s, 1, aparatos=BANO[:1])
        extra = mueble(s, "lavabo", (6.6, 3.5), solo_2d=True)
        assert "Baño (0A), cota 0,00 m: 5 UD" in _textos(filas(s)["desagues"])
        _xdata(s.d.doc.modelspace(), extra, {**metadata(extra), "fase": "demoler"})
        assert "Baño (0A), cota 0,00 m: 4 UD" in _textos(filas(s)["desagues"])


def test_inodoro_lejos_de_la_bajante():
    with Sesion() as s:
        e = torre(s, 1)
        bajante(s, e["q"]((6.8, 2.2)))
        declarar(s, **COMPLETOS)
        f = filas(s)["desagues"]
        assert f["estado"] == "REVISAR" and "el manguetón no puede pasar de 1,00 m" in _textos(f)


def test_distancia_de_4_metros_al_fregadero():
    with Sesion() as s:
        e = torre(s, 1, aparatos=(("fregadero", (0.7, 3.0)), *BANO))
        bajante(s, e["q"]((5.3, 3.7)))
        declarar(s, **COMPLETOS)
        f = filas(s)["desagues"]
        assert f["estado"] == "INCUMPLE" and "fregadero a 4,65 m (máximo 4,00)" in _textos(f)


@pytest.mark.parametrize("sifones,estado", [("", "PENDIENTE"), ("individual", "CUMPLE"), ("bote", "REVISAR")])
def test_bote_sifonico_o_sifones_individuales(sifones, estado):
    with Sesion() as s:
        e = torre(s, 1)
        bajante(s, e["q"]((5.3, 3.7)))
        declarar(s, **{**COMPLETOS, "sifones": sifones})
        assert filas(s)["desagues"]["estado"] == estado


@pytest.mark.parametrize("diametro,estado", [(90, "INCUMPLE"), (110, "CUMPLE"), (125, "CUMPLE")])
def test_diametro_de_la_bajante(diametro, estado):
    with Sesion() as s:
        e = torre(s, 1)
        bajante(s, e["q"]((5.3, 3.7)), diameter=diametro)
        declarar(s, **COMPLETOS)
        assert filas(s)["bajantes"]["estado"] == estado


def test_ramales_que_se_unen_en_la_planta():
    def cuarto(ud, ramal):
        return {"ud": ud, "ramal": ramal, "recinto": {"base": 0.0}}
    # 40 + 40 UD: por separado caben en 90 mm (70 por ramal); juntas, 80, piden 110.
    assert S._necesario({"cuartos": [cuarto(40, 90), cuarto(40, 90)]}, 1) == (110, 90, 80, 80)


def test_cada_cuarto_va_a_la_bajante_mas_cercana_de_su_planta():
    with Sesion() as s:
        e = torre(s, 2)
        bajante(s, e["q"]((5.3, 3.7)))
        bajante(s, e["q"]((3.4, 3.8)), name="B2", rise=3.0, diameter=50)      # solo la planta baja
        declarar(s, **COMPLETOS)
        texto = _textos(filas(s)["bajantes"])
        assert "B1: 2 plantas, 18 UD, hasta 12 por planta" in texto and "B2: 1 planta, 6 UD" in texto


def test_prolongacion_sobre_la_cubierta():
    for valores, estado in (({"extension": 1.30}, "CUMPLE"), ({"extension": 1.29}, "INCUMPLE"),
                            ({"extension": 1.99, "walkable": True}, "INCUMPLE"), ({"extension": 2.0, "walkable": True}, "CUMPLE"),
                            ({"ventilation": "aireacion"}, "REVISAR")):
        with Sesion() as s:
            e = torre(s, 1)
            bajante(s, e["q"]((5.3, 3.7)), **valores)
            assert filas(s)["ventilacion"]["estado"] == estado, valores


def test_ventilacion_segun_las_plantas():
    b = {"datos": {"name": "B1", "position": (0, 0), "diameter": 110, "base": 0.0, "rise": 21.0, "extension": 1.3,
                   "walkable": False, "ventilation": "primaria"}, "cuartos": [
                       {"ud": 6, "ramal": 110, "recinto": {"base": 0.0}, "aparatos": []}]}
    cotas = [3.0 * n for n in range(7)]
    estado, texto = S._ventilacion(b, {"plantas": 7}, cotas)
    assert estado == "INCUMPLE" and "necesita ventilación secundaria (7 plantas)" in texto
    b["datos"]["ventilation"] = "secundaria"
    estado, texto = S._ventilacion(b, {"plantas": 7}, cotas)
    assert estado == "CUMPLE" and "columna de 65 mm o más, unida en plantas alternas" in texto
    b["datos"].update(ventilation="primaria", diameter=125)                  # sobredimensionada
    assert S._ventilacion(b, {"plantas": 7}, cotas)[0] == "CUMPLE"
    b["datos"]["ventilation"] = "terciaria"
    assert "columna de 75 mm o más, unida en cada planta" in S._ventilacion(b, {"plantas": 15}, cotas)[1]


@pytest.mark.parametrize("cambio,estado,texto", [
    ({"pendiente": 1.9}, "INCUMPLE", "mínimo 2 %"), ({"pendiente": 1.0, "colocacion": "colgado"}, "CUMPLE", "mínimo 1 %"),
    ({"pendiente": 0.5, "colocacion": "colgado"}, "INCUMPLE", "mínimo 1 %"), ({"colector": "90"}, "INCUMPLE", "necesita 110 mm y tiene 90"),
    ({"colector": "110"}, "CUMPLE", "necesita 110 mm y tiene 110"), ({"colector": ""}, "PENDIENTE", "diámetro del colector"),
    ({"bajo_acometida": "si"}, "PENDIENTE", "número de bombas"), ({"bajo_acometida": "si", "bombas": 1}, "INCUMPLE", "1 bomba"),
    ({"bajo_acometida": "si", "bombas": 2}, "CUMPLE", "2 bombas"), ({"evacuacion": "mixto"}, "PENDIENTE", "ninguna cubierta")])
def test_colector_general(cambio, estado, texto):
    with Sesion() as s:
        e = torre(s, 1)
        bajante(s, e["q"]((5.3, 3.7)))
        declarar(s, **{**COMPLETOS, **cambio})
        f = filas(s)["colector"]
        assert f["estado"] == estado and texto in _textos(f)


def test_colector_mixto_con_las_cubiertas(monkeypatch):
    with Sesion() as s:
        e = torre(s, 1)
        bajante(s, e["q"]((5.3, 3.7)))
        declarar(s, **{**COMPLETOS, "evacuacion": "mixto", "colector": "110"})
        monkeypatch.setattr(S, "_pluviales", lambda _d: (36.0, 90.0, []))
        f = filas(s)["colector"]
        # 40 m² de cubierta y 90 equivalentes, a 90 mm/h: 117 m²
        assert f["estado"] == "CUMPLE" and "con 36 m² de cubiertas corregidos y 90 mm/h: necesita 110 mm" in _textos(f)


def test_los_datos_invalidos_se_rechazan():
    with Sesion() as s:
        for cambio in ({"colector": "100"}, {"bombas": 1.5}, {"evacuacion": "otra"}):
            with pytest.raises(ValueError):
                declarar(s, **cambio)


def test_altura_y_nombre_propuestos():
    with Sesion() as s:
        e = torre(s, 2)
        assert BT.altura_por_defecto(s.d.doc, 0.0) == pytest.approx(5.7)
        assert BT.siguiente_nombre(s.d.doc) == "B1"
        bajante(s, e["q"]((5.3, 3.7)))
        assert BT.siguiente_nombre(s.d.doc) == "B2"


def _cubierta(s, pluviales):
    from arquitectura_ingecad import cubiertas, cubiertas_cad
    from arquitectura_ingecad import levels as L
    from arquitectura_ingecad.cubiertas_pluviales import configuracion

    nivel = max(L.load(s.d.doc)["levels"], key=lambda n: n["elevation"])["id"]
    fuente = cubiertas.crear_fuente([(-.15, -.15), (8.15, -.15), (8.15, 4.15), (-.15, 4.15)], nivel_id=nivel, desfase=2.7, pendiente=0.4)
    if pluviales:
        fuente["drainage"] = {**configuracion(), "intensity": 90.0}
    s.aplicar(cubiertas_cad.crear(fuente), kind="roof")


def test_una_cubierta_sin_red_de_pluviales_no_cumple():
    from arquitectura_ingecad import cumplimiento

    for pluviales, estado in ((False, "PENDIENTE"), (True, "CUMPLE")):
        with Sesion() as s:
            torre(s, 1)
            _cubierta(s, pluviales)
            declarar(s, **{**COMPLETOS, "evacuacion": "mixto"})
            assert cumplimiento.pluviales(s.d.doc)["estado"] == estado
            texto = _textos(filas(s)["colector"])
            assert ("sin red de pluviales" in texto) is not pluviales
            # 8,30 × 4,30 m en proyección, corregidos a 90 mm/h
            assert ("con 32 m² de cubiertas corregidos y 90 mm/h: necesita 90 mm y tiene 125" in texto) is pluviales
