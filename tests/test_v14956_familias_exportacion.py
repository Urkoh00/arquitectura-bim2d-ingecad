# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: pruebas de la exportación por familias, para revisiones parciales (v1.49.56).
import json

import pytest

from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_cad as CAD
from arquitectura_ingecad import familias_exportacion as FE
from arquitectura_ingecad import levels as L
from arquitectura_ingecad.exchange import write
from arquitectura_ingetrazo import arquitectura_bim as X
from tests.escenario_auditoria4 import Sesion


def _casa(s):
    sur = s.muro((0, 0), (8, 0))
    for a, b in (((8, 0), (8, 6)), ((8, 6), (0, 6)), ((0, 6), (0, 0))):
        s.muro(a, b)
    s.aplicar(A.create_opening(sur, 3.0, 1.2, 0.9, 1.2, kind="window"))
    s.pilar((4, 3))
    m = C.crear_fuente([(0, 0), (8, 0), (8, 6), (0, 6)], nivel_id=L.load(s.d.doc)["active"], pendiente=0.3)
    m["parapet"] = {"height": 0.2, "thickness": 0.15}
    s.h.execute(CAD.crear(C.resolver(m)))


def test_cada_elemento_tiene_familia():
    with Sesion() as s:
        _casa(s)
        contrato = s.contrato()
    por_id = {e["id"]: e for e in contrato["elements"]}
    familias = {e["ifc_class"]: FE.familia(e, por_id) for e in contrato["elements"]}
    assert familias["IfcWindow"] == "carpinteria" and familias["IfcColumn"] == "estructura"
    assert familias["IfcRoof"] == "cubiertas"
    peto = next(e for e in contrato["elements"] if e["id"].endswith("-peto"))
    assert FE.familia(peto, por_id) == "cubiertas"           # IfcWall, pero de la cubierta


def test_filtrar_quita_lo_que_depende_de_lo_quitado_y_valida():
    with Sesion() as s:
        _casa(s)
        contrato = json.loads(json.dumps(s.contrato()))
    solo_muros = FE.filtrar(contrato, ["muros"])
    assert {e["ifc_class"] for e in solo_muros["elements"]} == {"IfcWall"}
    assert not any(e["id"].endswith("-peto") for e in solo_muros["elements"])
    assert solo_muros["joins"]["nodes"] and "plan_references" not in solo_muros
    X.validate_contract(solo_muros)
    carpinteria = FE.filtrar(contrato, ["carpinteria"])
    assert not carpinteria["elements"]                        # la ventana no viaja sin su muro
    assert any("anfitrión" in i for i in carpinteria["issues"])
    con_muros = FE.filtrar(contrato, ["muros", "carpinteria", "plantas"])
    assert {e["ifc_class"] for e in con_muros["elements"]} == {"IfcWall", "IfcWindow"}
    assert con_muros["plan_references"]
    X.validate_contract(con_muros)
    assert any("otro nombre" in i for i in con_muros["issues"])
    assert FE.filtrar(contrato, FE.CLAVES) is contrato
    with pytest.raises(ValueError, match="desconocidas"):
        FE.leer("muros,tejados")
    assert FE.leer("todas") == list(FE.CLAVES)


def test_write_con_familias(tmp_path):
    with Sesion() as s:
        _casa(s)
        datos = write(s.d.doc, tmp_path / "parcial.arqbim", familias=["estructura"], ifc=tmp_path / "parcial.ifc")
    assert {e["ifc_class"] for e in datos["elements"]} == {"IfcColumn"}
    leido = json.loads((tmp_path / "parcial.arqbim").read_text())
    assert leido["partial_export"] == ["estructura"]
    assert (tmp_path / "parcial.ifc").read_text().count("IFCCOLUMN(") == 1
    assert "IFCWALL" not in (tmp_path / "parcial.ifc").read_text()


def test_la_ficha_elige_familias(tmp_path):
    from PySide6.QtWidgets import QApplication

    from arquitectura_ingecad import bim_export as B

    _app = QApplication.instance() or QApplication([])
    with Sesion() as s:
        piezas = B.formulario(s.ctx, tmp_path / "revision", "arqbim")._arq
        for clave, caja in piezas["familias"].items():
            caja.setChecked(clave in ("muros", "carpinteria"))
        assert "Exportación parcial" in piezas["resumen"].text()
        assert piezas["leer"]()[2] == ["muros", "carpinteria"]


def test_orden_tecleada_con_familias(tmp_path):
    from arquitectura_ingecad import bim_export as B

    with Sesion() as s:
        _casa(s)
        salida = []
        s.ctx.echo = salida.append
        datos = B.exportar_bim(s.ctx, "arqbim", "familias=muros,carpinteria", str(tmp_path / "revision.arqbim"))
        assert {e["ifc_class"] for e in datos["elements"]} == {"IfcWall", "IfcWindow"}
        assert any("Exportación parcial" in t for t in salida)
        assert B.exportar_bim(s.ctx, "arqbim", "familias=tejados", str(tmp_path / "x.arqbim")) is None
        assert "desconocidas" in salida[-1]
