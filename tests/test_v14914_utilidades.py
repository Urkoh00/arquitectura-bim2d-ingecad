# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: submenú Utilidades: FORMATO (hoja DIN a escala) y SOLAR (triangulación con cinta).
import math

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo
from tests.test_fichas_tipos_usos import qapp  # noqa: F401  (fixture)
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session

cargar_perfil()
H = modulo("hojas")
TR = modulo("triangulacion")


def _herramienta(s, nombre):
    from tools.base import ToolContext

    ctx = ToolContext(execute=s.history.execute, prompt=s.out.append, echo=s.out.append,
                      finish=lambda: s.out.append("<fin>"), services=s.services,
                      undo_last=s.history.undo)
    t = s.plugin.tools[nombre](ctx)
    t.start()
    return t


def _capa(s, capa, tipo=None):
    return [e for e in s.document.doc.modelspace()
            if e.dxf.layer == capa and (tipo is None or e.dxftype() == tipo)]


# --- FORMATO ------------------------------------------------------------------------------

def test_hoja_a_escala_como_la_rutina_original():
    # A3 a 1:500 (rutina FP: 0,420 × 0,297 m por la escala) desde la esquina
    datos = {"formato": "A3", "orientacion": "Horizontal", "escala": 500, "recuadro": False, "rotulo": False}
    hoja = H.hoja(datos, (1000.0, 2000.0))
    assert hoja["contorno"] == [(1000.0, 2000.0), (1210.0, 2000.0), (1210.0, 2148.5), (1000.0, 2148.5)]
    # A4 vertical; girado 90° equivale a la opción «Cambiar posición» de la rutina
    a4 = dict(datos, formato="A4", orientacion="Vertical", escala=100)
    assert H.papel(H.normalizar(a4)) == (210.0, 297.0)
    girada = H.hoja(a4, (0.0, 0.0), 90.0)["contorno"]
    assert girada[1] == pytest.approx((0.0, 21.0)) and girada[2] == pytest.approx((-29.7, 21.0))


def test_centro_recuadro_iso_y_rotulo():
    datos = {"formato": "A1", "orientacion": "Horizontal", "escala": 1000, "referencia": "Centro"}
    hoja = H.hoja(datos, (0.0, 0.0))
    assert hoja["contorno"][0] == pytest.approx((-420.5, -297.0))
    assert hoja["contorno"][2] == pytest.approx((420.5, 297.0))
    # 20 mm a la izquierda y 10 mm el resto, a 1:1000
    assert hoja["recuadro"][0] == pytest.approx((-400.5, -287.0))
    assert hoja["recuadro"][2] == pytest.approx((410.5, 287.0))
    texto, _posicion, altura, _giro = hoja["rotulo"]
    assert texto == "A1 · E 1:1000" and altura == pytest.approx(3.5)


def test_personalizada_y_datos_no_validos():
    libre = H.hoja({"formato": H.PERSONALIZADO, "ancho": 300, "alto": 200, "escala": 200,
                    "rotulo": True}, (0, 0))
    assert libre["ancho"] == pytest.approx(60.0) and libre["alto"] == pytest.approx(40.0)
    assert libre["rotulo"][0].startswith("300 × 200 mm")
    for malo in ({"escala": 0}, {"escala": "x"}, {"formato": "B5"}, {"escala": float("inf")}):
        with pytest.raises(ValueError):
            H.normalizar(malo)


def test_formato_dibuja_varias_hojas_y_cada_una_se_deshace(plugin):
    s = Session(plugin)
    t = _herramienta(s, "FORMATO")
    t.datos = H.normalizar({"formato": "A3", "escala": 500})
    assert len(t.preview_segments((0.0, 0.0))) == 8          # hoja y recuadro siguen al cursor
    t.on_point((0.0, 0.0))
    giro = t.preview_segments((0.0, 10.0))                   # el giro sigue al ratón
    assert giro[0][1] == pytest.approx((0.0, 210.0))
    t.on_enter()                                             # Intro: sin giro
    t.on_point((300.0, 0.0))
    assert t.on_option("90") is True
    contornos = _capa(s, "ARQ-FORMATO", "LWPOLYLINE")
    assert len(contornos) == 4 and len(_capa(s, "ARQ-FORMATO", "TEXT")) == 2
    assert s.document.doc.layers.get("ARQ-FORMATO").dxf.color == 22
    s.history.undo()
    assert len(_capa(s, "ARQ-FORMATO")) == 3
    s.history.undo()
    assert not _capa(s, "ARQ-FORMATO") and "ARQ-FORMATO" not in s.document.doc.layers
    s.history.redo()
    assert len(_capa(s, "ARQ-FORMATO")) == 3
    t.on_enter()
    assert s.out[-1] == "<fin>"


def test_formato_opciones_en_la_linea(plugin):
    s = Session(plugin)
    t = _herramienta(s, "FORMATO")
    respuestas = iter(["A0"])
    object.__setattr__(t.ctx, "ask_choice", lambda *_a, **_k: next(respuestas))
    object.__setattr__(t.ctx, "ask_text", lambda *_a, **_k: "2000")
    assert t.on_option("F") and t.datos["formato"] == "A0" and t.datos["orientacion"] == "Horizontal"
    assert t.on_option("e") and t.datos["escala"] == 2000.0
    assert t.on_option("O") and t.datos["orientacion"] == "Vertical"
    assert t.on_option("R") and t.datos["referencia"] == "Centro"
    assert t.on_option("M") and t.datos["recuadro"] is False
    assert t.on_option("T") and t.datos["rotulo"] is False
    assert t.on_option("zzz") is False
    # las opciones se recuerdan en el dibujo para la siguiente vez
    assert _herramienta(s, "FORMATO").datos["escala"] == 2000.0


def test_ficha_de_formato(plugin, qapp, monkeypatch):
    s = Session(plugin)
    U = modulo("utilidades_tools")
    dlg, leer = U.formulario_hoja(None, H.POR_DEFECTO)
    c = dlg._arq
    c["formato"].setCurrentIndex(c["formato"].findData("A4"))
    assert c["orientacion"]["Vertical"].isChecked()
    c["escala"].setCurrentText("250")
    assert "52.50 × 74.25 m" in c["medida"].text()
    c["escala"].setCurrentText("cero")
    assert "escriba un número" in c["medida"].text()
    c["escala"].setCurrentText("250")
    c["formato"].setCurrentIndex(c["formato"].findData(H.PERSONALIZADO))
    assert c["ancho"].isEnabled()
    datos = leer()
    assert datos["formato"] == H.PERSONALIZADO and datos["escala"] == 250.0
    # la orden usa la ficha cuando hay ventana
    from tests.escenarios_r27 import modulo as del_plugin

    monkeypatch.setattr(del_plugin(plugin, "bim_dialogs"), "available", lambda ctx: True)
    monkeypatch.setattr(del_plugin(plugin, "utilidades_tools"), "formulario_hoja", lambda ctx, d: (type("D", (), {"exec": lambda self: 0})(), leer))
    _herramienta(s, "FORMATO")
    assert s.out[-1] == "<fin>"                              # ficha cancelada: no hace nada


# --- SOLAR --------------------------------------------------------------------------------

def test_tercer_vertice_superficie_y_angulos():
    c = TR.tercer_vertice((0.0, 0.0), (4.0, 0.0), 5.0, 3.0, True)
    assert c == pytest.approx((4.0, 3.0))
    assert TR.tercer_vertice((0.0, 0.0), (4.0, 0.0), 5.0, 3.0, False) == pytest.approx((4.0, -3.0))
    assert TR.superficie(4.0, 5.0, 3.0) == pytest.approx(6.0)
    en_a, en_b, en_c = TR.angulos(4.0, 5.0, 3.0)
    assert en_b == pytest.approx(90.0) and en_a + en_b + en_c == pytest.approx(180.0)
    # lejos del origen (coordenadas UTM) sin pérdida
    lejos = TR.tercer_vertice((700000.0, 4400000.0), (700004.0, 4400000.0), 5.0, 3.0, True)
    assert lejos == pytest.approx((700004.0, 4400003.0), abs=1e-9)


def test_triangulacion_erronea_y_mal_condicionada():
    with pytest.raises(ValueError, match="errónea"):
        TR.validar(10.0, 3.0, 4.0)
    with pytest.raises(ValueError):
        TR.validar(10.0, 0.0, 12.0)
    agudo = TR.triangulo((0, 0), (10, 0), 5.05, 5.05)
    assert agudo["avisos"] and "mal condicionado" in agudo["avisos"][0]
    assert not TR.triangulo((0, 0), (4, 0), 4.0, 4.0)["avisos"]


def test_control_y_rotulos_legibles():
    bien = TR.control((0, 0), (3, 4), 5.02)
    assert bien["correcta"] and bien["diferencia"] == pytest.approx(-0.02)
    mal = TR.control((0, 0), (30, 40), 49.0)
    assert not mal["correcta"] and mal["admisible"] == pytest.approx(0.49)
    assert TR.giro_legible((5, 0), (0, 0)) == pytest.approx(0.0)
    assert TR.giro_legible((0, 5), (0, 0)) == pytest.approx(90.0)
    posicion, giro = TR.rotulo_lado((0, 0), (4, 0), (2, 1), 0.2)
    assert giro == 0.0 and posicion[1] < 0.0             # fuera del triángulo


def test_solar_nueva_base_cadena_control_y_total(plugin):
    s = Session(plugin)
    t = _herramienta(s, "SOLAR")
    assert t.entity_picker
    assert t.on_option("N")
    assert not t.entity_picker
    t.on_point((0.0, 0.0))
    assert t.on_option("4")                                   # longitud A–B
    t.on_enter()                                              # dirección 0°
    assert t.on_option("5") and t.on_option("3")              # A–C y B–C medidas
    assert t.preview_segments((4.0, 1.0))[0][1] == pytest.approx((4.0, 3.0))
    t.on_point((4.0, 1.0))                                    # lado: arriba
    lineas = _capa(s, "ARQ-SOLAR", "LINE")
    assert len(lineas) == 3                                   # base nueva + dos lados
    textos = sorted(e.dxf.text for e in _capa(s, "ARQ-SOLAR", "TEXT"))
    assert textos == ["3.00", "4.00", "5.00", "6.00 m²"]
    # encadenar sobre el lado 2 (C–B): A = C(4,3), B = (4,0); triángulo hacia la derecha
    assert t.on_option("2")
    assert t.a == pytest.approx((4.0, 3.0)) and t.b == pytest.approx((4.0, 0.0))
    assert t.on_option("5") and t.on_option("4")
    assert t.on_option("I")                                   # a la izquierda de C→B: x > 4
    assert t.triangulos[-1]["c"] == pytest.approx((8.0, 0.0))
    assert t._total() == pytest.approx(12.0)
    alturas = {e.dxf.height for e in _capa(s, "ARQ-SOLAR", "TEXT")}
    assert all(a == pytest.approx(4.0 / 25.0) for a in alturas)  # la de la primera base
    # error de triangulación: vuelve a pedir las medidas sin dibujar
    assert t.on_option("2")
    assert t.on_option("1") and t.on_option("1")
    assert any("errónea" in m for m in s.out) and t.fase == "l1"
    t.on_enter()                                              # vuelve a la base
    # control entre (0,0) y (8,0) medido 8,03
    assert t.on_option("C")
    t.on_point((0.0, 0.0))
    t.on_point((8.0, 0.0))
    assert t.on_option("8,03")
    assert any("control correcta" in m and "-3.0 cm" in m for m in s.out)
    # deshacer el último triángulo
    assert t.on_option("H")
    assert t._total() == pytest.approx(6.0) and len(_capa(s, "ARQ-SOLAR", "LINE")) == 3
    t.on_enter()                                              # total
    assert t.fase == "total"
    t.on_point((2.0, -2.0))
    assert any(e.dxf.text == "Superficie 6.00 m²" for e in _capa(s, "ARQ-SOLAR", "TEXT"))
    assert s.out[-1] == "<fin>"


def test_solar_sobre_una_linea_designada(plugin):
    s = Session(plugin)
    s.document.doc.modelspace().add_line((10.0, 0.0), (0.0, 0.0))
    t = _herramienta(s, "SOLAR")
    t.on_point((9.0, 0.0))                                   # A = extremo más próximo al clic
    assert t.a == (10.0, 0.0) and t.b == (0.0, 0.0)
    assert t.on_option("6") and t.on_option("8")
    t.on_point((5.0, -1.0))
    c = t.triangulos[0]["c"]
    assert math.dist(c, (10.0, 0.0)) == pytest.approx(6.0) and math.dist(c, (0.0, 0.0)) == pytest.approx(8.0)
    assert c[1] < 0.0
    # la base existente no se vuelve a dibujar
    assert len(_capa(s, "ARQ-SOLAR", "LINE")) == 2
    assert t.on_option("S") and not t.rotular_superficie
    t.on_point((50.0, 50.0))                                  # nada designado
    assert "designe una línea" in s.out[-2]
