# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la separación del serializador conserva la huella canónica y los rechazos de datos.
import hashlib
import json
from copy import deepcopy

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo

SPEC = cargar_perfil()


def test_huella_canonica_conserva_utf8_orden_y_rechaza_no_finitos(monkeypatch):
    # La serialización es un límite propio, independiente de Qt y del cálculo de la cámara.
    estado = modulo("vistas_estado")
    monkeypatch.setattr(estado, "dentro_del_alcance", lambda *_: True)
    datos = {"tipo": "seccion", "p": [0, 0], "q": [5, 0], "lado": [0, 1]}
    elementos = [{"id": "muro-ñ", "ifc_class": "IfcWall", "faces": []}]
    fuentes = [{"id": "muro-ñ", "kind": "wall", "tercero": {"texto": "áéíóú"}}]
    niveles = [{"id": "nivel-1", "name": "Planta ñ", "elevation": 0}]
    instantanea = {
        "schema": "arq.vista.entrada/v1",
        "camara": {k: datos.get(k) for k in ("tipo", "p", "q", "lado", "profundidad")},
        "fuentes": fuentes,
        "elementos": elementos,
        "niveles": niveles,
    }
    esperado = hashlib.sha256(
        json.dumps(
            instantanea,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    antes = deepcopy((datos, elementos, fuentes, niveles))
    lectura = {
        "elementos": elementos,
        "fuentes": {r["id"]: r for r in fuentes},
        "niveles": niveles,
    }
    resultado = {"cotas": (0, 0), "vistos": [], "cortes": []}
    assert (
        estado.entrada(None, datos, lectura, resultado)["input_fingerprint"] == esperado
    )
    assert (datos, elementos, fuentes, niveles) == antes
    niveles[0]["elevation"] = float("nan")
    with pytest.raises(ValueError):
        estado.entrada(None, datos, lectura, resultado)
