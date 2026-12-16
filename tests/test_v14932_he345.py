# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: iluminación (HE 3), agua caliente renovable (HE 4) y generación eléctrica (HE 5) de la v1.49.32.
import copy
import math

import pytest

from arquitectura_ingecad import acs_he4 as H
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import cte_usos, cumplimiento, datos_cte, zonas_climaticas
from arquitectura_ingecad import fotovoltaica_he5 as F
from arquitectura_ingecad import iluminacion_datos as ID
from arquitectura_ingecad import iluminacion_he3 as I
from arquitectura_ingecad import iluminacion_tools as T
from arquitectura_ingecad import parameters_arq as P
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14928 import datos
from tests.escenario_v14931 import torre
from tests.test_v14927_unidades import LUGARES

NUEVA = {"he_global": {}, "emplazamiento": {"provincia": "Badajoz", "altitud": 186.0}}
EXISTENTE = {**NUEVA, "he_global": {"intervencion": "cambio_uso_reforma"}}
USO = "Administrativo en general"


def _textos(f):
    return " | ".join(d["texto"] for d in f["detalle"])


def _filas(s, inicio):
    return {f["clave"]: f for f in cumplimiento.bloque_recintos(s.d.doc, P.load_defaults(s.d), {}) if f["clave"].startswith(inicio)}


def _parametros(s, tipo=None, **apartados):
    valores = copy.deepcopy(P.load_defaults(s.d))
    if tipo:
        valores["usos"]["tipo_edificio_cee"] = tipo
    for apartado, nuevos in apartados.items():
        valores = datos_cte.aplicar(valores, apartado, nuevos)
    P.guardar_parametros(s.ctx, valores)


def _recintos(s):
    return {datos(e)["id"]: e for e in s.d.doc.modelspace() if (datos(e) or {}).get("kind") == "space"}


TODO = {"uso": USO, "potencia": "6/m2", "lux": "500", "control": "horario", "natural": "exento"}


def _oficina(s, **cambios):
    e = torre(s, 1, aparatos=(), tipo="otro", **{k: cambios.pop(k) for k in ("grados", "origen") if k in cambios})
    _parametros(s, "EdificioUsoTerciario")
    T.guardar(s.ctx, _recintos(s), {**TODO, **cambios})
    return e


# --- HE 3: tablas --------------------------------------------------------------

def test_cada_etiqueta_he3_tiene_su_limite():
    assert set(I.VEEI) == set(cte_usos.LABELS["HE3"])
    assert [I.VEEI[u] for u in (USO, "Aulas y laboratorios", "Aparcamientos", "Bibliotecas, museos y galerías de arte",
                                "Zonas comunes", "Zonas comunes en edificios no residenciales", "Hostelería y restauración",
                                "Habitaciones de hoteles, hostales…", I.INTENSO)] == [3.0, 3.5, 4.0, 5.0, 4.0, 6.0, 8.0, 10.0, 2.5]


def test_veei_y_limite_por_encima_de_600_lux():
    assert I.veei(300, 20, 500) == pytest.approx(3.0)
    assert (I.limite(USO, 600), I.limite(USO, 601)) == (3.0, 2.5)
    assert [I.POTENCIA[I.grupo_potencia(u, x)] for u, x in ((USO, 600), (USO, 601), ("Aparcamientos", 700))] == [10, 25, 5]


@pytest.mark.parametrize("texto,esperado", [("300", {"potencia": 300.0}), ("300 W", {"potencia": 300.0}), ("6,5/m2", {"densidad": 6.5}),
                                            ("6 W/m²", {"densidad": 6.0}), ("", {})])
def test_leer_potencia(texto, esperado):
    assert ID.leer_potencia(texto) == esperado
    assert ID.leer_potencia(ID.mostrar_potencia(esperado)) == esperado


@pytest.mark.parametrize("malo", [{"lux": 0}, {"lux": -1}, {"potencia": float("nan")}, {"potencia": True}, {"control": "otro"},
                                  {"potencia": 1.0, "densidad": 1.0}, {"otro": 1}])
def test_datos_de_iluminacion_no_validos(malo):
    with pytest.raises(ValueError):
        ID.validar(malo)
    assert ID.problemas({ID.CAMPO: malo}) and ID.datos_de({ID.CAMPO: malo}) == {}


# --- HE 3: modelo --------------------------------------------------------------

@pytest.mark.parametrize("grados,origen", LUGARES)
def test_oficina_completa_en_cualquier_posicion(grados, origen):
    with Sesion() as s:
        _oficina(s, grados=grados, origen=origen)
        f = _filas(s, "he3")
        assert {k: v["estado"] for k, v in f.items()} == dict.fromkeys(("he3_veei", "he3_potencia", "he3_control"), "CUMPLE")
        assert "500 lux; VEEI 1,20, máximo 3,0" in _textos(f["he3_veei"])
        assert "6,00 W/m²; máximo 10" in _textos(f["he3_potencia"])


@pytest.mark.parametrize("cambios,clave,estado", [
    ({"potencia": "15/m2"}, "he3_veei", "CUMPLE"), ({"potencia": "15,1/m2"}, "he3_veei", "INCUMPLE"),
    ({"potencia": "10/m2"}, "he3_potencia", "CUMPLE"), ({"potencia": "10,1/m2"}, "he3_potencia", "INCUMPLE"),
    ({"potencia": "25/m2", "lux": "1000"}, "he3_veei", "CUMPLE"), ({"potencia": "25/m2", "lux": "999"}, "he3_veei", "INCUMPLE"),
    ({"potencia": "25/m2", "lux": "999"}, "he3_potencia", "CUMPLE"),
    ({"potencia": ""}, "he3_veei", "PENDIENTE"), ({"lux": ""}, "he3_potencia", "PENDIENTE"), ({"uso": ""}, "he3_veei", "PENDIENTE"),
    ({"control": ""}, "he3_control", "PENDIENTE"), ({"control": "manual"}, "he3_control", "INCUMPLE"),
    ({"control": "presencia"}, "he3_control", "REVISAR"), ({"control": "pulsador", "uso": "Aparcamientos"}, "he3_control", "CUMPLE")])
def test_limites_exactos_y_datos_que_faltan(cambios, clave, estado):
    with Sesion() as s:
        _oficina(s, **cambios)
        assert _filas(s, "he3")[clave]["estado"] == estado


def test_las_viviendas_estan_excluidas():
    with Sesion() as s:
        torre(s, 1, aparatos=())
        f = _filas(s, "he3")
        assert [(k, v["estado"]) for k, v in f.items()] == [("he3_veei", "NO APLICA")]


def test_bloque_con_recintos_sin_asignar_no_se_da_por_excluido():
    with Sesion() as s:
        torre(s, 1, aparatos=(), tipo="vivienda")
        _parametros(s, "BloqueDeViviendaCompleto")
        from arquitectura_ingecad import unidades_tools as U

        uno = next(iter(_recintos(s).values()))
        U.asignar(s.ctx, [uno], None)
        f = _filas(s, "he3")["he3_veei"]
        assert f["estado"] == "PENDIENTE" and "sin unidad de uso" in _textos(f)


def test_zona_comun_de_viviendas_se_deduce():
    r = {"registro": {}, "grupos": {"paso"}}
    assert I.uso_de(r, "comun", True) == "Zonas comunes" and I.uso_de(r, "comun", False) is None
    assert I.uso_de({"registro": {}, "grupos": {"garaje"}}, "otro", False) == "Aparcamientos"
    assert I.uso_de({"registro": {"cte": {"HE3": USO}}, "grupos": {"garaje"}}, "otro", False) == USO


@pytest.mark.parametrize("ancho,natural,estado", [(0.5, "", "CUMPLE"), (2.0, "", "REVISAR"), (2.0, "si", "CUMPLE"), (2.0, "exento", "CUMPLE")])
def test_luz_natural_solo_si_la_ventana_puede_exigirla(ancho, natural, estado):
    with Sesion() as s:
        _oficina(s, natural=natural)
        sur = next(e for e in s.d.doc.modelspace() if (datos(e) or {}).get("kind") == "wall" and (datos(e) or {}).get("wall_category") == "fachada")
        s.aplicar(A.create_opening(sur, 2.5, ancho, 1.0, 1.2, kind="window"))
        f = _filas(s, "he3")["he3_control"]
        assert f["estado"] == estado
        # Cocina: 4,80 m de fachada y 2,70 de alto, con 2,40 m² de hueco: T = 0,11 × 12,96 / 2,40
        assert ("T pasa de 0,59" in _textos(f)) is (estado == "REVISAR")


def test_edificio_existente_no_se_da_por_incumplido():
    with Sesion() as s:
        _oficina(s, potencia="20/m2")
        valores = copy.deepcopy(P.load_defaults(s.d))
        valores["general"]["he_global"]["intervencion"] = "cambio_uso_reforma"
        P.guardar_parametros(s.ctx, valores)
        assert _filas(s, "he3")["he3_veei"]["estado"] == "REVISAR"


# --- orden ---------------------------------------------------------------------

def test_un_deshacer_y_varios_conserva_lo_de_cada_uno():
    with Sesion() as s:
        torre(s, 1, aparatos=())
        por_id = _recintos(s)
        uno, otro = por_id.items()
        T.guardar(s.ctx, dict([uno]), {**TODO, "potencia": "100"})
        T.guardar(s.ctx, dict([otro]), {**TODO, "potencia": "200"})
        valores = T.comunes(por_id)
        assert valores["potencia"] == T.VARIOS and valores["lux"] == "500"
        pasos = s.h.depth
        assert T.guardar(s.ctx, por_id, {**valores, "lux": "400"}) == 2 and s.h.depth == pasos + 1
        assert sorted(datos(e)["iluminacion"]["potencia"] for e in por_id.values()) == [100.0, 200.0]
        assert {datos(e)["iluminacion"]["lux"] for e in por_id.values()} == {400.0}
        s.h.undo()
        assert {datos(e)["iluminacion"]["lux"] for e in por_id.values()} == {500.0}
        assert T.guardar(s.ctx, por_id, T.comunes(por_id)) == 0


def test_quitar_los_datos_y_conservar_las_demas_etiquetas():
    with Sesion() as s:
        torre(s, 1, aparatos=())
        por_id = _recintos(s)
        entidad = next(iter(por_id.values()))
        s.aplicar(A.EditArchitecturalCommand(entidad, {**datos(entidad), "cte": {"SI": "Administrativo (Plantas o zonas de oficinas)"}}))
        T.guardar(s.ctx, por_id, TODO)
        assert datos(entidad)["cte"]["HE3"] == USO
        T.guardar(s.ctx, por_id, dict.fromkeys(TODO, ""))
        assert "iluminacion" not in datos(entidad)
        assert datos(entidad)["cte"] == {"SI": "Administrativo (Plantas o zonas de oficinas)"}


def test_los_datos_van_en_el_contrato_y_sobreviven_a_la_regeneracion():
    with Sesion() as s:
        _oficina(s, potencia="250")
        el = next(x for x in s.contrato()["elements"] if x["ifc_class"] == "IfcSpace")
        assert el["psets"]["ARQ_Recinto"]["PotenciaIluminacion"] == 250.0 and el["psets"]["ARQ_Recinto"]["IluminanciaMedia"] == 500.0


def test_por_linea_con_un_dato_equivocado():
    with Sesion() as s:
        torre(s, 1, aparatos=())
        s.ctx.prompt, s.ctx.finish = s.avisos.append, lambda: s.avisos.append("FIN")
        orden = T.IluminacionTexto(s.ctx)
        orden.start()
        orden.on_selection([])
        assert orden.on_option("Todos")
        for respuesta in (USO, "mil", "500", "Manual y horario centralizado", "Sin declarar"):
            orden.on_option(respuesta)
        assert any("mil" in a for a in s.avisos) and not any("iluminacion" in datos(e) for e in _recintos(s).values())


def test_la_ficha_no_ofrece_varios_si_no_hace_falta():
    from PySide6.QtWidgets import QApplication

    _app = QApplication.instance() or QApplication([])
    with Sesion() as s:
        ficha, leer = T.formulario(s.ctx, {**TODO, "control": T.VARIOS}, 2)
        assert leer() == {**TODO, "control": T.VARIOS}
        assert ficha._arq["uso"].findData(T.VARIOS) < 0 <= ficha._arq["control"].findData(T.VARIOS)


# --- HE 4 ----------------------------------------------------------------------

def test_personas_y_centralizacion_del_anejo_f():
    assert [H.personas(n) for n in (0, 1, 2, 3, 4, 5, 6, 9)] == [1.5, 1.5, 3, 4, 5, 6, 7, 7]
    assert [H.centralizacion(n) for n in (3, 4, 10, 11, 20, 21, 50, 51, 75, 76, 100, 101)] == [
        1, 0.95, 0.95, 0.90, 0.90, 0.85, 0.85, 0.80, 0.80, 0.75, 0.75, 0.70]
    assert H.demanda_viviendas([3] * 4, True) == pytest.approx(28 * 16 * 0.95)
    assert H.demanda_viviendas([3] * 4, False) == 28 * 16


def test_tabla_c_del_anejo_f():
    assert len(H.CRITERIOS) == 20
    assert [H.CRITERIOS[c] for c in ("Hospitales y clínicas", "Hotel de 5 estrellas", "Oficinas", "Restaurantes", "Cafeterías")] == [55, 69, 2, 8, 1]


def test_agua_fria_del_anejo_g():
    assert set(H.AGUA_FRIA) == set(zonas_climaticas.TABLA) and len(H.AGUA_FRIA) == 52
    assert H.AGUA_FRIA["Badajoz"] == (186, (9, 10, 11, 13, 15, 18, 20, 20, 18, 15, 12, 9))
    assert H.AGUA_FRIA["Balears, Illes"][0] == 15 and H.AGUA_FRIA["Rioja, La"][1][6] == 18
    fria = H.agua_fria("Badajoz", 286.0)                                     # 100 m más alta que la capital
    assert fria[0] == pytest.approx(9 - 0.66) and fria[3] == pytest.approx(13 - 0.33) and fria[9] == pytest.approx(15 - 0.66)
    assert H.energia_mensual(100, [10] * 12)[0] == pytest.approx(100 * 31 * 1.163 * 50 / 1000)


BASE = {**H.DEFECTOS, "perdidas": 10.0}


@pytest.mark.parametrize("cambios,aporta", [
    ({"bomba": "electrica", "scop": 3.5, "cubre_bomba": 100.0}, 100 * (1 - 1 / 3.5)),          # ejemplo de los comentarios: 71,4 %
    ({"bomba": "electrica", "scop": 3.5, "cubre_bomba": 50.0}, 50 * (1 - 1 / 3.5)),            # 35,7 %
    ({"bomba": "electrica", "scop": 2.49, "cubre_bomba": 100.0}, 0.0), ({"bomba": "electrica", "scop": 2.5, "cubre_bomba": 100.0}, 60.0),
    ({"bomba": "termica", "scop": 1.15, "cubre_bomba": 100.0}, 100 * (1 - 1 / 1.15)), ({"bomba": "termica", "scop": 1.14, "cubre_bomba": 100.0}, 0.0),
    ({"solar": 60.0, "fotovoltaica": 5.0}, 65.0), ({"cubre_biomasa": 80.0, "renovable_biomasa": 90.0}, 72.0)])
def test_contribucion_de_cada_sistema(cambios, aporta):
    total, _textos_, faltan, _cubierto = H.contribucion({**BASE, **cambios})
    assert total == pytest.approx(aporta) and not faltan


def _viviendas(*dormitorios):
    return {f"V{i}": {"tipo": "vivienda", "accesible": False, "recintos": [
        {"interior": True, "grupos": {"dormitorio"}, "handle": "0"}] * n} for i, n in enumerate(dormitorios)}


@pytest.mark.parametrize("unidades,cambios,estado", [
    (_viviendas(3), {"solar": 60.0}, "CUMPLE"), (_viviendas(3), {"solar": 59.9}, "INCUMPLE"),
    (_viviendas(2), {}, "NO APLICA"), (_viviendas(2), {"perdidas": None}, "PENDIENTE"),           # 84 l/d, y las pérdidas pueden pasar de 100
    (_viviendas(3), {}, "PENDIENTE"), (_viviendas(3), {"solar": 60.0, "perdidas": None}, "PENDIENTE"),
    (_viviendas(0, 3), {"solar": 70.0}, "REVISAR"), (_viviendas(*[3] * 4), {"solar": 70.0}, "PENDIENTE"),
    (_viviendas(*[3] * 4), {"solar": 70.0, "centralizada": "no"}, "CUMPLE"),
    (_viviendas(3), {"solar": 60.0, "bomba": "electrica", "scop": 3.0, "cubre_bomba": 50.0}, "REVISAR"),      # suman 110 %
    (_viviendas(3), {"bomba": "electrica"}, "PENDIENTE")])
def test_fila_he4_en_viviendas(unidades, cambios, estado):
    f = H.filas({}, unidades, NUEVA, {**BASE, **cambios}, True)
    assert f["estado"] == estado, _textos(f)


def test_fila_he4_grande_pide_el_70_por_ciento():
    otros = {"Hotel": {"tipo": "otro", "accesible": False, "recintos": []}}
    for personas, pide in ((82.0, 60), (83.0, 70)):                                # 55 × 82 × 1,1 = 4961; con 83, 5021,5 l/d
        f = H.filas({}, otros, NUEVA, {**BASE, "consumo": "Hotel de 4 estrellas", "personas": personas, "solar": 65.0}, False)
        assert f["limite"] == f"al menos {pide} % renovable" and f["estado"] == ("CUMPLE" if pide == 60 else "INCUMPLE")


def test_fila_he4_en_otros_usos():
    otros = {"Local": {"tipo": "otro", "accesible": False, "recintos": []}}
    assert H.filas({}, otros, NUEVA, dict(H.DEFECTOS), False)["estado"] == "PENDIENTE"
    assert H.filas({}, otros, NUEVA, {**H.DEFECTOS, "consumo": H.NINGUNO}, False)["estado"] == "NO APLICA"
    assert H.filas({}, {**otros, **_viviendas(3)}, NUEVA, {**BASE, "solar": 70.0}, True)["estado"] == "PENDIENTE"
    assert H.filas({}, _viviendas(3), EXISTENTE, {**BASE, "solar": 10.0}, True)["estado"] == "REVISAR"


def test_he4_sin_emplazamiento_no_calcula_la_energia():
    f = H.filas({}, _viviendas(3), {"he_global": {}}, {**BASE, "solar": 70.0}, True)
    assert f["estado"] == "PENDIENTE" and "PROYECTOARQ" in _textos(f)


# --- HE 5 ----------------------------------------------------------------------

def test_potencia_minima_he5():
    assert F.minima(0.005, 2000, math.inf) == pytest.approx(10.0)
    assert F.minima(0.010, 2000, 300) == pytest.approx(15.0)                        # 0,1 × 0,5 × 300
    assert F.minima(0.010, 2000, 300, 50) == pytest.approx(10.0)
    assert F.minima(0.010, 2000, 100, 60) == 0.0


@pytest.mark.parametrize("m2,tipos,cambios,estado", [
    (1000.0, ("vivienda",), {}, "NO APLICA"), (1000.1, ("vivienda",), {}, "PENDIENTE"),
    (2000.0, ("vivienda", "comun"), {"potencia": 10.0}, "CUMPLE"), (2000.0, ("vivienda",), {"potencia": 9.9}, "PENDIENTE"),
    (2000.0, ("vivienda",), {"potencia": 9.9, "cubierta": 300.0}, "INCUMPLE"), (2000.0, ("vivienda",), {"potencia": 7.5, "cubierta": 150.0}, "CUMPLE"),
    (2000.0, ("vivienda",), {"potencia": 7.4, "cubierta": 150.0}, "INCUMPLE"),
    (2000.0, ("vivienda", "otro"), {"potencia": 15.0, "cubierta": 1000.0}, "REVISAR"),
    (2000.0, ("vivienda", "otro"), {"potencia": 20.0}, "CUMPLE"), (2000.0, ("vivienda", "otro"), {"potencia": 9.0, "cubierta": 1000.0}, "INCUMPLE"),
    (2000.0, ("vivienda",), {"potencia": 1.0, "cubierta": 300.0, "imposible": "si"}, "REVISAR"),
    (2000.0, ("vivienda",), {"cubierta": 0.0}, "CUMPLE")])
def test_fila_he5(m2, tipos, cambios, estado):
    with Sesion() as s:
        modelo = {"construida": [{"construida": m2}]}
        unidades = {str(i): {"tipo": t, "recintos": []} for i, t in enumerate(tipos)}
        f = F.filas(s.d.doc, modelo, unidades, NUEVA, {**F.DEFECTOS, **cambios}, True)
        assert f["estado"] == estado, _textos(f)
        if estado == "INCUMPLE":
            assert F.filas(s.d.doc, modelo, unidades, EXISTENTE, {**F.DEFECTOS, **cambios}, True)["estado"] == "REVISAR"


# --- DATOSCTE ------------------------------------------------------------------

def test_datoscte_guarda_y_valida_los_dos_apartados():
    with Sesion() as s:
        torre(s, 1, aparatos=())
        _parametros(s, acs={"bomba": "electrica", "scop": 3.0, "cubre_bomba": 100.0, "perdidas": 10.0}, fotovoltaica={"potencia": 5.0})
        guardado = datos_cte.config(P.load_defaults(s.d)["general"])
        assert guardado["acs"]["scop"] == 3.0 and guardado["fotovoltaica"]["potencia"] == 5.0
        assert _filas(s, "he4")["he4"]["estado"] != "CUMPLE"                        # sin dormitorios ni emplazamiento
        for malo in ({"acs": {"scop": 0.0}}, {"acs": {"consumo": "Otro"}}, {"fotovoltaica": {"potencia": -1.0}}):
            with pytest.raises(ValueError):
                _parametros(s, **malo)
