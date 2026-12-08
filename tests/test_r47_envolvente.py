# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: orientación y sombra independientes del eje, y CSV común para toda la envolvente.
import csv
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = anfitrion.plugin


def test_retranqueo_de_los_vidrios_no_del_lado_de_apertura():
    from arquitectura_ingecad import he_envolvente as he
    from arquitectura_ingecad.geom.junctions import walls_from_records

    datos = {
        "id": "m",
        "kind": "wall",
        "a": [0, 0],
        "b": [6, 0],
        "height": 3,
        "thickness": 0.4,
        "reference": "eje",
    }
    ventana = {
        "type": "window",
        "width": 1.2,
        "height": 1.2,
        "sill": 1,
        "offset": 1,
        "side": 1,
        "face": "interior",
        "frame_depth": 0.05,
    }
    muro = walls_from_records([("m", datos)])[0]
    original = he.geometria_hueco(ventana, datos, muro, "derecha", 0)
    assert original["orientacion"] == "S"
    assert original["retranqueo"] == pytest.approx(0.375)
    inverso = {**datos, "a": datos["b"], "b": datos["a"]}
    muro_inverso = walls_from_records([("m", inverso)])[0]
    otra = he.geometria_hueco({**ventana, "side": -1}, inverso, muro_inverso, "izquierda", 0)
    assert otra["orientacion"] == "S"
    assert otra["retranqueo"] == pytest.approx(original["retranqueo"])
    assert he.geometria_hueco(ventana, datos, muro, None, 0).get("orientacion") is None
    assert he.orientacion_fachada((0, -1), 90) == "E"


def _modelo(plugin):
    sesion = Session(plugin)
    api = modulo(plugin, "architectural_v10")
    sesion.history.execute(
        api.create_wall(
            (0, 0),
            (6, 0),
            thickness=0.4,
            wall_category="fachada",
            cara_exterior="derecha",
            layers=[[0.4, "Ladrillo"]],
        )
    )
    muro = next(iter(sesion.walls().values()))
    sesion.history.execute(
        api.create_opening(
            muro,
            1,
            1.2,
            1,
            1.2,
            "window",
            he_envolvente="si",
            he_uh=2.2,
            he_clase_aire=2,
            he_g_vidrio=0.6,
            he_obstaculo="retranqueo",
            face="interior",
            frame_depth=0.05,
        )
    )
    ctx = sesion.tool("MURO").ctx
    pa = modulo(plugin, "parameters_arq")
    pa.guardar_zona(ctx, "C")
    pa.guardar_verano(ctx, 4, 0.4)
    return sesion


def test_csv_y_ficha_muestran_los_mismos_tres_criterios(plugin, tmp_path, monkeypatch):
    sesion = _modelo(plugin)
    he = modulo(plugin, "he_envolvente")
    biblioteca = modulo(plugin, "biblioteca_termica")
    monkeypatch.setattr(
        biblioteca,
        "cargar",
        lambda: {"materiales": {"Ladrillo": {"conductividad": 0.35, "difusion_vapor": 10}}},
    )
    metadatos = modulo(plugin, "architectural").metadata
    antes = [deepcopy(metadatos(e)) for e in sesion.document.doc.modelspace()]
    ruta = tmp_path / "envolvente.csv"
    he.escribir_csv(sesion.document.doc, ruta)
    with ruta.open(encoding="utf-8-sig", newline="") as fichero:
        filas = list(csv.DictReader(fichero, delimiter=";"))
    ventana = next(f for f in filas if f["tipo"] == "window")
    assert ventana["estado_U"] == "INCUMPLE"
    assert ventana["estado_aire"] == "INCUMPLE"
    assert ventana["estado_solar"] == "CUMPLE OBJETIVO"
    assert float(ventana["retranqueo_m"]) == pytest.approx(0.375)
    assert any(f["tipo"] == "wall" for f in filas)
    despues = [metadatos(e) for e in sesion.document.doc.modelspace()]
    assert antes == despues


def test_csv_no_oculta_los_datos_ausentes_y_es_atomico(plugin, tmp_path, monkeypatch):
    sesion = _modelo(plugin)
    he = modulo(plugin, "he_envolvente")
    biblioteca = modulo(plugin, "biblioteca_termica")
    monkeypatch.setattr(biblioteca, "cargar", lambda: None)
    filas = he.filas(sesion.document.doc)
    assert next(f for f in filas if f["tipo"] == "wall")["estado_U"] == "PENDIENTE"
    ruta = tmp_path / "envolvente.csv"
    ruta.write_text("informe anterior", encoding="utf-8")

    def fallo(_dibujo):
        raise ValueError("Caso sintético de incoherencia")

    monkeypatch.setattr(he, "filas", fallo)
    with pytest.raises(ValueError):
        he.escribir_csv(sesion.document.doc, ruta)
    assert ruta.read_text(encoding="utf-8") == "informe anterior"


def test_exportar_envolvente_solo_se_ofrece_en_termico(plugin, tmp_path, monkeypatch):
    sesion = _modelo(plugin)
    biblioteca = modulo(plugin, "biblioteca_termica")
    ruta = tmp_path / "envolvente.csv"
    monkeypatch.setenv("ARQ_PERFIL", "planos")
    biblioteca.biblioteca_he(sesion.tool("MURO").ctx, "envolvente", str(ruta))
    assert not ruta.exists()
    monkeypatch.setenv("ARQ_PERFIL", "termico")
    biblioteca.biblioteca_he(sesion.tool("MURO").ctx, "envolvente", str(ruta))
    assert ruta.is_file()
    assert any(str(ruta) in linea for linea in sesion.out)


def test_cubierta_y_hueco_comparten_el_informe_de_u(plugin, monkeypatch):
    sesion = _modelo(plugin)
    cubiertas = modulo(plugin, "cubiertas")
    nivel = modulo(plugin, "levels").load(sesion.document)["active"]
    fuente = cubiertas.crear_fuente([(0, 0), (6, 0), (6, 4), (0, 4)], nivel_id=nivel)
    fuente["layers"] = [{"id": "capa-sintetica", "material": "Aislante", "thickness": 0.2}]
    modelo = cubiertas.resolver(fuente)
    sesion.history.execute(modulo(plugin, "cubiertas_cad").crear(modelo))
    monkeypatch.setattr(
        modulo(plugin, "biblioteca_termica"),
        "cargar",
        lambda: {"materiales": {"Aislante": {"conductividad": 0.04, "difusion_vapor": 10}}},
    )
    filas = modulo(plugin, "he_envolvente").filas(sesion.document.doc)
    cubierta = next(f for f in filas if f["tipo"] == "roof")
    assert cubierta["estado_U"] == "CUMPLE"
    assert cubierta["U_lim_W_m2K"] == 0.4
    assert cubierta["U_W_m2K"] == pytest.approx(1 / (0.1 + 0.2 / 0.04 + 0.04))
