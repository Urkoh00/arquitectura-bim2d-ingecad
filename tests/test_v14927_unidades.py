# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: unidades de uso, caudales, incendio, accesibilidad y habitabilidad leídos del modelo (v1.49.27).
import math

import pytest

from arquitectura_ingecad import accesibilidad_sua9 as AC
from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import cumplimiento as C
from arquitectura_ingecad import escalera_tools, habitabilidad, he_global, incendio_si, particiones_he
from arquitectura_ingecad import parameters_arq as PA
from arquitectura_ingecad import planta_recintos as PR
from arquitectura_ingecad import unidades_tools as U
from arquitectura_ingecad import ventilacion_hs3 as V
from arquitectura_ingecad import wall_tools
from arquitectura_ingecad.exchange import read_model
from arquitectura_ingecad.geom import bands, spaces
from tests.escenario_auditoria4 import UTM, Sesion

BLOQUE = "BloqueDeViviendaCompleto"
LUGARES = [(0.0, (0.0, 0.0)), (27.3, UTM)]


def _colocador(grados, origen):
    c, s = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    return lambda p: (origen[0] + c * p[0] - s * p[1], origen[1] + s * p[0] + c * p[1])


def _recinto(s, punto, nombre, base):
    muros, pilares, _h, _a = read_model(s.d.doc)
    red = spaces.network_at(bands.solve_records(muros, pilares), base)
    sala, _motivo = spaces.space_at(red, punto)
    orden, _m = wall_tools.create_space(punto, sala, name=nombre, number=1, height=2.7, base=base)
    s.aplicar(orden, kind="space")
    return orden.entity


def bloque(s, grados=0.0, origen=(0.0, 0.0), asignar=True, accesible=False):
    """Dos plantas con dos viviendas cada una y la escalera en una zona común central."""
    q = _colocador(grados, origen)
    recintos = {}
    for z in (0.0, 3.0):
        def muro(a, b, espesor, categoria, z=z):
            return s.muro(q(a), q(b), espesor, base=z, reference="eje", wall_category=categoria)

        def hueco(m, x, ancho, antepecho, alto, tipo):
            s.aplicar(A.create_opening(m, x, ancho, antepecho, alto, kind=tipo), kind="opening")
        sur = muro((0, 0), (20, 0), 0.3, "fachada")
        for a, b in (((20, 0), (20, 8)), ((20, 8), (0, 8)), ((0, 8), (0, 0))):
            muro(a, b, 0.3, "fachada")
        for x, otro in ((8, 5), (12, 15)):
            hueco(muro((x, 0), (x, 8), 0.2, "particion"), 1, 0.885, 0, 2.1, "door")
            tabique = muro((min(x, otro), 5), (max(x, otro), 5), 0.1, "particion")
            hueco(tabique, 1, 0.885, 0, 2.1, "door")
            muro((otro, 5), (otro, 8), 0.1, "particion")
        hueco(sur, 2, 2, 0.9, 1.2, "window")
        hueco(sur, 15, 2, 0.9, 1.2, "window")
        if z == 0:
            hueco(sur, 9.5, 1.0, 0, 2.1, "door")
        for clave, nombre, punto in (("salon_a", "Salón-cocina", (2, 2)), ("bano_a", "Baño", (6.5, 6.5)),
                                     ("comun", "Portal" if z == 0 else "Rellano", (10, 1.5)),
                                     ("salon_b", "Salón-cocina", (18, 2)), ("bano_b", "Baño", (13.5, 6.5))):
            recintos[clave, z] = _recinto(s, q(punto), nombre, z)
    escalera_tools.insertar(s.ctx, q((10.5, 3)), 90 + grados, {"stair_type": "u", "rise": 3.0})
    if asignar:
        for z, planta in ((0.0, "Bajo"), (3.0, "Primero")):
            for letra in "ab":
                U.asignar(s.ctx, [recintos[f"salon_{letra}", z], recintos[f"bano_{letra}", z]], "vivienda",
                          f"{planta} {letra.upper()}", accesible)
        U.asignar(s.ctx, [recintos["comun", 0.0], recintos["comun", 3.0]], "comun", "Zonas comunes")
    return recintos


def _por_clave(filas):
    return {f["clave"]: f for f in filas}


def test_unidaduso_por_linea_con_un_solo_deshacer():
    with Sesion() as s:
        recintos = bloque(s, asignar=False)
        s.ctx.prompt = s.avisos.append
        s.ctx.finish = lambda: None
        t = U.UnidadUsoTool(s.ctx)
        t.start()
        t.on_selection([recintos["salon_a", 0.0], recintos["bano_a", 0.0]])
        antes = s.h.depth
        assert t.on_option("Vivienda") and t.on_option("Bajo A") and t.on_option("Si")
        assert s.h.depth == antes + 1
        datos = MD.metadata(recintos["bano_a", 0.0])
        assert (datos["unidad_uso"], datos["unidad_tipo"], datos["unidad_accesible"]) == ("Bajo A", "vivienda", True)
        s.h.undo()
        assert "unidad_uso" not in MD.metadata(recintos["bano_a", 0.0])


def test_una_unidad_tiene_un_solo_tipo():
    with Sesion() as s:
        recintos = bloque(s)
        U.asignar(s.ctx, [recintos["salon_a", 0.0]], "otro", "Bajo A")
        assert MD.metadata(recintos["bano_a", 0.0])["unidad_tipo"] == "otro"
        with pytest.raises(ValueError, match="no contiene recintos"):
            U.asignar(s.ctx, [], "otro", "X")


def test_sin_unidades_un_bloque_queda_pendiente_y_no_en_verde():
    with Sesion() as s:
        bloque(s, asignar=False)
        modelo = PR.leer(s.d.doc)
        general = PA.general_options(s.d.doc)
        filas = (particiones_he.filas(modelo, general, None, BLOQUE, {}) + V.filas(modelo, BLOQUE)
                 + AC.filas(modelo, BLOQUE, {}) + incendio_si.filas(s.d.doc, modelo, BLOQUE, {}))
        assert {f["estado"] for f in filas} == {"PENDIENTE"}


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_bloque_incendio_recorridos_y_separaciones(grados, origen):
    with Sesion() as s:
        bloque(s, grados, origen)
        modelo = PR.leer(s.d.doc)
        assert modelo["avisos"] == []
        unidades = PR.unidades(modelo, BLOQUE)
        pares = {par: sum(m.values()) for par, m in incendio_si.separaciones(modelo, unidades).items()}
        assert set(pares) == {(v, "Zonas comunes") for v in ("Bajo A", "Bajo B", "Primero A", "Primero B")}
        assert all(v == pytest.approx(7.65, abs=0.1) for v in pares.values())     # 7,70 menos el tabique del baño
        filas = _por_clave(incendio_si.filas(s.d.doc, modelo, BLOQUE, {}))
        assert filas["si1_sector"]["valor"] == "336,98 m² construidos"             # 2 × 20,30 × 8,30
        assert filas["si3_ocupacion"]["estado"] == "CUMPLE"
        assert filas["si3_recorridos"]["estado"] == "CUMPLE"
        assert filas["si3_recorridos"]["limite"] == "25 m"                         # una sola escalera arriba
        assert filas["si1_ei"]["estado"] == "REVISAR"                              # la EI no está en el modelo


def test_recorrido_rodea_la_escalera():
    with Sesion() as s:
        bloque(s)
        modelo = PR.leer(s.d.doc)
        rellano = next(r for r in modelo["recintos"] if r["nombre"] == "Rellano")
        assert rellano["sin_suelo"]
        arriba = [r for r in incendio_si.recorridos(modelo, PR.unidades(modelo, BLOQUE),
                                                    incendio_si._escaleras(s.d.doc), 0.0) if r["base"] > 1]
        assert len(arriba) == 2 and all(0.5 < r["metros"] < 5 and r["salidas"] == 1 for r in arriba)


def test_pasillo_estrecho_incumple_y_rincon_junto_a_la_escalera_solo_avisa():
    with Sesion() as s:
        bloque(s)
        f = _por_clave(AC.filas(PR.leer(s.d.doc), BLOQUE, {}))["sua9_itinerario"]
        assert f["estado"] == "REVISAR" and "junto a la escalera" in f["detalle"][0]["texto"]


def test_vivienda_accesible_solo_si_se_marca():
    with Sesion() as s:
        bloque(s, accesible=True)
        f = _por_clave(AC.filas(PR.leer(s.d.doc), BLOQUE, {}))["sua9_vivienda"]
        assert f["valor"] == "4 viviendas" and f["estado"] in ("CUMPLE", "INCUMPLE")
    with Sesion() as s:
        bloque(s)
        assert _por_clave(AC.filas(PR.leer(s.d.doc), BLOQUE, {}))["sua9_vivienda"]["estado"] == "NO APLICA"


def test_limites_de_la_tabla_3_2():
    assert particiones_he.limite("D", "horizontal", True) == 1.20
    assert particiones_he.limite("D", "vertical", True) == 1.20
    assert particiones_he.limite("alfa", "horizontal", True) == 1.90
    assert particiones_he.limite("E", "vertical", False) == 0.70
    with pytest.raises(ValueError):
        particiones_he.limite("", "vertical", True)


def test_forjado_entre_unidades_con_u_declarada():
    with Sesion() as s:
        bloque(s)
        modelo, general = PR.leer(s.d.doc), PA.general_options(s.d.doc)
        general["zona_cte"] = "D"
        general["he_global"]["u_forjado_unidades"] = 1.5
        f = particiones_he.filas(modelo, general, {}, BLOQUE, {})[0]
        assert f["estado"] == "INCUMPLE" and (f["valor"], f["limite"]) == ("1,50", "1,20")


# --- DB-HS 3 ---------------------------------------------------------------


def _ficticio(ident, nombre, area, uso=""):
    registro = {"name": nombre, "use": uso or nombre}
    return {"id": ident, "registro": registro, "nombre": nombre, "grupos": PR.grupos(registro), "interior": True,
            "util": {"area": area}}


def test_caudales_de_la_tabla_2_1_equilibrados():
    vivienda = [_ficticio("s", "Salón", 22), _ficticio("1", "Dormitorio 1", 10), _ficticio("2", "Dormitorio 2", 14),
                _ficticio("3", "Dormitorio 3", 8), _ficticio("b", "Baño", 5), _ficticio("a", "Aseo", 3),
                _ficticio("c", "Cocina", 9)]
    q, minimos, total = V.caudales(vivienda)
    # tres dormitorios: 8 + 4 + 4 + 10 de admisión; 33 de extracción, no menos de 8 por húmedo
    assert total["admision"] == 26 and total["extraccion"] == 33 and total["caudal"] == 33
    assert minimos["2"]["admision"] == 8                         # el principal es el mayor si ninguno lo dice
    assert sum(x.get("admision", 0) for x in q.values()) == pytest.approx(33)
    assert sum(x.get("extraccion", 0) for x in q.values()) == pytest.approx(33)
    assert all(q[i][k] >= m - 1e-9 for i, ms in minimos.items() for k, m in ms.items())
    assert V.aberturas({"extraccion": 11.0}) == {"abertura_extraccion": 44.0, "abertura_paso": 88.0}


def test_ventilacionarq_adopta_y_el_panel_lo_comprueba():
    with Sesion() as s:
        recintos = bloque(s)
        viviendas = [(n, None, [(r, V.caudales(u["recintos"])[0].get(r["id"], {})) for r in u["recintos"]])
                     for n, u in PR.unidades(PR.leer(s.d.doc), BLOQUE).items() if u["tipo"] == "vivienda"]
        antes = s.h.depth
        assert U.adoptar(s.ctx, viviendas) == 8 and s.h.depth == antes + 1
        fila = _por_clave(V.filas(PR.leer(s.d.doc), BLOQUE))["hs3"]
        assert fila["estado"] == "CUMPLE"
        bano = recintos["bano_a", 0.0]
        registro = MD.metadata(bano)
        assert registro["ventilacion"]["extraccion"] == pytest.approx(6.0)
        s.aplicar(A.EditArchitecturalCommand(bano, {**registro, "ventilacion": {"extraccion": 3.0}}))
        assert _por_clave(V.filas(PR.leer(s.d.doc), BLOQUE))["hs3"]["estado"] == "INCUMPLE"


def test_unidad_y_caudales_viajan_en_el_contrato():
    with Sesion() as s:
        bloque(s)
        viviendas = [(n, None, [(r, V.caudales(u["recintos"])[0].get(r["id"], {})) for r in u["recintos"]])
                     for n, u in PR.unidades(PR.leer(s.d.doc), BLOQUE).items() if u["tipo"] == "vivienda"]
        U.adoptar(s.ctx, viviendas)
        psets = [e["psets"]["ARQ_Recinto"] for e in s.contrato()["elements"] if e["ifc_class"] == "IfcSpace"]
        assert {p["UnidadDeUso"] for p in psets} == {"Bajo A", "Bajo B", "Primero A", "Primero B", "Zonas comunes"}
        assert sum(1 for p in psets if p.get("CaudalExtraccion")) == 8


# --- n50 -------------------------------------------------------------------


def test_n50_del_anejo_h():
    assert [he_global.n50_lim(x) for x in (1, 2, 3, 4, 9)] == [6, 6, 4.5, 3, 3]
    medicion = {"opacos": [{"tipo": "fachada", "btr": 1, "area": 200.0}, {"tipo": "suelo_terreno", "btr": 1, "area": 100.0}],
                "huecos": [{"descripcion": "V", "btr": 1, "area": 20.0, "clase_aire": 3}],
                "volumen": 400.0, "area_util": 150.0}
    r = he_global.n50(medicion, {}, "residencial privado")
    assert r["n50"] == pytest.approx(0.629 * (16 * 200 + 9 * 20) / 400)
    assert r["limite"] == pytest.approx(6.0) and r["estado"] == "CUMPLE" and r["aplica"]
    medicion["huecos"][0]["clase_aire"] = 0
    assert he_global.n50(medicion, {}, "residencial privado")["estado"] == "PENDIENTE"
    assert not he_global.n50({**medicion, "area_util": 100.0}, {}, "residencial privado")["aplica"]


# --- habitabilidad ---------------------------------------------------------


def test_habitabilidad_depende_de_la_provincia():
    def estado(provincia):
        general = {"emplazamiento": {"provincia": provincia}} if provincia else {}
        return habitabilidad.filas({"recintos": []}, general, "ViviendaUnifamiliar")[0]
    assert estado("")["estado"] == "PENDIENTE"
    assert estado("Sevilla")["estado"] == "NO COMPROBADO"
    assert "Extremadura" in estado("Badajoz")["alcance"]
    assert habitabilidad.filas({"recintos": []}, {}, "EdificioUsoTerciario")[0]["estado"] == "NO APLICA"


def test_panel_completo_incluye_las_secciones_nuevas():
    with Sesion() as s:
        bloque(s)
        claves = {f["clave"] for f in C.evaluar(s.d)}
        assert {"he1_particiones", "he1_n50", "hs3", "hs3_ventanas", "sua9_itinerario", "sua9_vivienda", "si1_sector",
                "si1_ei", "si3_ocupacion", "si3_recorridos", "si3_anchuras", "hab"} <= claves
