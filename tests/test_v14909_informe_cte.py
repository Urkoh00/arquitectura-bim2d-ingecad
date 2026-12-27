# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: informe exportable de justificación del CTE (HTML y CSV) desde el panel y la línea de órdenes (1.49.09).
import csv
import datetime
import types
from pathlib import Path

import pytest

from arquitectura_ingecad import cumplimiento as C
from arquitectura_ingecad import informe_cte as I
from arquitectura_ingecad.parameters_arq import load_defaults
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_v14903_he_global import _general  # noqa: F401
from tests.test_v14905_cumplimiento import _documento, caja
from tests.test_v14906_sesion_real import responder, sesion

FECHA = datetime.date(2026, 12, 8)


def _caso():
    doc, _ids = caja()
    _general(doc, u_suelo_terreno=0.5, u_cubierta=0.35,
             psi={f: 1 for f in ("jamba", "dintel", "alfeizar", "cubierta", "solera")})
    documento = _documento(doc)
    filas = C.evaluar(documento)
    datos = I.cabecera(load_defaults(documento), dibujo="/obras/casa.dxf", version="9.9", fecha=FECHA)
    return filas, datos


def test_html_transcribe_las_filas_por_documento_y_no_certifica():
    filas, datos = _caso()
    texto = I.texto_html(filas, datos)
    assert texto.startswith("<!DOCTYPE html>") and texto.rstrip().endswith("</html>")
    assert "<td>casa.dxf</td>" in texto and "<td>08-12-2026</td>" in texto
    assert "ARQBIM-CTEX para IngeCAD 9.9" in texto
    # los documentos en orden y cada exigencia comprobada con su estado, valor y límite
    posiciones = [texto.index(f"<h2>{d}</h2>") for d in ("CTE", "DB-HE", "DB-HS", "DB-SUA")]
    assert posiciones == sorted(posiciones)
    huecos = next(f for f in filas if f["clave"] == "he1_u_huecos")
    assert huecos["estado"] == "INCUMPLE" and huecos["detalle"][0]["texto"] in texto
    assert C.resumen(filas)["estado"] in texto
    # lo que el plugin no comprueba va aparte, con su motivo; y el aviso de que no certifica
    apartado = texto[texto.index("Exigencias que el plugin no comprueba"):]
    for f in filas:
        if f["estado"] == "NO COMPROBADO":
            assert f["exigencia"] in apartado and f["alcance"] in apartado
    assert "no certifica el proyecto" in texto


def test_html_escapa_los_textos():
    fila = C.fila("x", "DB-HE", "Muro <A&B>", "1", "CUMPLE",
                  detalle=[C.detalle('Nombre "raro" <script>', "CUMPLE", ["1A"])])
    texto = I.texto_html([fila], [("Dibujo", "a<b>.dxf")])
    assert "<script>" not in texto and "&lt;script&gt;" in texto
    assert "Muro &lt;A&amp;B&gt;" in texto and "a&lt;b&gt;.dxf" in texto


def test_csv_una_linea_por_elemento(tmp_path):
    filas, datos = _caso()
    ruta = tmp_path / "justificacion.csv"
    assert I.guardar(ruta, filas, datos) == "csv"
    crudo = ruta.read_bytes()
    assert crudo.startswith(b"\xef\xbb\xbf")                       # Excel lo abre en UTF-8
    lineas = list(csv.reader(ruta.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
    assert tuple(lineas[0]) == I.COLUMNAS_CSV
    esperadas = sum(max(1, len(f["detalle"])) for f in filas)
    assert len(lineas) - 1 == esperadas
    huecos = next(f for f in filas if f["clave"] == "he1_u_huecos")
    assert [huecos["exigencia"], "INCUMPLE", huecos["detalle"][0]["texto"]] in (
        [li[1], li[3], li[7]] for li in lineas[1:])
    assert all(len(li) == len(I.COLUMNAS_CSV) for li in lineas)


def test_guardar_html_y_extension_no_valida(tmp_path):
    filas, datos = _caso()
    ruta = tmp_path / "informe.html"
    ruta.write_text("anterior", encoding="utf-8")
    assert I.guardar(ruta, filas, datos) == "html"
    assert "Justificación del cumplimiento" in ruta.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match=r"\.html o \.csv"):
        I.guardar(tmp_path / "informe.txt", filas, datos)
    assert not (tmp_path / "informe.txt").exists()
    assert [p.name for p in tmp_path.iterdir()] == ["informe.html"]   # sin temporales


def test_cabecera_sin_datos_de_partida():
    doc, _ids = caja()
    datos = dict(I.cabecera(load_defaults(_documento(doc)), fecha=FECHA))
    assert datos["Dibujo"] == "Sin guardar"
    assert datos["Emplazamiento"].startswith("Sin indicar")


def test_ruta_sugerida_junto_al_dibujo(plugin):
    s = sesion(plugin)
    T = __import__(s.tool("-CUMPLIMIENTOCTE").__module__, fromlist=["x"])
    documento = types.SimpleNamespace(path="/obras/casa.dxf")
    # rutas del equipo: se comparan como rutas, con el separador de cada sistema
    assert T.ruta_sugerida(documento) == Path("/obras/casa_justificacion_CTE.html")
    assert T.ruta_escrita(documento, "memoria.csv") == Path("/obras/memoria.csv")
    assert T.ruta_escrita(documento, '"/tmp/x y.html"') == Path("/tmp/x y.html")


def test_linea_de_ordenes_guarda_el_informe(plugin, tmp_path):
    s = sesion(plugin)
    herramienta = s.tool("-CUMPLIMIENTOCTE")
    assert "Informe" in s.out[-1]
    ruta = tmp_path / "casa.html"
    responder(herramienta, ["Informe", str(ruta)])
    assert ruta.exists() and "Justificación del cumplimiento" in ruta.read_text(encoding="utf-8")
    assert any(f"Informe HTML guardado en {ruta}" in linea for linea in s.out)
    responder(herramienta, ["i", str(tmp_path / "casa.pdf")])
    assert any("No se ha guardado el informe" in linea for linea in s.out)
    assert not (tmp_path / "casa.pdf").exists()
    assert s.history.depth == 5                     # solo los muros del caso: el informe no edita


def test_panel_exporta_con_el_selector(plugin, tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QFileDialog, QPushButton

    QApplication.instance() or QApplication([])
    s = sesion(plugin)
    from tests.escenarios_r27 import modulo
    monkeypatch.setattr(modulo(plugin, "bim_dialogs"), "available", lambda _ctx: True)
    herramienta = s.tool("CUMPLIMIENTOCTE")
    cuadro = __import__(herramienta.__module__, fromlist=["x"])._PANEL["cuadro"]
    destino = tmp_path / "panel"
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: (str(destino), "Tabla CSV (*.csv)")))
    boton = next(b for b in cuadro.findChildren(QPushButton) if b.text() == "Exportar informe…")
    boton.click()
    assert (tmp_path / "panel.csv").exists()
    cuadro.close()
