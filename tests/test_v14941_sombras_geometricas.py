# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sombra geométrica de los huecos con el clima de referencia, obstáculos remotos y doble carpintería (v1.49.41).
import csv
import itertools
import math

import pytest

from arquitectura_ingecad import clima_referencia as CR
from arquitectura_ingecad import doble as DB
from arquitectura_ingecad import exchange as X
from arquitectura_ingecad import he_envolvente as HE
from arquitectura_ingecad import he_huecos
from arquitectura_ingecad import obstaculos as O
from arquitectura_ingecad import openings as OP
from arquitectura_ingecad import sombras_geom as G
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.architectural_v10 import create_opening
from arquitectura_ingecad.geom import junctions as J
from arquitectura_ingecad.geom.soldadura import es_estanco
from arquitectura_ingecad.transactions import SafeArchitecturalCommand
from tests.clima_sintetico import carpeta, sintetico
from tests.escenario_auditoria4 import Sesion
from tests.test_v14940_sombras import _con_balcon

GENERAL = {"norte": 0, "zona_cte": "C", "severidad_verano": 3,
           "emplazamiento": {"provincia": "Madrid", "municipio": "", "altitud": None, "origen_zona": ""}}


@pytest.fixture(scope="module")
def julio():
    return G.leer_met(sintetico(40.0), "sintetico.met")


@pytest.fixture
def climas(tmp_path, monkeypatch):
    return carpeta(tmp_path, monkeypatch)


def _caja(x0, x1, y0, y1, z0, z1):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    caras = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return [[v[i] for i in c] for c in caras]


def _grupo(nombre, caja):
    return (nombre, nombre, [c for cara in _caja(*caja) for c in G.celdas_convexas({"outer": cara, "holes": []})])


# Ventana al sur de 1,2 × 1,3 en el plano y = 0, con el exterior hacia −y.
VENTANA = G.Hueco((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0), 1.2, 1.3)
VOLADIZO = _grupo("voladizo", (-0.5, 1.7, -1.0, 0.0, 2.4, 2.6))
ALETA = _grupo("aleta", (-0.1, 0.0, -0.6, 0.0, 0.9, 2.4))


# --- el clima ----------------------------------------------------------------------------

def test_leer_met_solo_julio_y_completo(julio):
    assert len(julio["horas"]) == 744 and julio["nombre"] == "C3_peninsula"
    assert {h[0] for h in julio["horas"]} == set(range(1, 32))
    with pytest.raises(ValueError, match="julio"):
        G.leer_met("\n".join(sintetico().splitlines()[:5000]))
    with pytest.raises(ValueError):
        G.leer_met("C3_peninsula\n40 -3 600 15\n7 1 1 25 10 abc")


def test_el_sol_al_sur_a_mediodia_y_el_norte_lo_gira():
    assert G.hacia_el_sol(0.0, 30.0) == pytest.approx((0.0, -0.5, math.cos(math.radians(30))), abs=1e-12)
    # azimut negativo hacia el este (DOC-DB-HE-0): por la mañana el sol está al este, +x
    assert G.hacia_el_sol(-90.0, 90.0)[0] == pytest.approx(1.0)
    girado = G.hacia_el_sol(0.0, 30.0, 90.0)
    assert girado[:2] == pytest.approx((-0.5, 0.0), abs=1e-12)


def test_elegir_la_carpeta_e_identificar_el_clima(tmp_path, monkeypatch):
    destino = carpeta(tmp_path, monkeypatch)
    assert CR.carpeta() == str(destino.resolve())
    assert CR.identificador(GENERAL) == "c3_peninsula"
    assert CR.identificador({**GENERAL, "emplazamiento": {"provincia": "Palmas, Las"}}) == "c3_canarias"
    assert len(CR.clima(GENERAL)["horas"]) == 744
    with pytest.raises(ValueError, match="D3 de la península"):
        CR.clima({**GENERAL, "zona_cte": "D"})
    with pytest.raises(ValueError, match="sin fijar"):
        CR.identificador({"norte": 0})
    with pytest.raises(ValueError, match=".MET"):
        CR.elegir(tmp_path / "vacia")


# --- la unión, no el producto ni el menor --------------------------------------------------------

def test_sin_nada_que_tape_es_uno(julio):
    assert G.factor(VENTANA, [], julio)["Fsh"] == pytest.approx(1.0)


def test_la_sombra_de_varios_es_la_de_su_union(julio):
    solo_v = G.factor(VENTANA, [VOLADIZO], julio)["Fsh"]
    solo_a = G.factor(VENTANA, [ALETA], julio)["Fsh"]
    juntos = G.factor(VENTANA, [VOLADIZO, ALETA], julio)
    assert juntos["Fsh"] < min(solo_v, solo_a) < 1.0
    # lo que tapan los dos a la vez no se cuenta dos veces: más que el producto
    assert juntos["Fsh"] > solo_v * solo_a - 0.05
    assert juntos["por_elemento"] == {"voladizo": pytest.approx(solo_v), "aleta": pytest.approx(solo_a)}
    # el mismo voladizo repetido no da más sombra
    assert G.factor(VENTANA, [VOLADIZO, ("otro", "otro", VOLADIZO[2])], julio)["Fsh"] == pytest.approx(solo_v)


def test_la_sombra_de_la_superficie_del_hueco():
    """Sol a 45° de frente: un voladizo de 1 m a 0,2 m sobre el hueco tapa 0,8 m de 1,3."""
    s = (0.0, -math.cos(math.radians(45)), math.sin(math.radians(45)))
    voladizo = _grupo("v", (-5.0, 6.0, -1.0, 0.0, 2.5, 2.6))
    fraccion, solos = G.soleado(VENTANA, [voladizo], s)
    assert fraccion == pytest.approx(1 - 0.8 / 1.3) and solos["v"] == pytest.approx(fraccion)


def test_el_perfil_de_obstruccion(julio):
    filas = dict(G.perfil(VENTANA, [_grupo("vecino", (-20.0, 20.0, -12.0, -10.0, 0.0, 11.65))]))
    assert filas[5.0] == pytest.approx(math.degrees(math.atan2(10.0, 10.0 / math.cos(math.radians(5)))), abs=1.5)
    assert min(filas) == -85 and max(filas) == 85 and len(filas) == 18


# --- el modelo: jambas y dintel, toldo, coordenadas -----------------------------------------------

def _fsh(s, general=None, **valores):
    modelo = HE.preparar(s.d.doc)
    registro = {**s.datos("opening")[0], "he_g_vidrio": 0.6, **valores}
    geometria = HE.contexto(registro, modelo, general or GENERAL)
    return geometria, he_huecos.factores_solares(registro, geometria)


@pytest.mark.usefixtures("climas")
def test_jambas_y_dintel_segun_el_espesor_y_la_posicion():
    resultados = {}
    for espesor, cara in itertools.product((0.25, 0.45), ("exterior", "interior")):
        with Sesion() as s:
            muro = s.muro((0, 0), (8, 0), espesor, 3.0, cara_exterior="derecha")
            s.aplicar(create_opening(muro, 2.0, 1.2, 0.9, 1.3, "window", face=cara), kind="opening")
            geometria, solares = _fsh(s)
            resultados[espesor, cara] = geometria["sombra"]["Fsh"]
            assert solares["causa"] == "cálculo geométrico"
            if cara == "interior":
                assert "Jambas y dintel" in geometria["sombra"]["nombres"].values()
    assert resultados[0.45, "interior"] < resultados[0.25, "interior"] < resultados[0.25, "exterior"]
    assert resultados[0.45, "exterior"] == pytest.approx(resultados[0.25, "exterior"], abs=0.02)


@pytest.mark.usefixtures("climas")
def test_el_toldo_es_movil_y_no_entra_en_la_sombra():
    with Sesion() as s:
        muro = s.muro((0, 0), (8, 0), 0.3, 3.0, cara_exterior="derecha")
        s.aplicar(create_opening(muro, 2.0, 1.2, 0.9, 1.3, "window", face="exterior", toldo=True,
                                 aleta_inicio=0.5), kind="opening")
        sombra = _fsh(s)[0]["sombra"]
        assert any("Aletas" in n for n in sombra["nombres"].values()) and not any("oldo" in n for n in sombra["nombres"].values())
        assert s.datos("opening")[0]["he_proteccion"] == "otra"


@pytest.mark.usefixtures("climas")
@pytest.mark.parametrize("grados", (0.0, 30.0))
def test_lejos_del_origen_y_girado_da_lo_mismo(grados):
    def calcula(origen, angulo):
        c, s_ = math.cos(math.radians(angulo)), math.sin(math.radians(angulo))
        punto = lambda x, y: (origen[0] + c * x - s_ * y, origen[1] + s_ * x + c * y)
        with Sesion() as s:
            muro = s.muro(punto(0, 0), punto(8, 0), 0.3, 6.0, cara_exterior="derecha")
            s.aplicar(create_opening(muro, 2.0, 1.2, 0.9, 1.3, "window", face="exterior", aleta_inicio=0.5),
                      kind="opening")
            geometria, _ = _fsh(s, {**GENERAL, "norte": -angulo})
            return geometria["orientacion"], geometria["sombra"]["Fsh"]

    base = calcula((0.0, 0.0), 0.0)
    otro = calcula((702345.1, 4301234.5), grados)
    assert otro[0] == base[0] == "S" and otro[1] == pytest.approx(base[1], abs=1e-6)


def test_sin_clima_se_usan_las_tablas_y_se_dice_por_que(tmp_path, monkeypatch):
    monkeypatch.setenv("ARQ_CONFIG_CLIMAS", str(tmp_path / "no.json"))
    with Sesion() as s:
        muro = s.muro((0, 0), (8, 0), 0.3, 6.0, cara_exterior="derecha")
        s.aplicar(create_opening(muro, 2.0, 1.2, 0.9, 1.3, "window", face="exterior"), kind="opening")
        _con_balcon(s)
        geometria, solares = _fsh(s)
        assert "sombra" not in geometria and "BIBLIOTECAHE climas" in geometria["motivo_clima"]
        assert solares["causa"] == "voladizo"


# --- obstáculos remotos ----------------------------------------------------------------------

def _obstaculo(s, puntos, **valores):
    from core.layers import NewLayerCommand

    s.h.execute(SafeArchitecturalCommand("ARQ obstáculos", [NewLayerCommand(O.LAYER, color=8),
                                                            O.crear(puntos, valores)]))


@pytest.mark.usefixtures("climas")
def test_el_edificio_de_enfrente_da_sombra_y_va_al_ifc(tmp_path):
    from tests.test_v14934_ifc_directo import _geometria, _modelo

    with Sesion() as s:
        muro = s.muro((0, 0), (8, 0), 0.3, 3.0, cara_exterior="derecha")
        s.aplicar(create_opening(muro, 2.0, 1.2, 0.9, 1.3, "window", face="exterior"), kind="opening")
        antes = _fsh(s)[0]["sombra"]["Fsh"]
        _obstaculo(s, [(-10, -12), (20, -12), (20, -20), (-10, -20)], height=12.0, name="Bloque de enfrente")
        sombra = _fsh(s)[0]["sombra"]
        assert sombra["Fsh"] < antes - 0.1
        assert "Bloque de enfrente" in sombra["nombres"].values()
        contrato, ifc, _avisos = _modelo(s, tmp_path / "obstaculo.ifc")
        _geometria(contrato, ifc)
        (elemento,) = [e for e in contrato["elements"] if e["params"].get("shading_kind") == "obstaculo"]
        assert es_estanco(elemento["faces"])[0] and elemento["volume"] == pytest.approx(30 * 8 * 12)
        (dispositivo,) = [e for e in ifc.by_type("IfcShadingDevice") if e.ObjectType == "Obstáculo remoto"]
        assert dispositivo.PredefinedType == "USERDEFINED"
        # el perfil para los programas de certificación
        ruta = tmp_path / "perfiles.csv"
        HE.escribir_perfiles(s.d.doc, ruta)
        filas = list(csv.DictReader(ruta.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
        frente = next(f for f in filas if f["azimut_relativo"] == "5.0")
        assert frente["azimut_desde_sur"] == "5.0" and float(frente["elevacion"]) > 20
        # una ventana al sur: a su derecha, mirando afuera, está el oeste (positivo, como el .MET)
        assert frente["azimut_desde_norte"] == "185.0"


def test_el_obstaculo_pide_un_contorno_cerrado():
    import ezdxf

    msp = ezdxf.new().modelspace()
    with pytest.raises(ValueError, match="cerrada"):
        O.contorno(msp.add_lwpolyline([(0, 0), (1, 0), (1, 1)]))
    with pytest.raises(ValueError, match="arcos"):
        O.contorno(msp.add_lwpolyline([(0, 0, 0, 0, 0.5), (1, 0), (1, 1)], close=True))
    from arquitectura_ingecad.geom import polygon as P

    assert P.area(O.contorno(msp.add_lwpolyline([(0, 0), (0, 1), (1, 1), (1, 0)], close=True))) == pytest.approx(1.0)
    with pytest.raises(ValueError, match="height"):
        O.normalizar({"height": 0.0})


def test_la_orden_por_texto_convierte_y_borra_la_polilinea():
    from arquitectura_ingecad.obstaculo_tools import ObstaculoTexto

    with Sesion() as s:
        s.muro((0, 0), (8, 0), 0.3, 3.0)
        poli = s.d.doc.modelspace().add_lwpolyline([(0, -10), (8, -10), (8, -14), (0, -14)], close=True)
        avisos = []
        ctx = type("Ctx", (), {"document": s.d, "execute": s.h.execute, "echo": avisos.append,
                               "prompt": avisos.append, "set_prompt": avisos.append,
                               "finish": lambda self=None: None, "services": None})()
        herramienta = ObstaculoTexto(ctx)
        herramienta.documento = s.d
        herramienta.valores = O.normalizar({"height": 9.0})
        herramienta.on_selection([poli])
        (obstaculo,) = [e for e in s.d.doc.modelspace() if (metadata(e) or {}).get("kind") == O.KIND]
        assert O.leer(obstaculo)["height"] == 9.0 and poli.dxf.handle not in {e.dxf.handle for e in s.d.doc.modelspace()}
        assert any("1 obstáculo" in a for a in avisos)
        s.h.undo()
        assert poli.dxf.handle in {e.dxf.handle for e in s.d.doc.modelspace()}


# --- doble carpintería ------------------------------------------------------------------------

DOBLE = {"doble": True, "doble_operation": "SLIDING", "doble_leaves": 2}


@pytest.mark.parametrize("grados", (0.0, 37.0))
def test_doble_carpinteria_cerrada_y_en_la_cara_exterior(grados):
    c, s_ = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    muro = J.Wall("m", (702345.1, 4301234.5), (702345.1 + 6 * c, 4301234.5 + 6 * s_), 0.3, "eje")
    hechas = 0
    for tipo, lado, apertura in itertools.product(("window", "door"), (1, -1), ("SLIDING", "SIDEHUNG", "FIXED")):
        rec = OP.normalise({"id": "x", "type": tipo, "offset": 1.0, "sill": 0.0 if tipo == "door" else 0.9,
                            "height": 2.1 if tipo == "door" else 1.2, "width": 1.4, "side": lado, "face": "interior",
                            "frame_depth": 0.07, **DOBLE, "doble_operation": apertura})
        DB.comprobar_sitio(muro, rec)
        segunda = DB.segunda(rec)
        caras, _p, volumen = X._solidos(OP.carpentry_parts(muro, segunda, 0.0), OP.carpentry_spec(muro, rec), 0.0)
        assert es_estanco(X._faces_json(caras))[0] and volumen > 0
        f0, f1 = OP.frame_band(muro, OP.normalise(segunda))
        exterior = muro.lo if lado > 0 else muro.hi
        assert min(abs(f0 - exterior), abs(f1 - exterior)) < 1e-9
        assert len(OP.plan_symbol(muro, rec)) > len(OP.plan_symbol(muro, DB.sin_doble(rec)))
        hechas += 1
    assert hechas == 12


def test_doble_carpinteria_que_no_cabe():
    muro = J.Wall("m", (0, 0), (6, 0), 0.12, "eje")
    rec = OP.normalise({"id": "x", "type": "window", "offset": 1, "sill": 0.9, "height": 1.2, "width": 1.4,
                        "face": "centrada", "frame_depth": 0.07, **DOBLE})
    with pytest.raises(ValueError, match="No caben"):
        DB.comprobar_sitio(muro, rec)
    with pytest.raises(ValueError, match="persiana"):
        DB.validar({"type": "window", **DOBLE, "proteccion": "persiana"})
    with pytest.raises(ValueError, match="hojas"):
        DB.validar({"type": "window", **DOBLE, "doble_leaves": 6})


def test_u_de_la_doble_ventana_iso_10077():
    # U1 = U2 = 5,7 (vidrio sencillo), cámara de 0,17 m²K/W
    assert DB.u_conjunto(5.7, 5.7, 0.17) == pytest.approx(1 / (2 / 5.7 - 0.13 + 0.17 - 0.04))
    assert DB.u_conjunto(5.7, None, 0.17) is None
    registro = {"type": "window", **DOBLE, "he_uh": 5.7}
    assert he_huecos.uh_efectiva(registro)[0] is None
    assert "Rs" in he_huecos.uh_efectiva(registro)[1]
    assert he_huecos.uh_efectiva({**registro, "doble_uh": 5.7, "doble_rs": 0.17})[0] == pytest.approx(2.85, abs=0.01)
    assert he_huecos.uh_efectiva({"type": "window", "he_uh": 2.0})[0] == 2.0


def test_doble_carpinteria_en_el_ifc_la_memoria_y_el_texto(tmp_path):
    from arquitectura_ingecad.linea_fichas import normalizar_carpinteria
    from arquitectura_ingecad.memoria_modelo import leer
    from tests.test_v14934_ifc_directo import _geometria, _modelo

    with Sesion() as s:
        muro = s.muro((0, 0), (8, 0), 0.3, 3.0, cara_exterior="derecha")
        s.aplicar(create_opening(muro, 2.0, 1.2, 0.9, 1.3, "window", face="interior", frame_depth=0.07, **DOBLE),
                  kind="opening")
        contrato, ifc, avisos = _modelo(s, tmp_path / "doble.ifc")
        _geometria(contrato, ifc)
        assert not [a for a in avisos if "caben" in a]
        ventanas = ifc.by_type("IfcWindow")
        assert len(ventanas) == 2
        huecos = {r.RelatingOpeningElement.id() for r in ifc.by_type("IfcRelFillsElement")}
        assert len(huecos) == 1
        (registro,) = s.datos("opening")
        (definicion,) = [p["definicion"] for p in leer(s.d.doc)]
        assert definicion["doble"]["doble_operation"] == "SLIDING"
    datos = {"type": "window", "leaves": 2, "frame_width": 0.05, "height": 1.2, "sill": 0.9, "width": 1.2,
             "operation": "SIDEHUNG", **DB.DEFECTOS, **DOBLE}
    assert normalizar_carpinteria(datos)["doble"] is True
    sin = normalizar_carpinteria({**datos, "doble": False})
    assert sin["doble"] is False and not (set(DB.CLAVES) - {"doble"}) & sin.keys()
    assert registro["doble_leaves"] == 2


def test_la_ficha_lee_la_doble_carpinteria():
    from PySide6.QtWidgets import QApplication

    from arquitectura_ingecad.bim_dialogs import carpentry_form

    app = QApplication.instance() or QApplication([])
    registro = OP.normalise({"id": "x", "type": "window", "offset": 1.0, "sill": 0.9, "height": 1.2, "width": 1.2,
                             **DOBLE, "doble_uh": 5.7})
    ficha, leer = carpentry_form(type("C", (), {"services": None})(), registro)
    valores = OP.normalise({**registro, **leer()})
    assert valores["doble"] and valores["doble_uh"] == 5.7 and valores["doble_rs"] is None
    ficha._arq["doble"].setChecked(False)
    assert not DB.tiene(OP.normalise({**registro, **leer()}))
    assert not ficha.grab().isNull()
    app.processEvents()


@pytest.mark.usefixtures("climas")
def test_una_puerta_ciega_no_rompe_los_perfiles(tmp_path):
    with Sesion() as s:
        muro = s.muro((0, 0), (8, 0), 0.3, 3.0, cara_exterior="derecha")
        s.aplicar(create_opening(muro, 1.0, 0.9, 0.0, 2.1, "door"), kind="opening")
        s.aplicar(create_opening(muro, 4.0, 1.2, 0.9, 1.3, "window"), kind="opening")
        HE.escribir_perfiles(s.d.doc, tmp_path / "perfiles.csv")
        HE.escribir_csv(s.d.doc, tmp_path / "envolvente.csv")
        filas = list(csv.DictReader((tmp_path / "perfiles.csv").read_text(encoding="utf-8-sig").splitlines(),
                                    delimiter=";"))
        assert len({f["id"] for f in filas}) == 1 and len(filas) == 18


# --- v1.49.42: los nombres oficiales de los climas y el obstáculo en la parcela -----------

@pytest.mark.parametrize("fichero,general,esperado", (
    ("zonaC3.met", GENERAL, "zonac3.met"),
    ("zonaC3c.met", {**GENERAL, "emplazamiento": {"provincia": "Palmas, Las"}}, "zonac3c.met"),
    ("zonaAlfa1c.met", {**GENERAL, "zona_cte": "alfa", "severidad_verano": 1,
                        "emplazamiento": {"provincia": "Santa Cruz de Tenerife"}}, "zonaalfa1c.met"),
))
def test_los_climas_oficiales_por_su_nombre(tmp_path, monkeypatch, fichero, general, esperado):
    destino = tmp_path / "met"
    destino.mkdir()
    for nombre in ("zonaC3.met", "zonaC3c.met", "zonaAlfa1c.met", "zonaD3.met"):
        (destino / nombre).write_text(sintetico(40.0, nombre).replace("\n", "\r\n"), encoding="latin-1")
    (destino / "leeme.txt").write_text("Archivos climáticos", encoding="latin-1")
    monkeypatch.setenv("ARQ_CONFIG_CLIMAS", str(tmp_path / "climas.json"))
    assert len(CR.elegir(destino)) == 4
    assert CR.clima(general)["nombre"].casefold() == esperado
    with pytest.raises(ValueError, match="E1"):
        CR.clima({**GENERAL, "zona_cte": "E", "severidad_verano": 1})


def test_el_obstaculo_cuelga_de_la_parcela(tmp_path):
    from tests.test_v14934_ifc_directo import _modelo

    with Sesion() as s:
        s.muro((0, 0), (8, 0), 0.3, 3.0, cara_exterior="derecha")
        _obstaculo(s, [(-10, -12), (20, -12), (20, -20), (-10, -20)], height=12.0, name="Bloque de enfrente")
        _contrato, ifc, _avisos = _modelo(s, tmp_path / "parcela.ifc")
        (obstaculo,) = [e for e in ifc.by_type("IfcShadingDevice") if e.ObjectType == "Obstáculo remoto"]
        (contenedor,) = [r.RelatingStructure for r in obstaculo.ContainedInStructure]
        assert contenedor.is_a("IfcSite")
        muro = ifc.by_type("IfcWall")[0]
        assert muro.ContainedInStructure[0].RelatingStructure.is_a("IfcBuildingStorey")
