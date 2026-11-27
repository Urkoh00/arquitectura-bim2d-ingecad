# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la zona climática CTE viaja con el DXF (como el norte), no en una
#   variable de proceso; sin zona fijada la comprobación no inventa C, avisa.
#   Arreglo de la auditoría externa.
import pytest

from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = anfitrion.plugin
reactor_on = anfitrion.reactor_on


def test_zona_se_guarda_en_el_dibujo_y_persiste(plugin, tmp_path):
    from core.document import Document
    s = Session(plugin)
    pa = modulo(plugin, "parameters_arq")
    assert pa.zona_cte(s.document) == ""                     # por defecto, sin fijar
    pa.guardar_zona(s.tool("MURO").ctx, "d")                 # normaliza a "D"
    assert pa.zona_cte(s.document) == "D"
    ruta = tmp_path / "zona.dxf"
    s.document.save_as(ruta)
    assert pa.zona_cte(Document.load(ruta)) == "D"           # persiste en el DXF
    s.history.undo()
    assert pa.zona_cte(s.document) == ""                     # un Deshacer la retira


def test_sin_zona_no_se_inventa_C(plugin):
    H = modulo(plugin, "higrotermia")
    tipo = {"wall_category": "fachada", "orden_capas": "exterior-interior",
            "layers": [[0.14, "Ladrillo"]]}
    bib = {"materiales": {"Ladrillo": {"conductividad": 0.35, "difusion_vapor": 10}}}
    res = H.comprobar_tipo(tipo, bib, zona="")               # '' = no fijada en el dibujo
    assert res["ok"] is False and "no fijada" in res["motivo"]
    # con zona explícita sí calcula
    assert H.comprobar_tipo(tipo, bib, zona="C")["ok"] is True


def test_bibliotecahe_zona_guarda_en_el_dibujo(plugin):
    BT = modulo(plugin, "biblioteca_termica")
    pa = modulo(plugin, "parameters_arq")
    s = Session(plugin)
    BT.biblioteca_he(s.tool("MURO").ctx, "zona", "E")
    assert pa.zona_cte(s.document) == "E"


def test_zona_invalida_se_rechaza(plugin):
    pa = modulo(plugin, "parameters_arq")
    with pytest.raises(ValueError):
        pa._normaliza_zona("Z")
    assert pa._normaliza_zona("alfa") == "alfa"
    assert pa._normaliza_zona("c") == "C"
