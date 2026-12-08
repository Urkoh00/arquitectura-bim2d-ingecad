# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: VERTPOLY como parcelario: medición, validación gráfica, GML de Catastro y ficha.
import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo
from tests.test_fichas_tipos_usos import qapp  # noqa: F401  (fixture)
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session

cargar_perfil()
PA = modulo("parcelario")
CUADRADO = [(700000.0, 4400000.0), (700010.0, 4400000.0), (700010.0, 4400010.0), (700000.0, 4400010.0)]


def test_medicion_sin_redondeos_lejos_del_origen():
    anillo = PA.limpiar(CUADRADO + [CUADRADO[0]])
    assert len(anillo) == 4
    assert PA.superficie(anillo) == pytest.approx(100.0, abs=1e-6)
    assert PA.perimetro(anillo) == pytest.approx(40.0)
    assert PA.lados(anillo) == pytest.approx([10.0] * 4)


def test_contorno_que_se_corta_es_error():
    lazo = [(0, 0), (10, 10), (10, 0), (0, 10)]
    resultado = PA.validar(lazo)
    assert resultado[0]["nivel"] == "error" and "corta" in resultado[0]["texto"]
    assert PA.autointersecciones(lazo)


def test_superficie_catastral_y_desplazamiento_de_vertices():
    catastral = CUADRADO
    propia = [CUADRADO[0], (700012.0, 4400000.0), CUADRADO[2], CUADRADO[3]]
    resultado = PA.validar(propia, catastral=catastral, superficie_catastral=100.0)
    textos = " ".join(r["texto"] for r in resultado)
    assert "+10.00 m²" in textos and "+10.0%" in textos
    movidos = [r for r in resultado if "no coinciden" in r["texto"]]
    assert movidos and movidos[0]["vertices"] == [1]
    assert "10.00 m² fuera" in textos


def test_solape_y_holgura_con_colindantes():
    vecina_solapada = [(700009.0, 4400000.0), (700020.0, 4400000.0), (700020.0, 4400010.0),
                       (700009.0, 4400010.0)]
    errores = [r for r in PA.validar(CUADRADO, colindantes=[vecina_solapada]) if r["nivel"] == "error"]
    assert errores and "Solape de 10.00 m²" in errores[0]["texto"]
    vecina_separada = [(700010.2, 4400000.0), (700020.0, 4400000.0), (700020.0, 4400010.0),
                       (700010.2, 4400010.0)]
    avisos = [r for r in PA.validar(CUADRADO, colindantes=[vecina_separada]) if r["nivel"] == "aviso"]
    assert avisos and "Holgura" in avisos[0]["texto"]
    contigua = [(700010.0, 4400000.0), (700020.0, 4400000.0), (700020.0, 4400010.0),
                (700010.0, 4400010.0)]
    assert all(r["nivel"] == "correcto" for r in PA.validar(CUADRADO, colindantes=[contigua]))


def test_gml_de_parcela_ida_y_vuelta():
    horario = CUADRADO[::-1]
    texto = PA.escribir_gml(horario, epsg=25830, referencia="9872023VH5797S")
    assert "EPSG/0/25830" in texto and "<cp:nationalCadastralReference>9872023VH5797S<" in texto
    parcela = PA.leer_gml(texto)[0]
    assert parcela["referencia"] == "9872023VH5797S" and parcela["epsg"] == 25830
    assert parcela["superficie"] == pytest.approx(100.0)
    assert PA.antihorario(parcela["anillo"])               # ISO 19107: exterior antihorario
    assert sorted(parcela["anillo"]) == sorted(CUADRADO)    # coordenadas completas


def test_gml_rechaza_lo_que_no_es_una_parcela():
    with pytest.raises(ValueError):
        PA.leer_gml("<a/>")
    with pytest.raises(ValueError):
        PA.escribir_gml([(0, 0), (1, 1)], epsg=25830)
    with pytest.raises(ValueError):
        PA.escribir_gml(CUADRADO, epsg=4326)


def _parcela(sesion):
    return sesion.document.doc.modelspace().add_lwpolyline(CUADRADO, close=True)


def test_sin_ventana_informa_por_texto(plugin):
    sesion = Session(plugin)
    entidad = _parcela(sesion)
    sesion.tool("VERTPOLY").on_selection([entidad])
    salida = "\n".join(map(str, sesion.out))
    assert "Superficie gráfica 100.00 m²" in salida and "X 700000.000" in salida
    assert sesion.history.depth == 0


def test_aplicar_edita_vertices_cuadro_y_datos_en_un_deshacer(plugin):
    sesion = Session(plugin)
    entidad = _parcela(sesion)
    herramientas = modulo("parcelario_tools")
    nuevo = [CUADRADO[0], (700012.0, 4400000.0), CUADRADO[2], CUADRADO[3]]
    antes = len(sesion.document.doc.modelspace())
    sesion.history.execute(herramientas.orden(entidad, {
        "anillo": nuevo, "referencia": "9872023VH5797S", "epsg": 25830,
        "superficie_catastral": 100.0, "cuadro": True,
        "dibujar_catastrales": [{"anillo": CUADRADO}]}))
    assert herramientas.anillo_de(entidad) == nuevo
    assert herramientas.datos_de(entidad)["referencia"] == "9872023VH5797S"
    capas = {e.dxf.layer for e in sesion.document.doc.modelspace()}
    assert {"ARQ-COORD", "ARQ-CATASTRO"} <= capas
    assert sesion.history.depth == 1
    sesion.history.undo()
    assert herramientas.anillo_de(entidad) == CUADRADO
    assert herramientas.datos_de(entidad) == {}
    assert len(sesion.document.doc.modelspace()) == antes
    assert "ARQ-COORD" not in sesion.document.doc.layers
    sesion.history.redo()
    assert herramientas.anillo_de(entidad) == nuevo


def test_ficha_edita_valida_e_importa(plugin, qapp, tmp_path):
    sesion = Session(plugin)
    entidad = _parcela(sesion)
    ficha = modulo("parcelario_ficha")
    gml = tmp_path / "catastro.gml"
    gml.write_text(PA.escribir_gml(CUADRADO, epsg=25830, referencia="9872023VH5797S"))
    dialogo, leer = ficha.formulario(sesion.tool("MURO").ctx, [(entidad, CUADRADO)])
    try:
        campos = dialogo._arq
        assert campos["tabla"].rowCount() == 4
        campos["tabla"].item(1, 1).setText("700012,0")
        assert leer()["anillo"][1] == (700012.0, 4400000.0)
        campos["importar"](nombre=str(gml))
        assert campos["referencia"].text() == "9872023VH5797S"
        assert campos["oficial"].value() == pytest.approx(100.0)
        assert any("no coinciden" in c["texto"] for c in campos["comprobaciones"])
        campos["usar"]()
        assert sorted(leer()["anillo"]) == sorted(CUADRADO)
        campos["tabla"].setCurrentCell(0, 1)
        campos["anadir"]()
        assert campos["tabla"].rowCount() == 5
        campos["quitar"]()
        assert campos["tabla"].rowCount() == 4
        salida = tmp_path / "parcela.gml"
        campos["exportar"](nombre=str(salida))
        assert PA.leer_gml(salida.read_text())[0]["referencia"] == "9872023VH5797S"
    finally:
        dialogo.close()
