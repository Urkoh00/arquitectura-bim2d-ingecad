# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: interferencias en ARQVALIDAR — pilares en huecos, muebles en muros, escaleras sin hueco de forjado (1.49.11).
from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_v14910_escaleras import _insertar
from tests.test_wall_tools import Session, draw


def _casa(plugin):
    s = Session(plugin)
    draw(s.tool("MURO"), (0, 0), (8, 0), (8, 6), (0, 6), (0, 0))
    V10 = modulo(plugin, "architectural_v10")
    muros = sorted(s.walls().values(), key=lambda e: s.meta(e)["a"])
    sur = next(e for e in muros if s.meta(e)["a"][1] == s.meta(e)["b"][1] == 0)
    s.history.execute(V10.create_opening(sur, 3.0, width=0.9, height=2.1, kind="puerta"))
    return s


def _pilar(s, x, y, lado=0.3):
    s.history.execute(modulo(s.plugin, "columns").column_command(
        (x, y), {"shape": "rect", "width": lado, "depth": lado, "base": 0.0, "height": 2.7}))


def _mueble(s, x, y):
    mueble = modulo(s.plugin, "muebles_catalogo").definicion("cama_individual")
    s.history.execute(modulo(s.plugin, "muebles").CrearMueble((x, y), mueble))


def _informe(s):
    return modulo(s.plugin, "quality").audit_architecture(s.document)


def _choques(s):
    return [i for i in _informe(s)["incidencias"] if i.startswith("Interferencia")]


def test_modelo_limpio_sin_interferencias(plugin):
    s = _casa(plugin)
    _pilar(s, 6.0, 4.0)
    _mueble(s, 2.0, 3.0)
    _insertar(s, arranque=(1.0, 5.0), subida=(5.0, 5.0))
    informe = _informe(s)
    assert informe["interferencias"] == 0, _choques(s)


def test_pilar_en_la_puerta_y_entre_pilares(plugin):
    s = _casa(plugin)
    puerta = next(e for e in s.document.doc.modelspace() if (s.meta(e) or {}).get("kind") == "opening")
    centro = s.meta(puerta)["offset"] + 0.45
    _pilar(s, centro, 0.0, lado=0.4)             # sobre el eje del muro, en el vano de la puerta
    _pilar(s, 6.0, 4.0)
    _pilar(s, 6.1, 4.1)
    choques = _choques(s)
    assert len(choques) == 2, choques
    assert any(c.startswith("Interferencia: pilar") and "hueco" in c and "se solapan" in c for c in choques)
    entre = next(c for c in choques if c.count("pilar") == 2)
    assert "0,0400 m²" in entre                  # 0,2 × 0,2 m comunes
    # cada choque se localiza con los dos elementos para seleccionarlos
    informe = _informe(s)
    localizables = [loc for loc in informe["localizables"] if loc["text"].startswith("Interferencia")]
    assert all(len(loc["handles"]) == 2 and len(loc["ids"]) == 2 for loc in localizables)


def test_mueble_que_invade_un_muro_y_una_escalera(plugin):
    s = _casa(plugin)
    _mueble(s, 7.9, 3.0)                       # media cama dentro del muro este
    _insertar(s, arranque=(1.0, 1.2), subida=(5.0, 1.2))
    _mueble(s, 3.0, 1.2)                       # sobre los peldaños
    choques = _choques(s)
    assert any("mueble" in c and "muro" in c for c in choques), choques
    assert any("mueble" in c and "escalera" in c for c in choques), choques


def test_escalera_que_atraviesa_un_forjado_sin_hueco(plugin):
    s = _casa(plugin)
    _insertar(s, arranque=(1.0, 1.2), subida=(5.0, 1.2))
    forjado = s.tool("FORJADO")
    draw(forjado, (0, 0), (8, 0), (8, 6), (0, 6))
    forjado.on_enter()
    # el forjado de la planta queda bajo la escalera y la puerta: se tocan, no chocan
    assert not any("forjado" in c for c in _choques(s))
    # el mismo forjado a 1,50 m: lo cruzan la escalera y la puerta
    contrato = modulo(plugin, "exchange").build(s.document.doc)
    losa = next(e for e in contrato["elements"] if e["ifc_class"] == "IfcSlab")
    for cara in losa["faces"]:
        for punto in cara["outer"]:
            punto[2] += 1.5
    choques = modulo(plugin, "interferencias").detectar(contrato)
    assert sorted(c["categorias"] for c in choques) == [["escalera", "forjado"], ["hueco", "forjado"]], choques
    textos = " ".join(c["texto"] for c in choques)
    assert "falta el hueco de forjado" in textos and "el forjado atraviesa el hueco" in textos


def test_no_compara_muros_entre_si_ni_recintos(plugin):
    s = _casa(plugin)
    s.tool("RECINTO").on_point((2.0, 3.0))
    _pilar(s, 4.0, 3.0)
    contrato = modulo(plugin, "exchange").build(s.document.doc)
    piezas = modulo(plugin, "interferencias").piezas_del_modelo(contrato)
    categorias = sorted({p[0] for p in piezas})
    assert categorias == ["hueco", "muro", "pilar"]
    assert _choques(s) == []


def test_arqvalidar_informa_el_numero_en_la_linea(plugin):
    s = _casa(plugin)
    _pilar(s, 6.0, 4.0)
    _pilar(s, 6.1, 4.1)
    salida = []
    contexto = type("Ctx", (), {"document": s.document, "echo": salida.append})()
    modulo(plugin, "quality").validar_arq(contexto)
    assert any("interferencias: 1" in linea for linea in salida), salida
    assert any(linea.lstrip().startswith("[") and "Interferencia: pilar" in linea for linea in salida)
