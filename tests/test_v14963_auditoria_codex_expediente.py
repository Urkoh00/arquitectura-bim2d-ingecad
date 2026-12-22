# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: reservas A60-01 a A60-06 de la auditoría de Codex sobre el expediente .arqexp (1.49.63).
"""Pruebas tomadas de la auditoría independiente de Codex (v1.49.60).

Sobre la v1.49.60 fallaban ocho; desde la 1.49.63 pasan todas.
"""
import json
import types
from copy import deepcopy
from pathlib import Path

import ezdxf
import pytest

from arquitectura_ingecad import architectural as A
from arquitectura_ingecad import cumplimiento as C
from arquitectura_ingecad import expediente as E
from arquitectura_ingecad import levels as L
from arquitectura_ingecad import parameters_arq as P
from arquitectura_ingecad import rampas
from arquitectura_ingecad.rampa_tools import CrearRampa
from tests.test_v14903_he_global import _general, biblioteca  # noqa: F401
from tests.test_v14905_cumplimiento import caja

EJEMPLO = Path(__file__).resolve().parents[1] / "docs" / "ejemplo_v1.arqexp"


def documento(dibujo=None):
    dibujo = dibujo or ezdxf.new()
    return types.SimpleNamespace(doc=dibujo, dirty=False, current_space=dibujo.modelspace)


def test_a60_01_anadir_un_nivel_cambia_la_huella_del_modelo():
    doc = documento()
    P._store(doc.doc, P.validate_defaults(deepcopy(P.DEFAULTS)))
    catalogo = L.load(doc.doc)
    L.StoreCatalog(catalogo).do(doc)
    anterior = E.huella(doc.doc)
    assert E.huella(doc.doc) == anterior                      # estable sin cambios
    catalogo["levels"].append({"id": "primera", "name": "Primera", "elevation": 3.0})
    L.StoreCatalog(catalogo).do(doc)
    assert E.huella(doc.doc) != anterior


def test_a60_02_la_biblioteca_termica_cambia_la_huella_del_contenido(tmp_path, monkeypatch):
    doc, _ids = caja()
    _general(doc, u_suelo_terreno=0.5, u_cubierta=0.35,
             psi={f: 1 for f in ("jamba", "dintel", "alfeizar", "cubierta", "solera")})
    a = E.construir(documento(doc))
    b = E.construir(documento(doc))
    assert a["huella_contenido"] == b["huella_contenido"]      # otra fecha no cuenta
    material = {"grupo": "", "tipo": "PROPERTIES", "densidad": 1000, "calor_especifico": 1000}
    ruta = tmp_path / "otra.json"
    ruta.write_text(json.dumps({
        "formato": "arquitectura-biblioteca-termica", "version": 1, "origen": {},
        "materiales": {"Ladrillo": {**material, "conductividad": 0.5, "difusion_vapor": 10},
                       "XPS": {**material, "conductividad": 0.10, "difusion_vapor": 100}},
        "composiciones": {}, "vidrios": {}, "marcos": {}, "huecos": {}, "avisos": []}))
    monkeypatch.setenv("ARQ_BIBLIOTECA_TERMICA", str(ruta))
    c = E.construir(documento(doc))
    assert c["huella_modelo"] == a["huella_modelo"]            # el dibujo no ha cambiado…
    assert c["huella_contenido"] != a["huella_contenido"]      # …pero sí el resultado


def test_a60_03_conserva_la_identidad_de_la_rampa(monkeypatch):
    doc = documento()
    orden = CrearRampa(rampas.registro((0, 0), 0, {"slope": 15, "rise": 0.5}))
    orden.do(doc)
    identificador = A.metadata(orden.entity)["id"]
    fila = C.rampas(doc.doc)
    assert fila["estado"] == "INCUMPLE" and any(d["handles"] for d in fila["detalle"])
    monkeypatch.setattr(C, "evaluar", lambda _documento: [fila])
    exportada = E._comprobaciones(doc, doc.doc)[0]
    assert any(identificador in d["elementos"] for d in exportada["detalle"])


def test_a60_04_un_dato_bim_ilegible_queda_declarado():
    doc = documento()
    if A.APPID not in doc.doc.appids:
        doc.doc.appids.new(A.APPID)
    entidad = doc.doc.modelspace().add_line((0, 0), (1, 0))
    entidad.set_xdata(A.APPID, [(1000, '{"kind":"wall","id":')])
    exp = E.construir(doc)
    fila = next(f for f in exp["incompletos"] if f["bloque"] == "entidades")
    assert "1 con datos BIM ilegibles" in fila["motivo"] and entidad.dxf.handle in fila["motivo"]


@pytest.mark.parametrize("campo,valor", [("huella_modelo", None), ("generador", "texto"), ("niveles", []),
                                         ("huella_modelo", "corta"), ("generador", {"programa": 1})])
def test_a60_05_valida_los_tipos_del_contrato(campo, valor):
    exp = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    exp[campo] = valor
    assert E.validar(exp)


@pytest.mark.parametrize("comprobaciones", [[None], ["texto"], [{"clave": "x"}],
                                            [{"clave": "x", "documento": "CTE", "exigencia": "", "articulo": "",
                                              "estado": "CUMPLE", "origen": "calculo", "detalle": [None]}]])
def test_a60_05_listas_malformadas_dan_errores_y_no_excepciones(comprobaciones):
    exp = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    exp["comprobaciones"] = comprobaciones
    assert E.validar(exp)


def test_a60_05_el_ejemplo_es_valido_y_un_cambio_a_mano_se_detecta():
    exp = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    assert E.validar(exp) == []
    exp["comprobaciones"][1]["estado"] = "CUMPLE" if exp["comprobaciones"][1]["estado"] != "CUMPLE" else "REVISAR"
    assert any("huella_contenido" in e for e in E.validar(exp))
    del exp["huella_contenido"]                               # ficheros anteriores a la 1.49.63
    exp["comprobaciones"][1]["estado"] = json.loads(EJEMPLO.read_text(encoding="utf-8"))["comprobaciones"][1]["estado"]
    assert E.validar(exp) == []


def test_a60_06_el_expediente_exige_metros(tmp_path):
    dibujo, _ids = caja()
    dibujo.header["$INSUNITS"] = 4
    with pytest.raises(ValueError, match="metros"):
        E.escribir(documento(dibujo), tmp_path / "no_metrico.arqexp")
    assert not (tmp_path / "no_metrico.arqexp").exists()
