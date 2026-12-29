# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: avisos de MEMORIAS-CTEX del 23-12-2026: tipos usados por identidad, validar sin excepciones y ejemplos al día.
import json
from copy import deepcopy
from pathlib import Path

import pytest

from arquitectura_ingecad import expediente as E
from tests.escenario_auditoria4 import Sesion
from tests.test_v14967_ruido_hr_completo import _edificio

DOCS = Path(__file__).resolve().parents[1] / "docs"
RAROS = ([], ["DB-HR"], {}, {"a": 1}, None, 3, 2.5, True)


def _base():
    """Ejemplo del contrato, con la comprobación 1 provista de detalle para poder estropearlo."""
    expediente = json.loads((DOCS / "ejemplo_v1.arqexp").read_text(encoding="utf-8"))
    con = next(c for c in expediente["comprobaciones"] if c["detalle"])
    expediente["comprobaciones"][1] = deepcopy(con)
    return expediente


def test_los_forjados_y_cubiertas_por_identidad_cuentan_sus_elementos():
    """Aviso 1: los tipos asignados por identidad («tipologia») contaban 0 elementos."""
    with Sesion() as s:
        _edificio(s)
        expediente = E.construir(s.d)
    forjados = {t["nombre"]: t["elementos"] for t in expediente["soluciones"]["forjados"]}
    assert forjados == {"Forjado HR": 1, "Cubierta HR": 1}
    muros = {t["nombre"]: t["elementos"] for t in expediente["soluciones"]["muros"]}
    assert muros["Fachada"] == 6 and muros["Separación"] == 2 and muros["Medianera"] == 2
    huecos = {t["nombre"]: t["elementos"] for t in expediente["soluciones"]["huecos"]}
    assert huecos["Ventana"] == 8 and huecos["Puerta"] == 4


@pytest.mark.parametrize("raro", RAROS, ids=repr)
@pytest.mark.parametrize("campo", ("clave", "documento", "exigencia", "articulo", "estado", "origen", "detalle"))
def test_validar_no_lanza_con_campos_de_comprobacion_raros(campo, raro):
    """Aviso 2: «documento» como lista u objeto hacía saltar una excepción."""
    expediente = _base()
    expediente["comprobaciones"][1][campo] = raro
    errores = E.validar(expediente)
    assert isinstance(errores, list)
    if not (campo == "detalle" and raro == []):         # un detalle vacío es válido
        assert errores


@pytest.mark.parametrize("raro", RAROS, ids=repr)
@pytest.mark.parametrize("ruta", (("normativa", 0, "documento"), ("normativa", 0), ("comprobaciones", 1),
                                  ("comprobaciones", 1, "detalle", 0), ("comprobaciones", 1, "detalle", 0, "estado"),
                                  ("incompletos",), ("niveles",), ("generador",), ("huella_modelo",)))
def test_validar_no_lanza_en_ninguna_ruta(ruta, raro):
    expediente = _base()
    sitio = expediente
    for paso in ruta[:-1]:
        sitio = sitio[paso]
    if isinstance(sitio, list) and ruta[-1] >= len(sitio):
        sitio.append({})
    sitio[ruta[-1]] = deepcopy(raro)
    assert isinstance(E.validar(expediente), list)


def test_normativa_con_documento_que_no_es_texto_es_un_error():
    expediente = _base()
    expediente["normativa"][0]["documento"] = ["DB-SI"]
    assert any("normativa" in e for e in E.validar(expediente))


def test_los_ejemplos_del_repositorio_estan_al_dia():
    """Aviso 3: el contrato cita el número de comprobaciones de los ejemplos del repositorio."""
    contrato = (DOCS / "CONTRATO_ARQEXP_v1.md").read_text(encoding="utf-8")
    for nombre in ("ejemplo_v1.arqexp", "ejemplo_v1_DBHR.arqexp"):
        ejemplo = json.loads((DOCS / nombre).read_text(encoding="utf-8"))
        assert E.validar(ejemplo) == [], nombre
        assert f"`docs/{nombre}`" in contrato
        assert f"{len(ejemplo['comprobaciones'])} comprobaciones" in contrato, nombre
        version = ejemplo["generador"]["version"]
        assert f"generado con la {version}" in contrato, nombre


def test_normativa_registra_parte_i_y_la_familia_del_db_se():
    """Aviso de MEMORIAS-CTEX (23-12, 12:49): faltaban las ediciones de la Parte I y del DB-SE."""
    from arquitectura_ingecad import normativa_fuentes as NF

    parte_i = NF.edicion("CTE")
    assert "Parte I" in parte_i and "14-06-2022" in parte_i
    se = NF.edicion("DB-SE")
    for texto in ("DB-SE 20-12-2019", "SE-AE abril de 2009", "SE-C 20-12-2019", "SE-A enero de 2008",
                  "SE-F 20-12-2019", "SE-M 20-12-2019"):
        assert texto in se, texto
    # sin cotejo de su PDF: lo dice, y el cotejo de tablas no las pide
    assert "sin cotejar" in se and "sin cotejar" in parte_i
    assert "CTE" not in NF.DOCUMENTOS and "DB-SE" not in NF.DOCUMENTOS
    ejemplo = json.loads((DOCS / "ejemplo_v1.arqexp").read_text(encoding="utf-8"))
    sin = {n["documento"] for n in ejemplo["normativa"] if n["edicion"] is None}
    assert sin == set()
    habitabilidad = next(n for n in ejemplo["normativa"] if n["documento"] == "Habitabilidad")
    assert "Decreto 10/2019" in habitabilidad["edicion"]
    assert habitabilidad["revisado"] is None and "07-11-2026" in habitabilidad["motivo"]
