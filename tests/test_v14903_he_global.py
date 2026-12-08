# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: HEGLOBAL — ψ del atlas DA DB-HE/3, K y qsol,jul medidos por la cara interior de los recintos (1.49.03).
import copy
import json
import uuid

import pytest

from arquitectura_ingecad import architectural as arq
from arquitectura_ingecad import he_global as G
from arquitectura_ingecad import parameters_arq as P
from arquitectura_ingecad import puentes_termicos as T
from tests.test_v14901_alzado_esquinas import planta
from tests.test_v14902_datos_partida import _con_recintos

CAPAS = [[0.115, "Ladrillo"], [0.06, "XPS"], [0.115, "Ladrillo"]]
# Rsi 0,13 + 0,23/0,5 + 0,06/0,034 + Rse 0,04
U_MURO = 1 / (0.13 + 0.23 / 0.5 + 0.06 / 0.034 + 0.04)


@pytest.fixture(autouse=True)
def biblioteca(tmp_path, monkeypatch):
    ruta = tmp_path / "bib.json"
    material = {"grupo": "", "tipo": "PROPERTIES", "densidad": 1000, "calor_especifico": 1000}
    ruta.write_text(json.dumps({
        "formato": "arquitectura-biblioteca-termica", "version": 1, "origen": {},
        "materiales": {"Ladrillo": {**material, "conductividad": 0.5, "difusion_vapor": 10},
                       "XPS": {**material, "conductividad": 0.034, "difusion_vapor": 100}},
        "composiciones": {}, "vidrios": {}, "marcos": {}, "huecos": {}, "avisos": []}))
    monkeypatch.setenv("ARQ_BIBLIOTECA_TERMICA", str(ruta))


def _muros(doc, cambios=None):
    msp = doc.modelspace()
    for e in list(msp):
        m = arq.metadata(e) or {}
        if m.get("kind") == "wall":
            m.update({"thickness": 0.29, "wall_category": "fachada", "layers": CAPAS,
                      **(cambios or {}).get(m["id"], {})})
            arq._xdata(msp, e, m)


def _general(doc, **he):
    valores = P.load_defaults(doc)
    valores["general"].update(zona_cte="C", severidad_verano=4, emplazamiento={
        "provincia": "Badajoz", "municipio": "", "altitud": 200, "origen_zona": "manual"})
    valores["general"]["he_global"].update(he)
    P._store(doc, P.validate_defaults(valores))
    return P.general_options(doc)


def _ventana(doc, muro):
    msp = doc.modelspace()
    registro = {"kind": "opening", "schema": 3, "id": uuid.uuid4().hex, "wall_id": muro, "type": "window",
                "offset": 2.0, "width": 1.2, "height": 1.2, "sill": 1.0, "side": 1, "face": "interior",
                "frame_depth": 0.05, "he_envolvente": "si", "he_uh": 2.2, "he_clase_aire": 3,
                "he_g_vidrio": 0.6, "he_obstaculo": "sin_obstaculos"}
    arq._xdata(msp, msp.add_lwpolyline([(2, 0), (3.2, 0)], dxfattribs={"layer": "ARQ-HUECOS"}), registro)


def _longitudes(medicion):
    total = {}
    for e in medicion["encuentros"]:
        total[e["familia"]] = total.get(e["familia"], 0.0) + e["longitud"]
    return total


def test_atlas_interpola_y_supone_el_grupo_desfavorable():
    assert T.psi("jamba", 2, 0.44, 4.0) == (pytest.approx(0.42), False)
    # Frente de forjado sin continuidad, 30 cm, U del muro 0,5: entre 0,97 (0,73) y 0,91 (0,44).
    assert T.psi("frente_forjado", 2, 0.5, 0.30)[0] == pytest.approx(0.97 + (0.91 - 0.97) * 0.23 / 0.29)
    assert T.psi("esquina_entrante", 1, 0.24) == (pytest.approx(-0.07), False)
    assert T.psi("pilar", 2, 0.20, 0.40) == (pytest.approx(1.32), True)      # fuera: extremo y aviso
    assert T.desfavorable("solera") == 2 and T.desfavorable("jamba") == 3
    with pytest.raises(ValueError):
        T.psi("dintel", 4, 0.4, 2.2)
    with pytest.raises(ValueError):
        T.psi("dintel", 1, 0.4, None)


def test_limites_y_hsol():
    assert G.k_lim("C", 0.8, "residencial privado") == pytest.approx(0.53)
    assert G.k_lim("C", 2.5, "residencial privado") == pytest.approx((0.53 + 0.72) / 2)
    assert G.k_lim("E", 9, "otros usos", "cambio_uso_reforma") == pytest.approx(0.59)
    assert G.hsol_jul({"zona_cte": "C", "severidad_verano": 4,
                       "emplazamiento": {"provincia": "Badajoz"}}, "S") == pytest.approx(94.84)
    canarias = {"zona_cte": "alfa", "severidad_verano": 3, "emplazamiento": {"provincia": "Palmas, Las"}}
    assert G.hsol_jul(canarias, "S") == pytest.approx(56.3)
    with pytest.raises(ValueError, match="Canarias"):
        G.hsol_jul({"zona_cte": "A", "severidad_verano": 3}, "S")


def test_caja_de_una_planta_cuadra_con_el_calculo_a_mano():
    from arquitectura_ingecad.he_global_modelo import medir

    doc, ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)])
    _muros(doc)
    _con_recintos(doc, [(5, 4)])
    _ventana(doc, ids[0])
    psi = {f: 1 for f in ("jamba", "dintel", "alfeizar", "cubierta", "solera")}
    general = _general(doc, u_suelo_terreno=0.5, u_cubierta=0.35, psi=psi)
    medicion = medir(doc)
    ancho, fondo, alto = 10 - 0.29, 8 - 0.29, 3.0
    area_util = ancho * fondo
    assert medicion["area_util"] == pytest.approx(area_util)
    assert medicion["volumen"] == pytest.approx(area_util * alto)
    assert _longitudes(medicion) == pytest.approx({
        "solera": 2 * (ancho + fondo), "cubierta": 2 * (ancho + fondo), "esquina_saliente": 4 * alto,
        "jamba": 2.4, "dintel": 1.2, "alfeizar": 1.2})
    r = G.calcular(medicion, general, "residencial privado")
    area = 2 * (ancho + fondo) * alto + 2 * area_util
    assert r["area_intercambio"] == pytest.approx(area)
    suma_au = (2 * (ancho + fondo) * alto - 1.44) * U_MURO + 1.44 * 2.2 + area_util * (0.5 + 0.35)
    assert r["suma_AU"] == pytest.approx(suma_au)
    suma_psil = sum(e["psi"] * e["longitud"] for e in medicion["encuentros"])
    assert r["K"] == pytest.approx((suma_au + suma_psil) / area)
    assert r["K_lim"] == pytest.approx(0.53) and r["estado_K"] in ("CUMPLE", "INCUMPLE")
    # qsol,jul: Fsh 1 · g 0,6 · (1 − 0,25) · 1,44 m² · Hsol S (C4, península) / A útil
    assert r["qsol_jul"] == pytest.approx(0.6 * 0.75 * 1.44 * 94.84 / area_util)
    assert r["estado_qsol"] == "CUMPLE" and not r["pendientes_K"]


def test_dos_plantas_medianera_particion_y_pilar():
    from arquitectura_ingecad.he_global_modelo import medir

    doc, ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)], extra=[((5, 0), (5, 8))])
    _muros(doc, {ids[1]: {"wall_category": "medianera"}, ids[4]: {"wall_category": "particion"}})
    msp = doc.modelspace()
    for e in list(msp):
        m = arq.metadata(e) or {}
        if m.get("kind") == "wall" and m["id"] != ids[4]:
            arriba = copy.deepcopy(m)
            arriba.update(id=uuid.uuid4().hex, base=3.0, level="Planta 1")
            arq._xdata(msp, msp.add_lwpolyline([m["a"], m["b"]], dxfattribs={"layer": "ARQ-MUROS3D"}), arriba)
    pilar = {"kind": "column", "schema": 2, "id": uuid.uuid4().hex, "ifc_class": "IfcColumn",
             "center": [2.5, 0.0], "shape": "rect", "width": 0.3, "depth": 0.3, "radius": 0.15,
             "height": 3.0, "base": 0.0, "name": "Pilar", "type_name": "Pilar",
             "material": "Hormigón armado", "level": "Planta baja"}
    arq._xdata(msp, msp.add_lwpolyline([(2.35, -0.15), (2.65, -0.15), (2.65, 0.15), (2.35, 0.15)], close=True,
                                       dxfattribs={"layer": "ARQ-PILARES"}), pilar)
    _con_recintos(doc, [(2, 4), (7, 4)])
    for e in list(msp):
        m = arq.metadata(e) or {}
        if m.get("kind") == "space" and m["seed"][0] < 5:
            arriba = copy.deepcopy(m)
            arriba.update(id=uuid.uuid4().hex, base=3.0, level="Planta 1")
            arq._xdata(msp, msp.add_lwpolyline([(0, 0), (1, 0), (1, 1)], close=True,
                                               dxfattribs={"layer": "ARQ-RECINTOS"}), arriba)
    general = _general(doc, u_suelo_terreno=0.5, u_cubierta=0.35)
    medicion = medir(doc)
    tipos = {}
    for o in medicion["opacos"]:
        tipos[o["tipo"]] = tipos.get(o["tipo"], 0.0) + o["area"]
    ancho, fondo = 10 - 0.29, 8 - 0.29
    # Ni el suelo entre plantas ni la franja sobre la partición son envolvente.
    assert set(tipos) == {"fachada", "medianera", "suelo_terreno", "cubierta"}
    assert tipos["cubierta"] == pytest.approx(ancho * fondo)
    assert next(o for o in medicion["opacos"] if o["tipo"] == "medianera")["btr"] == 0
    largos = _longitudes(medicion)
    # Frente de forjado y cubierta: fachadas de la planta alta (sin la medianera).
    assert largos["frente_forjado"] == pytest.approx(2 * ancho + fondo)
    assert largos["cubierta"] == pytest.approx(2 * ancho + fondo)
    assert largos["pilar"] == pytest.approx(3.0)
    # Esquinas: dos por planta (las de la medianera no son del atlas); el pilar no añade.
    assert largos["esquina_saliente"] == pytest.approx(12.0) and "esquina_entrante" not in largos
    r = G.calcular(medicion, general, "residencial privado")
    assert r["area_intercambio"] == pytest.approx(sum(v for k, v in tipos.items() if k != "medianera"))


def test_dato_que_falta_deja_pendiente_no_cero():
    from arquitectura_ingecad.he_global_modelo import medir

    doc, _ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)])
    _muros(doc)
    _con_recintos(doc, [(5, 4)])
    general = _general(doc)
    r = G.calcular(medir(doc), general, "residencial privado")
    assert r["K"] is None and r["estado_K"] == "PENDIENTE"
    assert any("suelo en contacto con el terreno" in t for t in r["pendientes_K"])
    assert any("cubierta" in t for t in r["pendientes_K"])


def test_configuracion_validada_y_campos_compartidos():
    from arquitectura_ingecad.he_global_tools import aplicar, campos, valores_iniciales

    with pytest.raises(ValueError):
        G.validar_config({**G.DEFECTOS, "psi": {"jamba": 7}})
    with pytest.raises(ValueError):
        G.validar_config({**G.DEFECTOS, "u_cubierta": -1})
    with pytest.raises(ValueError):
        G.validar_config({**G.DEFECTOS, "intervencion": "rehabilitacion"})
    doc, _ids = planta([(0, 0), (4, 0), (4, 4), (0, 4)])
    valores = P.load_defaults(doc)
    planos = valores_iniciales(valores["general"])
    assert {c.clave for c in campos()} == set(planos)
    planos.update({"psi.jamba": 1, "u_cubierta": 0.3})
    nuevo = aplicar(valores, planos)
    assert nuevo["general"]["he_global"]["psi"] == {"jamba": 1}
    assert nuevo["general"]["he_global"]["u_cubierta"] == 0.3
    assert valores["general"]["he_global"]["psi"] == {}        # sin efectos sobre el original
