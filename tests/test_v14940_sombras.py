# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sombras de los huecos desde el dibujo: voladizos medidos, lamas, aletas, toldo, combinación y BALCON (v1.49.40).
import csv
import itertools
import math

import pytest

from arquitectura_ingecad import balcones as B
from arquitectura_ingecad import exchange as X
from arquitectura_ingecad import he_envolvente as HE
from arquitectura_ingecad import he_huecos
from arquitectura_ingecad import openings as OP
from arquitectura_ingecad import sombras as S
from arquitectura_ingecad import sombras_fijas as SF
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.architectural_v10 import create_opening
from arquitectura_ingecad.geom import junctions as J
from arquitectura_ingecad.geom.soldadura import es_estanco
from arquitectura_ingecad.level_layers import RouteLevels
from arquitectura_ingecad.transactions import SafeArchitecturalCommand
from tests.escenario_auditoria4 import Sesion


# --- tablas del DA DB-HE/1 ---------------------------------------------------------

def test_tabla_18_tal_cual_y_sin_conceder_lo_que_no_dice():
    assert S.factor_lamas("S", "horizontales", 30.0, 0.15, 0.12) == (0.42, "")
    assert S.factor_lamas("SO", "horizontales", 60.0, 0.15, 0.12) == (0.26, "")
    assert S.factor_lamas("O", "horizontales", 0.0, 0.15, 0.12) == (0.57, "")
    assert S.factor_lamas("E", "verticales", 0.0, 0.1, 0.1) == (0.63, "")
    assert S.factor_lamas("SO", "verticales", -60.0, 0.1, 0.1) == (0.38, "")
    # entre dos columnas, la que da menos sombra
    assert S.factor_lamas("S", "horizontales", 15.0, 0.15, 0.12)[0] == 0.49
    assert S.factor_lamas("S", "verticales", 10.0, 0.15, 0.12)[0] == 0.53
    # fuera de la tabla, al norte o con D/L > 1
    assert S.factor_lamas("S", "horizontales", 70.0, 0.15, 0.12)[0] == 1.0
    assert S.factor_lamas("N", "horizontales", 30.0, 0.15, 0.12) == (1.0, "")
    valor, motivo = S.factor_lamas("S", "horizontales", 30.0, 0.10, 0.12)
    assert valor == 1.0 and "D/L" in motivo


def test_se_toma_el_menor_y_no_se_multiplican():
    assert S.combinar({"retranqueo": 0.82, "voladizo": 0.64, "lamas": 0.42}) == (0.42, "lamas")
    assert S.combinar({"retranqueo": 1.0}) == (1.0, "retranqueo")
    assert S.combinar({}) == (1.0, "")


# --- voladizo medido ---------------------------------------------------------------

def _fachada(origen=(0.0, 0.0), grados=0.0):
    a = math.radians(grados)
    t = (math.cos(a), math.sin(a))
    return {"origen": origen, "t": t, "n": (t[1], -t[0]), "s0": 1.0, "s1": 2.2}, \
        (lambda s, d: (origen[0] + t[0] * s + t[1] * d, origen[1] + t[1] * s - t[0] * d))


def _losa(en, s0, s1, d0, d1, z, ident="l", huecos=()):
    anillos = [[en(s0, d0), en(s1, d0), en(s1, d1), en(s0, d1)], *huecos]
    return {"id": ident, "nombre": ident, "celdas": [(anillos, lambda _p, z=z: z)]}


@pytest.mark.parametrize("origen,grados", (((0.0, 0.0), 0.0), ((702345.12, 4301234.56), 33.0)))
def test_el_voladizo_se_mide_en_la_fachada(origen, grados):
    fachada, en = _fachada(origen, grados)
    balcon = _losa(en, 0.5, 3.0, -0.2, 1.1, 2.55, "balcon")
    vuelo = S.voladizo(fachada, [balcon], 2.2)
    assert vuelo["vuelo"] == pytest.approx(1.1, abs=1e-6) and vuelo["separacion"] == pytest.approx(0.35, abs=1e-6)
    # más corto que el hueco: no lo cubre
    assert S.voladizo(fachada, [_losa(en, 1.5, 3.0, -0.2, 1.1, 2.55)], 2.2) is None
    # por debajo del dintel: no es su voladizo
    assert S.voladizo(fachada, [_losa(en, 0.5, 3.0, -0.2, 1.1, 0.0)], 2.2) is None
    # el que acaba en la cara no vuela
    assert S.voladizo(fachada, [_losa(en, 0.5, 3.0, -2.0, 0.0, 2.55)], 2.2) is None
    # de dos, el más próximo; un borde en diagonal da el vuelo más corto
    lejos = _losa(en, 0.0, 4.0, -0.2, 2.0, 5.4, "alto")
    sesgada = {"id": "s", "nombre": "s", "celdas": [([[en(0.5, -0.2), en(3.0, -0.2), en(3.0, 1.4), en(0.5, 0.6)]],
                                                     lambda _p: 2.55)]}
    elegido = S.voladizo(fachada, [lejos, sesgada], 2.2)
    assert elegido["id"] == "s" and elegido["vuelo"] == pytest.approx(0.6 + 0.8 * 0.5 / 2.5, abs=1e-5)
    # un hueco en el vuelo, encima de la ventana, lo corta
    hueco = [en(1.4, 0.3), en(1.8, 0.3), en(1.8, 0.6), en(1.4, 0.6)]
    assert S.voladizo(fachada, [_losa(en, 0.5, 3.0, -0.2, 1.1, 2.55, huecos=(hueco,))], 2.2)["vuelo"] == \
        pytest.approx(0.3, abs=1e-5)


def _con_balcon(s, cota=2.7, **valores):
    pasos, datos = B.ordenes(s.d, (1.5, -0.15), (4.0, -0.15), (2.0, -3.0), {"cota": cota, **valores})
    s.h.execute(SafeArchitecturalCommand("ARQ balcón", [*pasos, RouteLevels()]))
    return datos


def _hueco_solar(s, **extra):
    modelo = HE.preparar(s.d.doc)
    registro = {**s.datos("opening")[0], "he_g_vidrio": 0.6, **extra}
    geometria = HE.contexto(registro, modelo, {"norte": 0})
    return geometria, he_huecos.factores_solares(registro, geometria)


def test_el_balcon_de_arriba_da_sombra_a_la_ventana():
    with Sesion() as s:
        muro = s.muro((0, 0), (8, 0), 0.3, 6.0, cara_exterior="derecha")
        s.aplicar(create_opening(muro, 2.0, 1.2, 0.9, 1.3, "window", face="exterior"), kind="opening")
        geometria, antes = _hueco_solar(s)
        assert "voladizo" not in geometria and antes["Fsh"] == antes["sombras"]["retranqueo"]
        _con_balcon(s)
        geometria, solar = _hueco_solar(s)
        vuelo = geometria["voladizo"]
        assert vuelo["nombre"] == "Balcón" and vuelo["vuelo"] == pytest.approx(1.0) and vuelo["separacion"] == pytest.approx(0.35)
        # tabla 16, sur, D/H = 0,27, L/H = (1,0 + retranqueo) / 1,3
        esperado = he_huecos.factor_voladizo("S", 1.0 + geometria["retranqueo"], 0.35, 1.3)
        assert solar["sombras"]["voladizo"] == esperado < antes["Fsh"]
        assert solar["Fsh"] == esperado and solar["causa"] == "voladizo"
        # lamas además: manda la que más sombra da
        _g, con_lamas = _hueco_solar(s, **SF.validar({"lamas": "horizontales", "lamas_angulo": 60.0}))
        assert con_lamas["Fsh"] == 0.26 and con_lamas["causa"] == "lamas fijas"
        s.h.undo()
        assert "voladizo" not in _hueco_solar(s)[0]


def test_el_alero_de_la_cubierta_es_un_voladizo():
    from tests.test_v14938_tejado import _casa

    with Sesion() as s:
        _casa(s, piezas=())
        fachada = next(m for e, m in ((e, metadata(e)) for e in s.de_clase("wall")) if abs(m["a"][1] - 0.15) < 1e-9
                       and abs(m["b"][1] - 0.15) < 1e-9)
        entidad = next(e for e in s.de_clase("wall") if metadata(e)["id"] == fachada["id"])
        s.aplicar(create_opening(entidad, 4.0, 1.2, 0.9, 1.2, "window", face="exterior"), kind="opening")
        modelo = HE.preparar(s.d.doc)
        registro = s.datos("opening")[0]
        muro = modelo["muros"][fachada["id"]]
        lado = "derecha" if muro["a"][0] < muro["b"][0] else "izquierda"
        vuelo = HE.voladizo_hueco(registro, muro, modelo["especificaciones"][fachada["id"]], lado, modelo["voladizos"])
        assert vuelo is not None and vuelo["vuelo"] == pytest.approx(0.5, abs=1e-6)
        assert vuelo["separacion"] == pytest.approx(2.7 - 2.1 - 0.0, abs=0.3)


# --- lamas, aletas y toldo -----------------------------------------------------------

def _muro(grados=0.0, origen=(702345.1, 4301234.5)):
    a = math.radians(grados)
    return J.Wall("m", origen, (origen[0] + 6 * math.cos(a), origen[1] + 6 * math.sin(a)), 0.3, "eje")


SOMBRAS = {"lamas": "verticales", "lamas_angulo": 30.0, "aleta_inicio": 0.4, "aleta_final": 0.3, "toldo": True}


@pytest.mark.parametrize("grados", (0.0, 33.0))
def test_solidos_cerrados_por_fuera_de_la_fachada(grados):
    hechas = 0
    for lado, lamas, angulo, tipo in itertools.product((1, -1), ("horizontales", "verticales"), (0.0, 30.0, -45.0),
                                                       ("window", "door")):
        if lamas == "horizontales" and angulo < 0:
            continue
        rec = OP.normalise({"id": "x", "type": tipo, "offset": 1.0, "sill": 0.0 if tipo == "door" else 0.4,
                            "height": 2.1 if tipo == "door" else 1.6, "width": 1.6, "side": lado,
                            **SOMBRAS, "lamas": lamas, "lamas_angulo": angulo})
        muro = _muro(grados)
        assert SF.presentes(rec) == ("lamas", "aletas", "toldo")
        for elemento in SF.presentes(rec):
            caras, _p, volumen = X._solidos(SF.piezas(muro, rec, 0.0, elemento), OP.carpentry_spec(muro, rec), 0.0)
            assert es_estanco(X._faces_json(caras))[0] and volumen > 0
            for pieza in SF.piezas(muro, rec, 0.0, elemento):
                puntos = [v for cara, _h in pieza["faces"] for v in cara] if "faces" in pieza else None
                if puntos:
                    d = [(q[0] - muro.a[0]) * muro.n[0] + (q[1] - muro.a[1]) * muro.n[1] for q in puntos]
                    assert max(d) < muro.lo - 1e-4 or min(d) > muro.hi + 1e-4
            hechas += 1
        assert len(OP.plan_symbol(muro, rec)) > len(OP.plan_symbol(muro, SF.sin_sombras(rec)))
    assert hechas == 60


def test_el_angulo_sigma_gira_en_sentido_horario():
    """Fachada al sur (normal −y): σ = 30° lleva la lama hacia el oeste, como en la tabla 18."""
    muro = J.Wall("m", (0.0, 0.0), (6.0, 0.0), 0.3, "eje")
    rec = OP.normalise({"id": "x", "type": "window", "offset": 1.0, "sill": 0.4, "height": 1.6, "width": 1.6,
                        "side": 1, "lamas": "verticales", "lamas_angulo": 30.0, "lamas_ancho": 0.2, "lamas_paso": 0.2})
    assert muro.lo < 0 and rec["side"] == 1                 # el interior arriba: la fachada da a −y
    lama = next(p for p in SF.piezas(muro, rec, 0.0, "lamas") if p["role"] == "slat")
    base = [v for v in lama["faces"][0][0]]
    a, b = max(zip(base, base[1:] + base[:1]), key=lambda lado: math.dist(lado[0][:2], lado[1][:2]))
    eje = (b[0] - a[0], b[1] - a[1])
    eje = eje if eje[1] < 0 else (-eje[0], -eje[1])        # el sentido hacia fuera
    angulo = math.degrees(math.atan2(-eje[0], -eje[1]))      # desde −y, horario visto desde arriba
    assert angulo == pytest.approx(30.0, abs=3.0)


@pytest.mark.parametrize("extra,texto", (
    ({"lamas": "horizontales", "proteccion": "contraventana"}, "contraventana"),
    ({"aleta_inicio": 0.4, "proteccion": "contraventana"}, "aletas"),
    ({"toldo": True, "proteccion": "persiana", "proteccion_cajon": "exterior"}, "cajón"),
    ({"lamas": "horizontales", "lamas_ancho": 0.4, "lamas_separacion": 0.1}, "tocan la fachada"),
    ({"lamas": "oblicuas"}, "horizontales o verticales"),
    ({"toldo": True, "curve_mode": "curva"}, "plana"),
))
def test_lo_que_no_cabe_se_rechaza(extra, texto):
    with pytest.raises(ValueError, match=texto):
        SF.validar({"type": "window", "width": 1.6, "height": 1.6, **extra})


def test_sin_elementos_el_registro_no_cambia():
    rec = OP.normalise({"type": "window", "offset": 0, "sill": 0.4, "width": 1.2, "height": 1.2, "lamas": "ninguna",
                        "aleta_inicio": 0.0, "toldo": False})
    assert not set(SF.CLAVES) & rec.keys()
    assert OP.normalise({"type": "gap", "offset": 0, "sill": 0, "width": 1, "height": 2, "toldo": True}).get("toldo") is None


def test_en_el_ifc_la_memoria_y_el_texto(tmp_path):
    from tests.test_v14934_ifc_directo import _geometria, _modelo

    with Sesion() as s:
        muro = s.muro((0, 0), (8, 0), 0.3, 3.0)
        s.aplicar(create_opening(muro, 1.0, 1.6, 0.4, 1.6, "window", **SOMBRAS), kind="opening")
        s.aplicar(create_opening(muro, 4.5, 1.6, 0.4, 1.6, "window", lamas="horizontales", lamas_angulo=30.0),
                  kind="opening")
        contrato, ifc, _avisos = _modelo(s, tmp_path / "sombras.ifc")
        _geometria(contrato, ifc)
        tipos = sorted((e.PredefinedType, e.ObjectType or "") for e in ifc.by_type("IfcShadingDevice"))
        assert tipos == [("AWNING", ""), ("JALOUSIE", ""), ("JALOUSIE", ""), ("USERDEFINED", "Aletas")]
        ventana = next(o for o in s.datos("opening") if o.get("toldo"))
        assert ventana["he_proteccion"] == "otra"
        elementos = {e["id"]: e for e in contrato["elements"]}
        assert elementos[ventana["id"] + "-lamas"]["host"] == ventana["id"]
        assert "Lamas fijas verticales" in elementos[ventana["id"] + "-lamas"]["psets"]["ARQ_IngeCAD"]["Descripcion"]
        from arquitectura_ingecad.memoria_modelo import leer

        definiciones = [p["definicion"].get("sombras") for p in leer(s.d.doc)]
        assert sum(bool(d) for d in definiciones) == 2 and definiciones[0] != definiciones[1]


def test_la_ficha_los_lee():
    from PySide6.QtWidgets import QApplication

    from arquitectura_ingecad.bim_dialogs import carpentry_form

    app = QApplication.instance() or QApplication([])
    registro = OP.normalise({"id": "x", "type": "window", "offset": 1.0, "sill": 0.4, "height": 1.6, "width": 1.6,
                             **SOMBRAS})
    ficha, leer = carpentry_form(type("C", (), {"services": None})(), registro)
    valores = OP.normalise({**registro, **leer()})
    assert {c: valores[c] for c in ("lamas", "lamas_angulo", "aleta_inicio", "toldo")} == \
        {"lamas": "verticales", "lamas_angulo": 30.0, "aleta_inicio": 0.4, "toldo": True}
    ficha._arq["toldo"].setChecked(False)
    ficha._arq["lamas"].setCurrentIndex(ficha._arq["lamas"].findData("ninguna"))
    valores = OP.normalise({**registro, **leer()})
    assert SF.presentes(valores) == ("aletas",)
    assert not ficha.grab().isNull()
    app.processEvents()


def test_por_texto_se_piden_y_se_quitan():
    from arquitectura_ingecad.linea_fichas import normalizar_carpinteria

    datos = {"type": "window", "leaves": 2, "frame_width": 0.05, "height": 1.6, "sill": 0.4, "width": 1.6,
             "operation": "SIDEHUNG", **SF.DEFECTOS, "lamas": "horizontales"}
    salida = normalizar_carpinteria(datos)
    assert salida["lamas"] == "horizontales"
    sin = normalizar_carpinteria({**datos, "lamas": "ninguna"})
    assert not set(SF.CLAVES) & sin.keys()


# --- BALCON y el listado --------------------------------------------------------------

def test_balcon_con_barandilla_en_un_deshacer():
    with Sesion() as s:
        s.muro((0, 0), (8, 0), 0.3, 6.0, cara_exterior="derecha")
        antes = s.foto()
        _con_balcon(s)
        (losa,) = s.datos("slab")
        defensas = [m for m in s.datos("wall") if m.get("wall_category") == "defensa"]
        assert losa["slab_kind"] == "balcon" and len(defensas) == 3
        assert losa["base"] + losa["thickness"] == pytest.approx(2.7)
        assert all(m["base"] == pytest.approx(2.7) for m in defensas)
        ys = [p[1] for p in losa["outer"]]
        assert min(ys) == pytest.approx(-1.15) and max(ys) == pytest.approx(-0.15)
        s.h.undo()
        assert s.foto() == antes
        with pytest.raises(ValueError, match="lado"):
            B.trazado((0, 0), (2, 0), (1, 0), 1.0)
        _con_balcon(s, barandilla="ninguna")
        assert not [m for m in s.datos("wall") if m.get("wall_category") == "defensa"]


def test_el_listado_dice_de_donde_sale_la_sombra(tmp_path):
    with Sesion() as s:
        muro = s.muro((0, 0), (8, 0), 0.3, 6.0, cara_exterior="derecha")
        s.aplicar(create_opening(muro, 2.0, 1.2, 0.9, 1.3, "window", face="exterior", he_g_vidrio=0.6), kind="opening")
        _con_balcon(s)
        ruta = tmp_path / "envolvente.csv"
        HE.escribir_csv(s.d.doc, ruta)
        texto = ruta.read_text(encoding="utf-8-sig")
        filas = list(csv.DictReader(texto.splitlines(), delimiter=";"))
        (fila,) = [f for f in filas if f["tipo"] == "window"]
        assert fila["Fsh_causa"] == "voladizo" and fila["voladizo_de"] == "Balcón"
        assert float(fila["voladizo_D_m"].replace(",", ".")) == pytest.approx(0.35)


def test_la_orden_balcon_por_texto():
    from arquitectura_ingecad.balcon_tools import BalconTexto

    with Sesion() as s:
        s.muro((0, 0), (8, 0), 0.3, 6.0)
        mensajes, avisos = [], []
        ctx = type("Ctx", (), {"document": s.d, "execute": s.h.execute, "echo": avisos.append,
                               "prompt": mensajes.append, "set_prompt": mensajes.append, "finish": lambda self=None: None,
                               "services": None})()
        herramienta = BalconTexto(ctx)
        herramienta.valores = B.normalizar({"vuelo": 0.8})
        herramienta.documento = s.d
        herramienta.puntos = []
        for punto in ((1.0, -0.15), (3.0, -0.15)):
            herramienta.on_point(punto)
        assert len(herramienta.preview_segments((2.0, -2.0))) == 4
        herramienta.on_point((2.0, -2.0))
        (losa,) = s.datos("slab")
        assert min(p[1] for p in losa["outer"]) == pytest.approx(-0.95)
        assert any("Balcón: vuelo 0,80" in a for a in avisos)
