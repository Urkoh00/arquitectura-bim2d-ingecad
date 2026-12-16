# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: DB-SI 2 (fachadas), 4 (instalaciones) y 5 (bomberos): tablas del PDF oficial y casos con modelo (v1.49.29).
import pytest

from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import datos_cte as D
from arquitectura_ingecad import fuego, fuego_tools, incendio_si
from arquitectura_ingecad import incendio_bomberos as B
from arquitectura_ingecad import incendio_fachadas as F
from arquitectura_ingecad import incendio_instalaciones as I
from arquitectura_ingecad import parameters_arq as PA
from arquitectura_ingecad import planta_recintos as PR
from arquitectura_ingecad import tipologias_tools as TT
from arquitectura_ingecad import unidades_tools as U
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14928 import edificio
from tests.test_v14927_unidades import BLOQUE, LUGARES


def _filas(s, tipo=BLOQUE):
    return {f["clave"]: f for f in incendio_si.filas(s.d.doc, PR.leer(s.d.doc), tipo, {})}


def _declarar(s, apartado, **datos):
    PA.guardar_parametros(s.ctx, D.aplicar(PA.load_defaults(s.d), apartado, datos))


# --- reacción al fuego ------------------------------------------------------------------


@pytest.mark.parametrize("texto,esperada", [
    ("b-s3,d0", "B-s3,d0"), ("B s3 d0", "B-s3,d0"), ("A2-s1, d0", "A2-s1,d0"), ("a1", "A1"), ("E", "E"), ("E-d2", "E-d2")])
def test_euroclase_en_su_forma_unica(texto, esperada):
    assert fuego.normalizar_reaccion(texto) == esperada == fuego.normalizar_reaccion(esperada)


@pytest.mark.parametrize("texto", ["B", "A2", "A1-s1,d0", "G", "B-s4,d0", "B-s3,d3", "", None, "M1", "EI 60"])
def test_euroclase_mal_escrita(texto):
    with pytest.raises(ValueError):
        fuego.leer_reaccion(texto)


def test_comparar_euroclases():
    assert fuego.cumple_reaccion("A1", "A2-s3,d0") and fuego.cumple_reaccion("B-s1,d0", "C-s3,d0")
    assert not fuego.cumple_reaccion("A2-s1,d1", "D-s3,d0") and not fuego.cumple_reaccion("E", "D-s3,d0")


# --- SI 2: tablas -----------------------------------------------------------------------


def test_separacion_segun_el_angulo():
    assert [F.separacion(a) for a in (0, 45, 60, 90, 135, 180)] == [3.0, 2.75, 2.5, 2.0, 1.25, 0.5]
    assert F.separacion(112.5) == pytest.approx(1.625)


def test_clase_segun_la_altura_de_la_fachada():
    assert [F.clase_minima(F.SISTEMA, h) for h in (10, 10.1, 18, 18.1)] == ["D-s3,d0", "C-s3,d0", "C-s3,d0", "B-s3,d0"]
    assert [F.clase_minima(F.CAMARA, h) for h in (10, 10.1, 28, 28.1)] == ["D-s3,d0", "B-s3,d0", "B-s3,d0", "A2-s3,d0"]


# --- SI 2: modelo -----------------------------------------------------------------------


def _local(s, e, planta=0.0, **cte):
    """La vivienda A de esa planta pasa a ser un establecimiento de otro uso."""
    U.asignar(s.ctx, [e["recintos"]["a", planta]], "otro", "Local")
    from arquitectura_ingecad.architectural import metadata
    entidad = e["recintos"]["a", planta]
    s.aplicar(A.EditArchitecturalCommand(entidad, {**metadata(entidad), "cte": {
        "SI": cte.get("si", "Comercial (Áreas de ventas: sótano, planta baja y entreplanta)")}}))


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_huecos_de_sectores_distintos(grados, origen):
    with Sesion() as s:
        e = edificio(s, 2, grados, origen)
        assert _filas(s)["si2_huecos"]["estado"] == "NO APLICA"          # viviendas y portal: un solo sector
        _local(s, e)
        fila = _filas(s)["si2_huecos"]
        textos = " | ".join(d["texto"] for d in fila["detalle"])
        # Ventana del local (antepecho 0,90 + 1,20 = 2,10) y la de arriba (3,90): 1,80 m de franja, sobra; la parte
        # ciega de la fachada no tiene clase declarada.
        assert fila["estado"] == "PENDIENTE" and "EI 60" in textos and "entre huecos" not in textos
        fuego_tools.asignar(s.ctx, [m for (c, _z), m in e["muros"].items() if c in ("sur", "norte")], "EI 120")
        assert _filas(s)["si2_huecos"]["estado"] == "CUMPLE"
        # Una ventana del local a 0,30 m de la puerta del portal, en la misma fachada (180°): hacen falta 0,50 m.
        s.aplicar(A.create_opening(e["muros"]["sur", 0.0], 9.2, 1.0, 0.9, 1.2, kind="window"))
        _local_ventana = _filas(s)["si2_huecos"]
        assert _local_ventana["estado"] == "CUMPLE"                      # esa ventana es del portal, no del local
        s.aplicar(A.create_opening(e["muros"]["sur", 0.0], 6.9, 1.0, 0.9, 1.2, kind="window"))
        s.aplicar(A.create_opening(e["muros"]["sur", 0.0], 8.2, 0.8, 0.9, 1.2, kind="window"))
        fila = _filas(s)["si2_huecos"]
        assert fila["estado"] == "INCUMPLE"
        assert any("0,30 m entre huecos, mínimo 0,50 (ángulo 180°)" in d["texto"] for d in fila["detalle"])


def test_franja_vertical_entre_sectores():
    with Sesion() as s:
        e = edificio(s, 2)
        _local(s, e)
        fuego_tools.asignar(s.ctx, [m for (c, _z), m in e["muros"].items() if c in ("sur", "norte")], "EI 120")
        # Escaparate de 2,60 m de altura bajo la ventana de antepecho 0,30: franja de 0,70 m.
        s.aplicar(A.create_opening(e["muros"]["sur", 0.0], 4.8, 2.0, 0.0, 2.6, kind="window"))
        s.aplicar(A.create_opening(e["muros"]["sur", 3.0], 4.8, 2.0, 0.3, 1.8, kind="window"))
        fila = _filas(s)["si2_huecos"]
        assert fila["estado"] == "INCUMPLE"
        assert any("0,70 m de franja" in d["texto"] and "mínimo 1,00" in d["texto"] for d in fila["detalle"])


def test_angulos_entre_fachadas():
    def hueco(a, b, normal):
        return {"a": a, "b": b, "normal": normal}
    frente = hueco((0, 0), (1, 0), (0, 1)), hueco((1, 2), (0, 2), (0, -1))
    d, p, q = F._mas_cerca(*frente)
    assert d == pytest.approx(2) and F.angulo(*frente, p, q) == pytest.approx(0)
    rincon = hueco((1, 0), (2, 0), (0, 1)), hueco((0, 1), (0, 2), (1, 0))
    d, p, q = F._mas_cerca(*rincon)
    assert d == pytest.approx(2 ** 0.5) and F.angulo(*rincon, p, q) == pytest.approx(90)
    esquina = hueco((-2, 0), (-1, 0), (0, 1)), hueco((0, -1), (0, -2), (1, 0))
    assert F.angulo(*esquina, *F._mas_cerca(*esquina)[1:]) is None      # esquina saliente: no se ven


def test_reaccion_al_fuego_de_las_fachadas():
    with Sesion() as s:
        edificio(s, 4)                                                    # 4 plantas: fachada de 11,70 m
        fila = _filas(s)["si2_reaccion"]
        assert fila["estado"] == "PENDIENTE" and "11,70" in fila["valor"] and "C-s3,d0" in fila["limite"]
        _declarar(s, "fachadas", reaccion="D-s3,d0", camara_ventilada="no")
        assert _filas(s)["si2_reaccion"]["estado"] == "INCUMPLE"
        _declarar(s, "fachadas", reaccion="C-s3,d0")
        assert _filas(s)["si2_reaccion"]["estado"] == "PENDIENTE"         # falta saber si el arranque es accesible
        _declarar(s, "fachadas", arranque="si")
        assert _filas(s)["si2_reaccion"]["estado"] == "INCUMPLE"          # B-s3,d0 hasta 3,50 m
        _declarar(s, "fachadas", arranque="no")
        assert _filas(s)["si2_reaccion"]["estado"] == "CUMPLE"
        _declarar(s, "fachadas", camara_ventilada="si", reaccion_camara="C-s3,d0")
        assert _filas(s)["si2_reaccion"]["estado"] == "INCUMPLE"          # la cámara pide B a partir de 10 m
        _declarar(s, "fachadas", reaccion_camara="B-s2,d0")
        assert _filas(s)["si2_reaccion"]["estado"] == "CUMPLE"
        _declarar(s, "fachadas", altura=30.0, reaccion="B-s3,d0")
        assert _filas(s)["si2_reaccion"]["estado"] == "INCUMPLE"          # más de 28 m: A2 en la cámara


def test_la_clase_de_la_tipologia_prevalece_y_se_conserva():
    with Sesion() as s:
        valores = PA.load_defaults(s.d)
        tipo = next(t for t in valores["wall_types"] if t["name"] == "Termoarcilla 29")
        planos = {**TT.planos_de("muro", tipo), "reaccion_fuego": "b s1 d0", "reaccion_camara": ""}
        nuevo = TT.tipo_de("muro", planos, tipo)
        assert nuevo["reaccion_fuego"] == "B-s1,d0" and "reaccion_camara" not in nuevo
        valores["wall_types"] = [nuevo if t["name"] == tipo["name"] else t for t in valores["wall_types"]]
        PA.guardar_parametros(s.ctx, valores)
        _declarar(s, "fachadas", reaccion="E")
        s.muro((0, 0), (8, 0), 0.29, type_name="Termoarcilla 29", wall_category="fachada")
        s.muro((8, 0), (8, 5), 0.29, type_name="Termoarcilla 29", wall_category="fachada")
        modelo = PR.leer(s.d.doc)
        valores = PA.load_defaults(s.d)
        fila = F._reaccion(modelo, {}, valores, D.config(valores["general"])["fachadas"], 0.0, {})
        assert any("B-s1,d0" in d["texto"] and d["estado"] == "CUMPLE" for d in fila["detalle"])


# --- SI 4: tabla 1.1 --------------------------------------------------------------------


@pytest.mark.parametrize("uso,clave,limite", [
    ("Administrativo", "bie", 2000), ("Residencial público", "bie", 1000), ("Docente", "bie", 2000), ("Comercial", "bie", 500),
    ("Pública concurrencia", "bie", 500), ("Aparcamiento", "bie", 500), ("Administrativo", "alarma", 1000),
    ("Residencial público", "alarma", 500), ("Docente", "alarma", 1000), ("Comercial", "alarma", 1000),
    ("Residencial público", "deteccion", 500), ("Comercial", "deteccion", 2000), ("Pública concurrencia", "deteccion", 1000),
    ("Aparcamiento", "deteccion", 500), ("Administrativo", "deteccion", 5000), ("Docente", "deteccion", 5000),
    ("Residencial público", "extincion", 5000)])
def test_superficies_que_se_superan(uso, clave, limite):
    assert clave not in I.dotacion(uso, superficie=limite)
    assert I.dotacion(uso, superficie=limite + 1)[clave][0] is True


@pytest.mark.parametrize("uso,limite", [
    ("Residencial vivienda", 5000), ("Administrativo", 5000), ("Residencial público", 2000), ("Hospitalario", 2000),
    ("Docente", 5000), ("Comercial", 1000), ("Aparcamiento", 1000)])
def test_hidrantes_por_superficie(uso, limite):
    assert "hidrantes" not in I.dotacion(uso, superficie=limite - 1)
    assert [I.dotacion(uso, superficie=s)["hidrantes"][2] for s in (limite, 10000, 10001, 20000, 20001)] == [1, 1, 2, 2, 3]


def test_alturas_de_evacuacion():
    def pide(uso, **datos):
        return set(I.dotacion(uso, superficie=400, **datos))
    for uso in ("Residencial vivienda", "Administrativo", "Residencial público", "Docente", "Comercial", "Pública concurrencia"):
        assert "columna_seca" not in pide(uso, descendente=24) and "columna_seca" in pide(uso, descendente=24.1)
    assert "columna_seca" not in pide("Hospitalario", descendente=15) and "columna_seca" in pide("Hospitalario", descendente=15.1)
    assert {"alarma", "deteccion"} <= pide("Residencial vivienda", descendente=50.1) - pide("Residencial vivienda", descendente=50)
    assert {"ascensor_emergencia", "hidrantes"} == pide("Residencial vivienda", descendente=28.1) - pide(
        "Residencial vivienda", descendente=28)
    assert "hidrantes" in pide("Aparcamiento", ascendente=6.1) and "hidrantes" not in pide("Aparcamiento", ascendente=6)
    assert "extincion" in pide("Residencial vivienda", descendente=80.1) and "extincion" in pide("Residencial público", descendente=28.1)
    assert "extincion" not in pide("Residencial vivienda", descendente=80)


def test_personas_aparcamientos_y_cocinas():
    assert "bie" in I.dotacion("Residencial público", superficie=300, alojados=51)
    assert "bie" not in I.dotacion("Residencial público", superficie=300, alojados=50)
    assert "alarma" in I.dotacion("Pública concurrencia", superficie=300, personas=501)
    assert "columna_seca" in I.dotacion("Aparcamiento", superficie=300, bajo=4)
    assert "columna_seca" not in I.dotacion("Aparcamiento", superficie=300, bajo=3, sobre=4)
    robot = I.dotacion("Aparcamiento", superficie=2000, robotizado=True)
    assert {"extincion", "alarma", "hidrantes"} <= set(robot) and not {"bie", "deteccion"} & set(robot)
    assert "extincion" in I.dotacion("Residencial público", superficie=300, cocina=21)
    assert "extincion" not in I.dotacion("Comercial", superficie=300, cocina=50)
    assert I.dotacion("Comercial", superficie=1600, ventas=1501)["extincion"][0] is None      # falta la carga de fuego
    assert {"bie", "alarma", "deteccion"} <= set(I.dotacion("Hospitalario", superficie=100))
    # De 2000 a 5000 m², solo en las zonas de riesgo alto.
    assert "deteccion" not in I.dotacion("Administrativo", superficie=3000)
    assert "deteccion" in I.dotacion("Administrativo", superficie=3000, riesgo_alto=True)
    assert I.dotacion("Pública concurrencia", superficie=2000, personas=401)["hidrantes"][0] is True       # más de 1/5
    assert I.dotacion("Pública concurrencia", superficie=2000, personas=400)["hidrantes"][0] is None       # solo en cines…


def test_dotacion_del_bloque_y_de_un_local():
    with Sesion() as s:
        e = edificio(s, 2)
        filas = _filas(s)
        assert filas["si4_extintores"]["estado"] == "PENDIENTE" and "si4_bie" not in filas and "si4_hidrantes" not in filas
        _declarar(s, "instalaciones", extintores="si")
        assert _filas(s)["si4_extintores"]["estado"] == "CUMPLE"
        _declarar(s, "instalaciones", extintores="no")
        assert _filas(s)["si4_extintores"]["estado"] == "INCUMPLE"
        modelo = PR.leer(s.d.doc)
        unidades = PR.unidades(modelo, BLOQUE)
        from arquitectura_ingecad import incendio_zonas as Z
        reparto, faltan = I.usos(modelo, unidades, Z.zonas(modelo, unidades, 3.0, 0.0), 0.0)
        assert not faltan and reparto["Residencial vivienda"]["superficie"] == pytest.approx(
            sum(p["construida"] for p in modelo["construida"]))
        U.asignar(s.ctx, [e["recintos"]["a", 0.0]], "otro", "Local")
        assert _filas(s)["si4_usos"]["estado"] == "PENDIENTE"            # sin uso no hay dotación
        _local(s, e)
        assert "si4_usos" not in _filas(s)


def test_una_vivienda_unifamiliar_no_necesita_extintor():
    with Sesion() as s:
        edificio(s, 2, asignar=False)
        filas = _filas(s, "ViviendaUnifamiliar")
        assert filas["si4"]["estado"] == "NO APLICA" and "si4_extintores" not in filas


# --- SI 5 -------------------------------------------------------------------------------

ENTORNO = {"vial_ancho": 3.5, "vial_galibo": 4.5, "vial_carga": 20.0, "maniobra_ancho": 5.0, "maniobra_separacion": 23.0,
           "maniobra_acceso": 30.0, "maniobra_pendiente": 10.0, "maniobra_punzonamiento": 100.0, "maniobra_libre": "si",
           "curvas": "si", "sin_salida": "no"}


def _estados(altura, columna=False, **cambios):
    return [e for e, _t in B.entorno(altura, {**B.DEFECTOS, **ENTORNO, **cambios}, columna)]


def test_entorno_con_los_limites_del_documento():
    assert set(_estados(15)) == {"CUMPLE"}
    for clave, valor in (("vial_ancho", 3.4), ("vial_galibo", 4.4), ("vial_carga", 19.0), ("maniobra_ancho", 4.9),
                         ("maniobra_separacion", 23.1), ("maniobra_acceso", 30.1), ("maniobra_pendiente", 10.1),
                         ("maniobra_punzonamiento", 99.0), ("maniobra_libre", "no"), ("curvas", "no")):
        assert _estados(15, **{clave: valor}).count("INCUMPLE") == 1, clave
    assert [B.separacion(h) for h in (9.1, 15, 15.1, 20, 20.1)] == [23, 23, 18, 18, 10]
    assert "INCUMPLE" in _estados(15.1) and "INCUMPLE" in _estados(20.1, maniobra_separacion=18.0)
    assert "INCUMPLE" in _estados(15, True, columna_bomba=18.0) and "INCUMPLE" not in _estados(15, True, columna_bomba=17.9)
    assert "PENDIENTE" in _estados(15, sin_salida="si") and "INCUMPLE" in _estados(15, sin_salida="si", sin_salida_maniobra="no")


def test_con_nueve_metros_no_se_exige():
    with Sesion() as s:
        edificio(s, 4)                                                    # última planta a 9,00 m
        filas = _filas(s)
        assert filas["si5_entorno"]["estado"] == filas["si5_huecos"]["estado"] == "NO APLICA"
        _declarar(s, "bomberos", forestal="si")
        assert _filas(s)["si5_entorno"]["estado"] == "REVISAR"


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_huecos_de_acceso_por_fachada(grados, origen):
    with Sesion() as s:
        e = edificio(s, 5, grados, origen)                                # última planta a 12,00 m
        filas = _filas(s)
        assert filas["si5_entorno"]["estado"] == "PENDIENTE"
        # Ventanas de 2,40 × 1,20 con alféizar 0,90 en las dos viviendas: ejes a 15 m.
        assert filas["si5_huecos"]["estado"] == "CUMPLE"
        assert [d["texto"].split(": ")[1] for d in filas["si5_huecos"]["detalle"]] == ["2 huecos de acceso"] * 4
        _declarar(s, "bomberos", **ENTORNO)
        assert _filas(s)["si5_entorno"]["estado"] == "CUMPLE"
        from arquitectura_ingecad.architectural import metadata
        for hueco in [h for h in s.entidades() if (metadata(h) or {}).get("kind") == "opening"]:
            datos = metadata(hueco)
            if datos["type"] == "window" and datos["wall_id"] == metadata(e["muros"]["sur", 12.0])["id"]:
                s.aplicar(A.EditArchitecturalCommand(hueco, {**datos, "sill": 1.21}))
        fila = _filas(s)["si5_huecos"]
        assert fila["estado"] == "INCUMPLE" and [d["estado"] for d in fila["detalle"]].count("INCUMPLE") == 1
