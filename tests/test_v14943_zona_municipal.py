# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: zona climática por municipio con el documento reconocido de Extremadura (CTE-DR-052/16), v1.49.43.
import ezdxf
import pytest

from arquitectura_ingecad import datos_partida as DP
from arquitectura_ingecad import parameters_arq as P
from arquitectura_ingecad import zonas_climaticas as Z
from arquitectura_ingecad.zonas_municipios import MUNICIPIOS


def test_el_documento_entero():
    assert {p: len(m) for p, m in MUNICIPIOS.items()} == {"Badajoz": 165, "Cáceres": 222}
    assert all(z in ("B4", "C3", "C4", "D3") for m in MUNICIPIOS.values() for z in m.values())


@pytest.mark.parametrize("provincia, municipio, zona, nombre", (
    ("Badajoz", "Fregenal de la Sierra", "C3", "Fregenal de la Sierra"),
    ("Badajoz", "la albuera", "C4", "Albuera, La"),
    ("Badajoz", "VILLANUEVA DEL FRESNO", "B4", "Villanueva del Fresno"),
    ("Cáceres", "Piornal", "D3", "Piornal"),
    ("Cáceres", "La Garganta", "D3", "Garganta, La"),
    ("caceres", "Caceres", "C4", "Cáceres"),
    ("Cáceres", "Miajadas", "B4", "Miajadas"),
))
def test_la_zona_del_municipio(provincia, municipio, zona, nombre):
    assert Z.municipal(Z.provincia(provincia), municipio) == (nombre, zona)


def test_prevalece_sobre_la_tabla_y_no_pide_altitud():
    valores = P.load_defaults(ezdxf.new())
    # Con 580 m de altitud la tabla daría D3; el documento da C3 a Fregenal de la Sierra.
    assert Z.zona("Badajoz", 580) == "D3"
    nuevo = DP.aplicar(valores, provincia="Badajoz", municipio="fregenal de la sierra", altitud=None)
    general = nuevo["general"]
    assert (general["zona_cte"], general["severidad_verano"]) == ("C", 3)
    assert general["emplazamiento"]["origen_zona"] == "documento"
    assert general["emplazamiento"]["municipio"] == "Fregenal de la Sierra"
    assert DP.zona_texto(general) == "C3 (DR-052/16: Fregenal de la Sierra)"
    P.validate_defaults(nuevo)
    # Dos verdades no: otra zona con el mismo origen se rechaza.
    general["severidad_verano"] = 4
    with pytest.raises(ValueError, match="DR-052/16"):
        P.validate_defaults(nuevo)
    general["severidad_verano"] = 3
    DP.marcar_manual(general, severidad=4)
    assert general["emplazamiento"]["origen_zona"] == "manual"


def test_un_municipio_que_no_esta():
    valores = P.load_defaults(ezdxf.new())
    with pytest.raises(ValueError, match="Fregenal de la Sierra"):
        DP.aplicar(valores, provincia="Badajoz", municipio="Fregenal de la Sierr", altitud=500)
    # Sin municipio, la tabla con la altitud, como antes.
    nuevo = DP.aplicar(valores, provincia="Badajoz", municipio="", altitud=420)
    assert nuevo["general"]["emplazamiento"]["origen_zona"] == "tabla"
    # Fuera de Extremadura el municipio sigue siendo informativo.
    nuevo = DP.aplicar(valores, provincia="Madrid", municipio="Getafe", altitud=620)
    assert nuevo["general"]["emplazamiento"]["origen_zona"] == "tabla"


def test_la_ficha_muestra_la_zona_del_municipio():
    from PySide6.QtWidgets import QApplication

    from arquitectura_ingecad.bim_dialogs import proyecto_form

    app = QApplication.instance() or QApplication([])
    dlg, leer = proyecto_form(type("C", (), {"services": None})(), P.load_defaults(ezdxf.new()))
    a = dlg._arq
    a["provincia"].setCurrentIndex(a["provincia"].findData("Cáceres"))
    assert a["municipio"].count() == 222
    a["municipio"].setEditText("Piornal")
    assert "D3" in a["resultado"].text() and "DR-052/16" in a["resultado"].text()
    assert leer()["general"]["emplazamiento"]["origen_zona"] == "documento"
    app.processEvents()


def test_el_radon_de_un_municipio_conocido():
    assert DP.radon_texto("Badajoz", "Fregenal de la Sierra") == (
        "Fregenal de la Sierra: no figura en el apéndice B del DB-HS 6; sin exigencia de radón")
    assert "no está en la lista" in DP.radon_texto("Badajoz", "Fregenal de la Sierr")
