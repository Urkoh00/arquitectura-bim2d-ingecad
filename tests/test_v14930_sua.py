# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: suelos, vidrios, plazas accesibles, recarga y rayo (DB-SUA 1, 2, 8 y 9 y DB-HE 6), v1.49.30.
import math

import pytest

from arquitectura_ingecad import aparcamiento_cte as AP
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import cumplimiento as C
from arquitectura_ingecad import datos_cte as D
from arquitectura_ingecad import parameters_arq as PA
from arquitectura_ingecad import rayo_sua8 as R
from arquitectura_ingecad import seguridad_sua as S
from arquitectura_ingecad import seguridad_sua_tools as ST
from arquitectura_ingecad import unidades_tools as U
from arquitectura_ingecad.architectural import metadata
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14928 import edificio
from tests.test_v14927_unidades import BLOQUE, LUGARES


def _filas(s, tipo=BLOQUE):
    valores = PA.load_defaults(s.d)
    valores["usos"]["tipo_edificio_cee"] = tipo
    return {f["clave"]: f for f in C.bloque_recintos(s.d.doc, valores, C.manejadores_de(s.d.doc))}


def _declarar(s, apartado, **datos):
    PA.guardar_parametros(s.ctx, D.aplicar(PA.load_defaults(s.d), apartado, datos))


def _local(s, entidad, si="Comercial (Áreas de ventas: sótano, planta baja y entreplanta)", **campos):
    U.asignar(s.ctx, [entidad], "otro", "Local")
    s.aplicar(A.EditArchitecturalCommand(entidad, {**metadata(entidad), "cte": {"SI": si}, **campos}))


def _clase(s, entidades, **respuestas):
    return ST.asignar(s.ctx, ST.fuentes(s.d, entidades), respuestas)


def _huecos(s, tipo="window"):
    return [e for e in s.entidades() if (m := metadata(e) or {}).get("kind") == "opening" and m["type"] == tipo]


# --- SUA 1: suelos ----------------------------------------------------------------------


def test_clase_segun_el_ensayo():
    assert [S.clase_de_rd(rd) for rd in (15, 15.1, 35, 35.1, 45, 45.1)] == [0, 1, 1, 2, 2, 3]
    assert [S.leer_suelo(t) for t in ("2", "clase 3", "Rd 40", "Rd=45,5", 0)] == [2, 3, 2, 3, 0]


@pytest.mark.parametrize("texto", ["4", "-1", "", None, "C2", "R10", True, 1.5])
def test_clase_de_suelo_mal_escrita(texto):
    with pytest.raises(ValueError):
        S.leer_suelo(texto)


def _recinto(nombre, grupos=(), cierre="interior", huecos=()):
    return {"registro": {"enclosure": cierre}, "nombre": nombre, "grupos": set(grupos), "huecos": list(huecos)}


def test_clase_exigida_por_zona():
    pide = lambda *a, **k: S.exigencia_suelo(_recinto(*a, **k))[0]
    assert pide("Oficina") == 1 and pide("Aseo", ("baño",)) == 2 and pide("Vestuario") == 2 and pide("Cocina", ("cocina",)) == 2
    assert pide("Duchas", ("baño",)) == 3 and pide("Patio", cierre="exterior_descubierto") == 3 and pide("Piscina") == 3
    assert pide("Terraza", cierre="exterior_cubierto") == 2


def test_el_suelo_no_se_exige_en_viviendas_y_si_en_el_local():
    with Sesion() as s:
        e = edificio(s, 2)
        assert _filas(s)["sua1_suelos"]["estado"] == "NO APLICA"
        local = e["recintos"]["a", 0.0]
        _local(s, local, use="Aseo", name="Aseo")
        fila = _filas(s)["sua1_suelos"]
        assert fila["estado"] == "PENDIENTE" and "exige 2" in fila["detalle"][0]["texto"]
        _clase(s, [local], suelo="1")
        assert _filas(s)["sua1_suelos"]["estado"] == "INCUMPLE"
        _clase(s, [local], suelo="Rd 40")
        assert metadata(local)["clase_suelo"] == 2 and _filas(s)["sua1_suelos"]["estado"] == "CUMPLE"
        s.h.undo()
        assert metadata(local)["clase_suelo"] == 1


def test_local_con_puerta_a_la_calle_pide_revisar_la_entrada():
    with Sesion() as s:
        e = edificio(s, 2)
        local = e["recintos"]["a", 0.0]
        _local(s, local, name="Tienda")
        _clase(s, [local], suelo="1")
        assert _filas(s)["sua1_suelos"]["estado"] == "CUMPLE"
        s.aplicar(A.create_opening(e["muros"]["sur", 0.0], 5.5, 1.0, 0, 2.1, kind="door"))
        assert _filas(s)["sua1_suelos"]["estado"] == "REVISAR"
        _clase(s, [local], suelo="2")
        assert _filas(s)["sua1_suelos"]["estado"] == "CUMPLE"


# --- SUA 2: vidrios ---------------------------------------------------------------------


@pytest.mark.parametrize("texto,esperada", [("1(b)1", "1(B)1"), ("2 C 2", "2(C)2"), ("3(A)0", "3(A)0"), ("Barrera", "barrera")])
def test_clase_de_vidrio_en_su_forma_unica(texto, esperada):
    assert S.leer_vidrio(texto) == esperada == S.leer_vidrio(esperada)


@pytest.mark.parametrize("texto", ["4(B)1", "1(D)1", "laminado", "", None, "P4A"])
def test_clase_de_vidrio_mal_escrita(texto):
    with pytest.raises(ValueError):
        S.leer_vidrio(texto)


def test_tabla_de_vidrios():
    def vale(clase):
        return [S.cumple_vidrio(clase, d) for d in (0.54, 0.55, 12.0, 12.01)]
    assert vale("1(B)1") == [True] * 4 and vale("1(C)2") == [True, True, True, False] and vale("3(B)3") == [True, False, False, False]
    assert vale("1(A)1") == [False] * 4 and vale("0(B)1") == [False, True, True, True] and vale("barrera") == [True] * 4


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_vidrios_con_riesgo_en_el_modelo(grados, origen):
    with Sesion() as s:
        e = edificio(s, 6, grados, origen)
        fila = _filas(s)["sua2_vidrios"]
        assert fila["estado"] == "NO APLICA"                              # antepecho de 0,90 m: fuera del área de riesgo
        bajas = [s.aplicar(A.create_opening(e["muros"]["sur", z], 5.5, 1.2, 0.89, 1.2, kind="window"))
                 for z in (0.0, 3.0, 12.0, 15.0)]
        fila = _filas(s)["sua2_vidrios"]
        textos = " | ".join(d["texto"] for d in fila["detalle"])
        assert fila["estado"] == "PENDIENTE" and "exige X 1, 2 o 3; Y B o C, desnivel de 0,00 m" in textos
        assert textos.count("Z 1 o 2") == 2 and "Y B o C; Z 1, desnivel de 15,00 m" in textos
        _clase(s, bajas, vidrio="2(B)2")
        fila = _filas(s)["sua2_vidrios"]
        assert fila["estado"] == "INCUMPLE" and fila["valor"] == "3 de 4 cumplen"
        _clase(s, bajas[-1:], vidrio="barrera")
        assert _filas(s)["sua2_vidrios"]["estado"] == "CUMPLE"


def test_ventana_junto_a_una_puerta():
    with Sesion() as s:
        e = edificio(s, 2)
        # La puerta del portal va de 10,50 a 11,50 en la fachada.
        s.aplicar(A.create_opening(e["muros"]["sur", 0.0], 11.85, 1.0, 1.0, 1.0, kind="window"))
        assert _filas(s)["sua2_vidrios"]["estado"] == "NO APLICA"         # a 0,35 m
        s.aplicar(A.create_opening(e["muros"]["sur", 0.0], 9.3, 0.95, 1.0, 1.0, kind="window"))
        assert _filas(s)["sua2_vidrios"]["estado"] == "PENDIENTE"         # a 0,25 m
        assert S.vidrios.__doc__


def test_una_puerta_solo_cuenta_si_es_de_vidrio():
    with Sesion() as s:
        edificio(s, 1)
        puerta = _huecos(s, "door")[0]
        assert _filas(s)["sua2_vidrios"]["estado"] == "NO APLICA"
        _clase(s, [puerta], vidrio="1(C)3")
        assert _filas(s)["sua2_vidrios"]["estado"] == "CUMPLE"


def test_el_vidrio_de_la_tipologia_vale_y_el_del_hueco_prevalece():
    from arquitectura_ingecad import tipologias as T
    with Sesion() as s:
        e = edificio(s, 2)
        valores = PA.load_defaults(s.d)
        valores["opening_types"] = [T.normalizar("hueco", {
            "name": "V1", "type": "window", "values": {"width": 1.2, "height": 2.1, "sill": 0.0}, "clase_vidrio": "1b1"})]
        PA.guardar_parametros(s.ctx, valores)
        v = s.aplicar(A.create_opening(e["muros"]["sur", 3.0], 5.5, 1.2, 0.0, 2.1, kind="window", type_name="V1"))
        assert _filas(s)["sua2_vidrios"]["estado"] == "CUMPLE"
        _clase(s, [v], vidrio="1(B)3")
        assert _filas(s)["sua2_vidrios"]["estado"] == "INCUMPLE"
        _clase(s, [v], vidrio="")
        assert "clase_vidrio" not in metadata(v) and _filas(s)["sua2_vidrios"]["estado"] == "CUMPLE"


# --- SUA 9 y HE 6 -----------------------------------------------------------------------


def test_alojamientos_accesibles():
    casos = {4: 0, 5: 1, 50: 1, 51: 2, 100: 2, 101: 4, 150: 4, 151: 6, 200: 6, 201: 8, 250: 8, 251: 9, 300: 9, 301: 10}
    assert {n: AP.alojamientos_accesibles(n) for n in casos} == casos


def test_plazas_accesibles():
    publico = lambda n, **k: AP.plazas_accesibles("publico", n, **k)
    assert [publico(n) for n in (1, 33, 34, 66, 67)] == [1, 1, 2, 2, 3] and publico(33, reservadas=4) == 4
    assert [AP.plazas_accesibles("otro", n) for n in (50, 51, 200, 201, 300, 301)] == [1, 2, 4, 5, 5, 6]
    assert AP.plazas_accesibles("alojamiento", 80, alojamientos=60) == 2
    assert AP.plazas_accesibles("vivienda", 80, viviendas=3) == 3


def test_recarga():
    assert AP.recarga(True, 25) == (25, 0)
    assert AP.recarga(False, 10) is None and AP.recarga(False, 11) == (3, 1)
    assert [AP.recarga(False, n) for n in (40, 41, 100)] == [(8, 1), (9, 2), (20, 3)]
    assert AP.recarga(False, 40, estado=True) == (8, 2) and AP.recarga(False, 40, accesibles=10) == (8, 2)
    assert AP.recarga(False, 40, accesibles=4) == (8, 1)


def test_aparcamiento_de_viviendas():
    with Sesion() as s:
        e = edificio(s, 2, sotano=True)
        filas = _filas(s)
        assert filas["sua9_plazas"]["estado"] == filas["he6"]["estado"] == "PENDIENTE"
        _declarar(s, "aparcamiento", plazas=12.0)
        filas = _filas(s)
        assert filas["sua9_plazas"]["estado"] == "NO APLICA" and filas["he6"]["estado"] == "PENDIENTE"
        assert "exige 12 plazas" in filas["he6"]["detalle"][0]["texto"]
        _declarar(s, "aparcamiento", conduccion=11)
        assert _filas(s)["he6"]["estado"] == "INCUMPLE"
        _declarar(s, "aparcamiento", conduccion=12)
        assert _filas(s)["he6"]["estado"] == "CUMPLE"
        U.asignar(s.ctx, [e["recintos"]["a", 3.0]], "vivienda", "1A", True)
        assert _filas(s)["sua9_plazas"]["estado"] == "PENDIENTE"
        _declarar(s, "aparcamiento", accesibles=1)
        assert _filas(s)["sua9_plazas"]["estado"] == "CUMPLE"
        # Con un local en el edificio hay que decir a quién sirve el garaje.
        _local(s, e["recintos"]["a", 0.0])
        assert _filas(s)["he6"]["estado"] == "PENDIENTE"
        _declarar(s, "aparcamiento", uso="publico", plazas=40, conduccion=8, estaciones=1, accesibles=2)
        filas = _filas(s)
        assert filas["he6"]["estado"] == "CUMPLE" and filas["sua9_plazas"]["estado"] == "CUMPLE"
        with pytest.raises(ValueError, match="entero"):
            _declarar(s, "aparcamiento", plazas=12.5)


def test_sin_garaje_ni_plazas():
    with Sesion() as s:
        edificio(s, 2)
        assert _filas(s)["he6"]["estado"] == _filas(s)["sua9_plazas"]["estado"] == "NO APLICA"
        _declarar(s, "aparcamiento", plazas=8)                            # exterior, sin dibujar
        assert _filas(s)["he6"]["estado"] == "PENDIENTE"


# --- SUA 8 ------------------------------------------------------------------------------


def test_superficie_de_captura():
    caja = [(0.0, 0.0), (20.0, 0.0), (20.0, 10.0), (0.0, 10.0)]
    exacta = 200 + 60 * 30 + math.pi * 30 ** 2
    assert R.superficie_de_captura([(caja, 30.0)]) == pytest.approx(exacta, rel=1e-4)
    g = math.radians(27.3)
    lejos = [(702345.12 + x * math.cos(g) - y * math.sin(g), 4301234.56 + x * math.sin(g) + y * math.cos(g)) for x, y in caja]
    assert R.superficie_de_captura([(lejos, 30.0)]) == pytest.approx(exacta, rel=1e-4)
    # Una torre más alta dentro de la planta baja; y dos edificios separados, sin contar dos veces el solape.
    assert R.superficie_de_captura([(caja, 1.0), (caja, 30.0)]) == pytest.approx(exacta, rel=1e-4)
    aparte = [(x + 1000, y) for x, y in caja]
    assert R.superficie_de_captura([(caja, 30.0), (aparte, 30.0)]) == pytest.approx(2 * exacta, rel=1e-4)
    ele = [(0.0, 0.0), (20.0, 0.0), (20.0, 5.0), (5.0, 5.0), (5.0, 20.0), (0.0, 20.0)]
    # L de 175 m² y 80 m de perímetro: cinco esquinas con un cuarto de círculo y un rincón donde se solapan r × r.
    assert R.superficie_de_captura([(ele, 2.0)]) == pytest.approx(175 + 80 * 2 + 5 * math.pi * 4 / 4 - 4, rel=1e-3)


def test_niveles():
    assert [R.nivel_exigido(e) for e in (0.98, 0.979, 0.95, 0.949, 0.80, 0.799)] == [1, 2, 2, 3, 3, 4]


def test_riesgo_calculado_a_mano():
    ne, na = R.calcular(2.0, 10000.0, 1.0, 1.0, 1.0, 3.0, 1.0)
    assert ne == pytest.approx(0.02) and na == pytest.approx(5.5e-3 / 3)
    assert 1 - na / ne == pytest.approx(0.9083, abs=1e-4)


RAYO = {"ng": 1.5, "entorno": "proximo", "estructura": "hormigon", "cubierta": "hormigon", "inflamable": "no",
        "imprescindible": "no", "peligrosas": "no"}


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_rayo_con_modelo(grados, origen):
    with Sesion() as s:
        e = edificio(s, 4, grados, origen)
        fila = _filas(s)["sua8"]
        assert fila["estado"] == "PENDIENTE" and "altura 11,70 m" in fila["valor"] and "Ng" in fila["detalle"][0]["texto"]
        _declarar(s, "rayo", **RAYO)
        fila = _filas(s)["sua8"]
        # Planta de 22,30 × 8,30 m y 11,70 m de altura: r = 35,10 m.
        ae = 22.3 * 8.3 + 2 * (22.3 + 8.3) * 35.1 + math.pi * 35.1 ** 2
        assert f"Ae {ae:.0f} m²" in fila["detalle"][0]["texto"]
        assert fila["estado"] == "CUMPLE"                                 # Ne 0,0046 < Na 0,0055
        _declarar(s, "rayo", entorno="aislado")                           # Ne 0,0093: E = 0,41, no obligatoria
        assert _filas(s)["sua8"]["estado"] == "CUMPLE" and _filas(s)["sua8"]["limite"] == "no obligatoria"
        _local(s, e["recintos"]["a", 0.0])                                # C4 = 3: E = 0,80
        _declarar(s, "rayo", ng=2.0)
        assert _filas(s)["sua8"]["estado"] == "PENDIENTE" and _filas(s)["sua8"]["limite"] == "nivel 3"
        for prevista, estado in (("no", "INCUMPLE"), ("4", "INCUMPLE"), ("3", "CUMPLE"), ("1", "CUMPLE")):
            _declarar(s, "rayo", instalacion=prevista)
            assert _filas(s)["sua8"]["estado"] == estado
        _declarar(s, "rayo", peligrosas="si")
        assert _filas(s)["sua8"]["estado"] == "CUMPLE" and _filas(s)["sua8"]["limite"] == "nivel 1"


def test_mas_de_43_metros_siempre():
    with Sesion() as s:
        edificio(s, 15)                                                   # 44,70 m
        fila = _filas(s)["sua8"]
        assert fila["limite"] == "nivel 1" and fila["estado"] == "PENDIENTE"


# --- orden, contrato y panel ------------------------------------------------------------


def test_orden_clasessua_pregunta_suelo_y_vidrio_y_deshace_una_vez():
    with Sesion() as s:
        e = edificio(s, 1)
        s.ctx.prompt, s.ctx.finish = s.avisos.append, lambda: s.avisos.append("FIN")
        orden = ST.ClasesSuaTool(s.ctx)
        orden.start()
        ventana, recinto = _huecos(s)[0], e["recintos"]["a", 0.0]
        antes = (metadata(ventana), metadata(recinto))
        orden.on_selection([ventana, recinto])
        assert orden.on_option("7") and "no válida" in s.avisos[-2]
        assert orden.on_option("2") and orden.on_option("1b1") and s.avisos[-1] == "FIN"
        assert metadata(ventana)["clase_vidrio"] == "1(B)1" and metadata(recinto)["clase_suelo"] == 2
        s.h.undo()
        assert (metadata(ventana), metadata(recinto)) == antes


def test_orden_clasessua_por_clic_y_todos():
    with Sesion() as s:
        e = edificio(s, 1)
        s.ctx.prompt, s.ctx.finish = s.avisos.append, lambda: s.avisos.append("FIN")
        orden = ST.ClasesSuaTool(s.ctx)
        orden.start()
        orden.on_selection([])
        orden.on_point((2, 2))
        orden.on_enter()
        orden.on_option("3")
        assert metadata(e["recintos"]["a", 0.0])["clase_suelo"] == 3 and "clase_suelo" not in metadata(e["recintos"]["b", 0.0])
        orden = ST.ClasesSuaTool(s.ctx)
        orden.start()
        orden.on_selection([])
        orden.on_option("Todos")
        orden.on_option("1")
        assert {metadata(r)["clase_suelo"] for r in e["recintos"].values() if metadata(r)["kind"] == "space"} == {1}


def test_las_clases_viajan_en_el_contrato(tmp_path):
    from arquitectura_ingecad import exchange as X
    with Sesion() as s:
        e = edificio(s, 1)
        _clase(s, [_huecos(s)[0], e["recintos"]["a", 0.0]], suelo="2", vidrio="1(B)1")
        contrato = X.write(s.d.doc, str(tmp_path / "a.arqbim"), project="P")
        psets = [el.get("psets", {}) for el in contrato["elements"]]
        assert sum(p.get("ARQ_IngeCAD", {}).get("ClaseVidrio") == "1(B)1" for p in psets) == 1
        assert sum(p.get("ARQ_Recinto", {}).get("ClaseResbaladicidad") == 2 for p in psets) == 1


def test_panel_con_modelo_vacio_y_lista_de_lo_no_comprobado():
    with Sesion() as s:
        filas = {f["clave"]: f for f in C.evaluar(s.d)}
        assert {filas[c]["estado"] for c in ("sua1_suelos", "sua2_vidrios", "sua8", "sua9_plazas", "he6")} == {"NO APLICA"}
        assert "rayo" not in filas["sua_resto"]["exigencia"] and filas["sua_resto"]["articulo"] == "DB-SUA 2 a 7"


def test_las_clases_mal_escritas_se_avisan():
    assert S.problemas({"clase_vidrio": "P4A"}) and S.problemas({"clase_suelo": 7}) and not S.problemas({"clase_suelo": 0})


def test_editar_la_ficha_conserva_las_clases():
    from arquitectura_ingecad import arq_properties as P
    with Sesion() as s:
        e = edificio(s, 1)
        ventana, recinto = _huecos(s)[0], e["recintos"]["a", 0.0]
        _clase(s, [ventana, recinto], suelo="2", vidrio="1(B)1")
        s.aplicar(P.space_change(recinto, {"name": "Otro nombre"}))
        s.aplicar(P.opening_change(ventana, {"width": 1.8, "sill": 0.5, "height": 1.2}))
        assert metadata(recinto)["clase_suelo"] == 2 and metadata(recinto)["name"] == "Otro nombre"
        assert metadata(ventana)["clase_vidrio"] == "1(B)1" and metadata(ventana)["width"] == 1.8


def test_la_cubierta_cuenta_en_la_altura():
    from arquitectura_ingecad import cubiertas, cubiertas_cad, levels
    with Sesion() as s:
        edificio(s, 1)                                                    # muros de 2,70 m
        base = levels.load(s.d.doc)["levels"][0]["id"]
        modelo = cubiertas.crear_fuente([(-0.15, -0.15), (22.15, -0.15), (22.15, 8.15), (-0.15, 8.15)], nivel_id=base,
                                        desfase=2.7, pendiente=0.5)
        s.aplicar(cubiertas_cad.crear(modelo), kind="roof")
        # Cuatro aguas: la cumbrera está a media anchura, 2,70 + 4,15 × 0,5 = 4,775 m.
        assert "altura 4,7" in _filas(s)["sua8"]["valor"]


def test_editar_mover_y_partir_no_pierden_fase_ni_clases():
    """Hasta la v1.49.29, mover o editar una carpintería borraba su fase y su resistencia al fuego."""
    from core.commands import CompositeCommand

    from arquitectura_ingecad import wall_tools as W
    declarado = {"fase": "nueva", "resistencia_fuego": "EI2 60-C5", "clase_vidrio": "1(B)1"}
    with Sesion() as s:
        muro = s.muro((0, 0), (10, 0), wall_category="fachada")
        s.aplicar(A.EditArchitecturalCommand(muro, {**metadata(muro), "fase": "nueva", "resistencia_fuego": "EI 120"}))
        huecos = [s.aplicar(A.create_opening(muro, x, 1.0, 0, 2.1, kind="door")) for x in (1, 7)]
        for h in huecos:
            s.aplicar(A.EditArchitecturalCommand(h, {**metadata(h), **declarado}))
        s.aplicar(A.edit_opening(huecos[0], offset=1.5))
        assert {k: metadata(huecos[0]).get(k) for k in declarado} == declarado
        ordenes, _texto = W.split_wall(muro, 4.0, 5.0)
        s.aplicar(CompositeCommand("partir", ordenes))
        muros = s.datos("wall")
        assert len(muros) == 2 and {(m.get("fase"), m.get("resistencia_fuego")) for m in muros} == {("nueva", "EI 120")}
        assert all({k: m.get(k) for k in declarado} == declarado for m in s.datos("opening"))
