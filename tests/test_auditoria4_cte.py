# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fachadas que lindan a medias, condensaciones con el clima de enero, techos con varias
#   cubiertas, medianeras, nombres de material y lector STEP.
import math
import random

import pytest

from arquitectura_ingecad import architectural as arq
from arquitectura_ingecad import biblioteca_termica as BT
from arquitectura_ingecad import catalogo_constructivo as K
from arquitectura_ingecad import clima_mensual, cumplimiento, he_envolvente
from arquitectura_ingecad import he_global_modelo as M
from arquitectura_ingecad import higrotermia as H
from arquitectura_ingecad import zonas_climaticas
from tests.test_v14901_alzado_esquinas import planta
from tests.test_v14902_datos_partida import _con_recintos
from tests.test_v14903_he_global import _general, _longitudes, _muros, biblioteca  # noqa: F401
from tests.test_v14905_cumplimiento import _documento, _por_clave

E = 0.29


def trasladar(doc, grados, o):
    c, s = math.cos(math.radians(grados)), math.sin(math.radians(grados))

    def g(p):
        return [c * p[0] - s * p[1] + o[0], s * p[0] + c * p[1] + o[1]]
    for e in list(doc.modelspace()):
        m = arq.metadata(e) or {}
        if m.get("kind") == "wall":
            m["a"], m["b"] = g(m["a"]), g(m["b"])
            e.set_points([m["a"], m["b"]])
        elif m.get("kind") == "space":
            m["seed"] = g(m["seed"])
        else:
            continue
        arq._xdata(doc.modelspace(), e, m)
    return doc


def en_ele(ancho, fondo, ala, total):
    """Planta en L: cuerpo de ancho × fondo y un ala de ``ala`` con las caras alineadas."""
    doc, ids = planta([(0, 0), (ancho, 0), (ancho, fondo), (ala, fondo), (ala, total), (0, total)],
                      extra=[((0, fondo), (ala, fondo))])
    _muros(doc, {ids[6]: {"wall_category": "particion"}})
    _con_recintos(doc, [(ancho / 2, fondo / 2), (ala / 2, (fondo + total) / 2)])
    _general(doc, u_suelo_terreno=.5, u_cubierta=.35)
    return doc, ids


def fachada(doc):
    return sum(o["area"] for o in M.medir(doc)["opacos"] if o["tipo"] == "fachada")


def exacta(ancho, fondo, ala, total):
    return 3 * ((ancho - E) + 2 * (fondo - E) + (ancho - ala - E) + 2 * (total - fondo - E) + (ala - E))


@pytest.mark.parametrize("caso", [(10, 4, 5, 8), (10, 4, 3, 8)])
@pytest.mark.parametrize("grados, o", [(0, (0, 0)), (27.3, (0, 0)), (27.3, (702345.678, 4301234.567))])
def test_la_fachada_de_una_planta_en_ele(caso, grados, o):
    doc, _ids = en_ele(*caso)
    assert fachada(trasladar(doc, grados, o)) == pytest.approx(exacta(*caso), abs=1e-3)


def test_la_fachada_de_eles_al_azar():
    azar = random.Random(2)
    for _ in range(25):
        ancho, fondo = azar.uniform(8, 15), azar.uniform(3.5, 6)
        caso = (ancho, fondo, azar.uniform(.25, .8) * ancho, fondo + azar.uniform(1.5, 6))
        doc, _ids = en_ele(*caso)
        assert fachada(doc) == pytest.approx(exacta(*caso), abs=1e-3)


def test_partir_los_lados_no_crea_encuentros_falsos():
    doc, _ids = en_ele(10, 4, 5, 8)
    largos = _longitudes(M.medir(doc))
    # cuatro esquinas en la planta baja del cuerpo menos la del ala, y dos del ala
    assert largos["esquina_saliente"] == pytest.approx(5 * 3.0)
    assert "esquina_entrante" not in largos


def test_un_lado_con_tres_vecinos_y_exterior():
    """Banda de 12 × 4 m con tres recintos de 3 m detrás; los 3 últimos metros son fachada."""
    doc, ids = planta([(0, 0), (12, 0), (12, 4), (9, 4), (9, 8), (0, 8)],
                      extra=[((0, 4), (9, 4)), ((3, 4), (3, 8)), ((6, 4), (6, 8))])
    _muros(doc, {i: {"wall_category": "particion"} for i in ids[6:]})
    _con_recintos(doc, [(6, 2), (1.5, 6), (4.5, 6), (7.5, 6)])
    _general(doc, u_suelo_terreno=.5, u_cubierta=.35)
    esperada = 3 * ((12 - E) + 2 * (4 - E) + (3 - E) + 2 * (4 - E) + 3 * (3 - E))
    assert fachada(doc) == pytest.approx(esperada, abs=1e-3)


def test_un_muro_de_jardin_no_quita_fachada():
    doc, _ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)], extra=[((5, 0), (5, -6))])
    _muros(doc)
    _con_recintos(doc, [(5, 4)])
    _general(doc, u_suelo_terreno=.5, u_cubierta=.35)
    assert fachada(doc) == pytest.approx(3 * 2 * (10 + 8 - 2 * E), abs=1e-3)


# ------------------------------------------------------------------------ techos

def caja(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def test_la_u_del_techo_se_reparte_por_areas():
    ele = [(0, 0), (10, 0), (10, 4), (4, 4), (4, 8), (0, 8)]
    datos = {"u_cubierta": .35}

    class Vacio:
        vertical_networks = []
    for k in range(6):
        contorno = ele[k:] + ele[:k]
        sala = {"room": {"outer": contorno, "holes": [], "pieces": M.P.convex_parts(contorno)},
                "base": 0.0, "altura": 2.5}
        partes = M._techo(sala, [], Vacio(), [([caja(-1, 4, 5, 9)], .20, "", "Ala")], datos, 56.0)
        assert sorted((round(u, 2), a) for a, u, _m in partes) == [
            (.20, pytest.approx(16)), (.35, pytest.approx(40))]
        # la misma cubierta con un patio de 4 m²
        patio = M.P.subtract([caja(-1, 4, 5, 9)], caja(1, 5, 3, 7))
        partes = M._techo(sala, [], Vacio(), [(patio, .20, "", "Ala")], datos, 56.0)
        assert partes[0][0] == pytest.approx(12) and partes[1][0] == pytest.approx(44)


# ------------------------------------------------------------------ condensaciones

BIB = {"materiales": {n: {"conductividad": a, "difusion_vapor": b} for n, (a, b) in {
    "Medio pie": (.667, 10), "Lana mineral": (.035, 1), "Hueco": (.432, 10), "Yeso": (.57, 6),
    "Bloque": (1.18, 10), "Enfoscado": (1.3, 10), "Chapa": (50.0, 100000)}.items()}}
CORRIENTE = [("Medio pie", .115), ("Lana mineral", .06), ("Hueco", .07), ("Yeso", .015)]


@pytest.mark.parametrize("zona, provincia", [("A", "Almería"), ("B", "Sevilla"), ("C", "Badajoz"), ("D", "Madrid")])
def test_un_muro_corriente_aislado_no_condensa(zona, provincia):
    r = H.comprobar(BIB, CORRIENTE, zona=zona, clima=clima_mensual.anual(provincia))
    assert H.estado_condensaciones(r) == ("CUMPLE", "")


def test_un_muro_sin_aislar_avisa_del_riesgo_de_mohos():
    capas = [("Enfoscado", .015), ("Bloque", .2), ("Yeso", .015)]
    r = H.comprobar(BIB, capas, zona="D", clima=clima_mensual.anual("Madrid"))
    estado, motivo = H.estado_condensaciones(r)
    assert r["fRsi"] == pytest.approx(1 - .25 * r["U"]) and r["fRsi"] < .61
    assert estado == "REVISAR" and "mohos" in motivo


def test_el_agua_que_alcanza_el_aislante_pide_justificacion_aunque_se_evapore():
    capas = [("Chapa", .001), ("Lana mineral", .08), ("Hueco", .14), ("Yeso", .015)]
    r = H.comprobar(BIB, capas, zona="E", clima=clima_mensual.anual("Burgos"))
    estado, motivo = H.estado_condensaciones(r)
    assert r["condensacion"] and r["en_aislante"] and r["balance"]["evapora"]
    assert estado == "REVISAR" and "se evapora en el año" in motivo and "aislante" in motivo


def test_sin_provincia_queda_pendiente_y_el_terreno_esta_exento():
    r = H.comprobar(BIB, CORRIENTE, zona="C")
    assert r["U"] > 0 and r["condensacion"] is None
    assert H.estado_condensaciones(r)[0] == "PENDIENTE"
    assert H.estado_condensaciones(H.comprobar(BIB, CORRIENTE, elemento="terreno", zona="C"))[0] == "NO APLICA"


def test_el_clima_se_corrige_solo_hacia_arriba():
    assert set(clima_mensual.MENSUAL) == set(zonas_climaticas.provincias())
    capital = clima_mensual.anual("Cáceres")
    assert (capital["t"], capital["hr"]) == (7.8, 78.0)
    assert clima_mensual.anual("caceres", 200)["t"] == 7.8
    alto = clima_mensual.anual("Cáceres", 885)
    assert alto["t"] == pytest.approx(2.8)
    assert alto["hr"] == 100.0                       # no puede pasar de la saturación


def test_el_panel_usa_la_provincia_del_proyecto():
    from arquitectura_ingecad import parameters_arq as PA
    doc, ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)])
    _muros(doc, {i: {"orden_capas": "exterior-interior"} for i in ids} | {
        ids[2]: {"wall_category": "sotano", "orden_capas": "exterior-interior"}})
    _con_recintos(doc, [(5, 4)])
    _general(doc, u_suelo_terreno=.5, u_cubierta=.35)
    modelo, general = he_envolvente.preparar(doc), PA.general_options(doc)

    def panel(provincia):
        sitio = {"provincia": provincia, "municipio": "", "altitud": None, "origen_zona": ""}
        return cumplimiento.condensaciones(modelo, {**general, "emplazamiento": sitio}, BT.cargar(), {})
    fila = panel("")
    assert fila["estado"] == "PENDIENTE" and len(fila["detalle"]) == 3      # el sótano no cuenta
    assert "provincia" in fila["detalle"][0]["texto"]
    fila = panel("Badajoz")
    assert fila["estado"] == "CUMPLE" and "Badajoz" in fila["alcance"]
    assert _por_clave(cumplimiento.evaluar(_documento(doc)))["he1_condensaciones"]["estado"] == "CUMPLE"


# ------------------------------------------------------- medianeras, nombres y lista

def test_una_medianera_sin_aislar_se_advierte():
    doc, ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)])
    _muros(doc, {ids[1]: {"wall_category": "medianera", "layers": [[.29, "Ladrillo"]]}})
    _con_recintos(doc, [(5, 4)])
    _general(doc)
    fila = next(f for f in he_envolvente.filas(doc) if f["id"] == ids[1])
    assert fila["estado_U"] == "REVISAR" and fila["U_lim_W_m2K"] == .70
    assert "medianer" in fila["motivo_U"]


@pytest.mark.parametrize("nombre", ["Lana Mineral", "Lana  mineral", "lana míneral"])
def test_el_nombre_del_material_no_depende_de_tildes_ni_mayusculas(nombre):
    assert BT.nombre_material(BIB, nombre) == ("Lana mineral", "")
    tipo = {"layers": [[.1, "Medio pie"], [.06, nombre]], "wall_category": "fachada"}
    exacto = {**tipo, "layers": [[.1, "Medio pie"], [.06, "Lana mineral"]]}
    assert H.comprobar_tipo(tipo, BIB, "C")["U"] == H.comprobar_tipo(exacto, BIB, "C")["U"]


def test_con_dos_nombres_iguales_no_se_elige():
    bib = {"materiales": {"Lana mineral": {}, "LANA MINERAL": {}}}
    nombre, motivo = BT.nombre_material(bib, "lana mineral")
    assert nombre is None and "varios" in motivo
    assert BT.nombre_material(bib, "Lana mineral")[0] == "Lana mineral"


def test_el_panel_declara_lo_que_no_comprueba():
    claves = {c for c, *_resto in cumplimiento.NO_COMPROBADAS}
    assert {"hr", "se", "si_resto", "hs_resto", "sua_resto"} == claves


def test_una_entidad_dentro_de_un_texto_no_pisa_a_la_buena():
    cabecera = "ISO-10303-21;HEADER;FILE_SCHEMA(('IFC4'));ENDSEC;DATA;\n"
    texto = ("#2=IFCMATERIAL('Buena',$,$);\n#3=IFCMATERIAL('ver #2=IFCWALL(1) y más',$,$);\n"
             "#4=IFCMATERIAL('Última',$,$);\nENDSEC;")
    entidades, _cabecera, avisos = K.leer_step(cabecera + texto)
    assert entidades[2] == ("IFCMATERIAL", ["Buena", None, None])
    assert sorted(entidades) == [2, 3, 4] and not avisos
