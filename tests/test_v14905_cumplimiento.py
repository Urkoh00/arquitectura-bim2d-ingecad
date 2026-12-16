# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CUMPLIMIENTOCTE — semáforo por exigencia del CTE con las comprobaciones existentes (1.49.05).
import types
import uuid

import pytest

from arquitectura_ingecad import architectural as arq
from arquitectura_ingecad import cumplimiento as C
from tests.test_v14901_alzado_esquinas import planta
from tests.test_v14902_datos_partida import _con_recintos
from tests.test_v14903_he_global import (  # noqa: F401
    _general,
    _muros,
    _ventana,
    biblioteca,
)


def _documento(doc):
    return types.SimpleNamespace(doc=doc, dirty=False)


def caja():
    doc, ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)])
    _muros(doc)
    _con_recintos(doc, [(5, 4)])
    _ventana(doc, ids[0])
    return doc, ids


def _por_clave(filas):
    return {f["clave"]: f for f in filas}


def test_sin_datos_de_partida_todo_queda_pendiente_y_nada_en_verde_falso():
    doc, _ids = caja()
    filas = _por_clave(C.evaluar(_documento(doc)))
    assert filas["datos"]["estado"] == "PENDIENTE"
    assert filas["he1_u_opacos"]["estado"] == "PENDIENTE"       # sin zona no hay Ulim
    assert filas["he1_k"]["estado"] == "PENDIENTE"
    assert {filas[c]["estado"] for c in ("si_resto", "hs_resto", "sua_resto", "hr", "se")} == {"NO COMPROBADO"}
    assert filas["hab"]["estado"] == "PENDIENTE"                # sin provincia no se supone ninguna norma
    assert filas["sua9_vivienda"]["estado"] == "NO APLICA"
    assert filas["sua1_barreras"]["estado"] == "NO APLICA"
    assert filas["hs5_pluviales"]["estado"] == "NO APLICA"
    assert C.resumen(filas.values())["estado"] == "PENDIENTE"


def test_caja_con_datos_semaforo_y_elementos_localizables():
    doc, ids = caja()
    _general(doc, u_suelo_terreno=0.5, u_cubierta=0.35,
             psi={f: 1 for f in ("jamba", "dintel", "alfeizar", "cubierta", "solera")})
    filas = _por_clave(C.evaluar(_documento(doc)))
    opacos = filas["he1_u_opacos"]
    # U del muro 0,42 ≤ Ulim 0,49 (zona C): cumple; sin detalle que señalar.
    assert opacos["estado"] == "CUMPLE" and "4 elementos" in opacos["valor"] and not opacos["detalle"]
    assert opacos["limite"] == "0,49"
    # La ventana declara Uh 2,2 > 2,1: en rojo y localizable.
    huecos = filas["he1_u_huecos"]
    assert huecos["estado"] == "INCUMPLE" and huecos["detalle"][0]["texto"].startswith("Ventana")
    assert filas["he1_aire"]["valor"].startswith("3 en Ventana")
    assert filas["he1_k"]["estado"] in ("CUMPLE", "INCUMPLE") and filas["he1_k"]["limite"] == "0,53"
    assert filas["he1_qsol"]["estado"] == "CUMPLE"
    # Las capas del ensayo no declaran el orden desde el exterior: condensaciones pendientes y localizables.
    condensa = filas["he1_condensaciones"]
    assert condensa["estado"] == "PENDIENTE" and len(condensa["detalle"]) == 4
    manejadores = {e.dxf.handle for e in doc.modelspace() if (arq.metadata(e) or {}).get("id") in ids}
    assert {d["handles"][0] for d in condensa["detalle"]} == manejadores
    # Con el orden declarado, el cálculo se hace y se reutiliza por composición.
    _muros(doc, {i: {"orden_capas": "exterior-interior"} for i in ids})
    condensa = _por_clave(C.evaluar(_documento(doc)))["he1_condensaciones"]
    assert condensa["estado"] in ("CUMPLE", "INCUMPLE") and "de 4 muros calculados" in condensa["valor"]
    lineas = C.lineas_texto(C.evaluar(_documento(doc)))
    assert lineas[0].startswith("Cumplimiento CTE:") and "no certifica" in lineas[-1]


def test_un_muro_que_incumple_aparece_en_rojo_con_su_elemento():
    doc, ids = caja()
    _muros(doc, {ids[2]: {"layers": [[0.29, "Ladrillo"]]}})
    _general(doc)
    opacos = _por_clave(C.evaluar(_documento(doc)))["he1_u_opacos"]
    assert opacos["estado"] == "INCUMPLE" and opacos["semaforo"] == "rojo"
    (linea,) = opacos["detalle"]
    assert "1,33 frente a 0,49" in linea["texto"] and linea["estado"] == "INCUMPLE"
    muro = next(e for e in doc.modelspace() if (arq.metadata(e) or {}).get("id") == ids[2])
    assert linea["handles"] == [muro.dxf.handle]
    assert C.localizables([opacos]) == [(opacos, linea)]


@pytest.mark.parametrize("altura, estado", [(0.8, "INCUMPLE"), (1.0, "REVISAR"), (1.1, "CUMPLE")])
def test_barreras_de_proteccion(altura, estado):
    doc, _ids = planta([(0, 0), (4, 0), (4, 3), (0, 3)])
    msp = doc.modelspace()
    plantilla = next(arq.metadata(e) for e in msp if (arq.metadata(e) or {}).get("kind") == "wall")
    registro = {**plantilla, "id": uuid.uuid4().hex, "a": [0, 5], "b": [4, 5], "height": altura,
                "wall_category": "defensa", "defense_type": "barandilla", "void_ratio": 0.8}
    arq._xdata(msp, msp.add_lwpolyline([(0, 5), (4, 5)]), registro)
    barreras = C.barreras(doc)
    assert barreras["estado"] == estado and barreras["valor"] == "1 defensa"
    assert len(barreras["detalle"]) == (0 if estado == "CUMPLE" else 1)


def test_peor_estado():
    assert C.peor(["CUMPLE", "REVISAR", "NO COMPROBADO"]) == "REVISAR"
    assert C.peor(["NO COMPROBADO", "NO APLICA"]) == "NO APLICA"
    assert C.peor([]) == "NO APLICA"
    assert C.peor(["PENDIENTE", "INCUMPLE"]) == "INCUMPLE"
    ayuda = C.fila("x", "DB-HE", "Ayuda", "—", "PENDIENTE", ayuda=True)
    verde = C.fila("y", "DB-HE", "Exigencia", "—", "CUMPLE")
    assert C.resumen([ayuda, verde]) == {"estado": "CUMPLE", "cuenta": {"verde": 1}}
