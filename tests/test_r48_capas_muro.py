# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prepara capas coherentes y evita enviarlas si el validador real las rechaza.
from copy import deepcopy

import pytest

from arquitectura_ingetrazo import arquitectura_bim as extension
from tests.test_extension_entrega_ifc import REGLAS
from tests.test_r24_materiales import crear_muro


def analizar(texto):
    # Se carga al ejecutar el caso: en la base sin R48 debe fallar la prueba,
    # no la colección completa del archivo.
    from arquitectura_ingecad.version_ingetrazo import analizar as analizar_version

    return analizar_version(texto)


@pytest.mark.parametrize(
    "referencia,desplazamiento",
    [
        ("eje", -0.15),
        ("izquierda", 0),
        ("derecha", -0.3),
    ],
)
def test_nuevo_formato_conserva_capas_y_referencia(monkeypatch, referencia, desplazamiento):
    monkeypatch.setattr(extension, "_version_modelador", lambda: analizar("0.6.4.1"))
    elemento = crear_muro(referencia, 27)
    original = deepcopy(elemento)
    etiqueta = {}
    extension._etiqueta_material_muro(etiqueta, elemento)
    assert etiqueta["layer"] == {
        "axis": "AXIS2",
        "sense": "POSITIVE",
        "offset": desplazamiento,
        "thickness": 0.3,
    }
    assert etiqueta["layers"] == elemento["material_layers"]
    assert etiqueta["layers"] is not elemento["material_layers"]
    assert elemento == original


@pytest.mark.parametrize(
    "exterior,sentido,desplazamiento",
    [
        ("izquierda", "NEGATIVE", 0.15),
        ("derecha", "POSITIVE", -0.15),
    ],
)
def test_orden_exterior_interior_conserva_el_lado_fisico(
    monkeypatch, exterior, sentido, desplazamiento
):
    monkeypatch.setattr(extension, "_version_modelador", lambda: analizar("0.6.4.1"))
    elemento = crear_muro("eje", 0)
    elemento["params"].update(orden_capas="exterior-interior", cara_exterior_resuelta=exterior)
    etiqueta = {}
    extension._etiqueta_material_muro(etiqueta, elemento)
    assert etiqueta["layer"]["sense"] == sentido
    assert etiqueta["layer"]["offset"] == desplazamiento
    assert etiqueta["layers"] == elemento["material_layers"]


@pytest.mark.parametrize("version", ["0.6.3.3", "0.6.4.1-rc1", None])
def test_version_anterior_o_desconocida_no_activa_capas(monkeypatch, version):
    monkeypatch.setattr(extension, "_version_modelador", lambda: analizar(version))
    etiqueta = {}
    extension._etiqueta_material_muro(etiqueta, crear_muro("eje", 0))
    assert "layer" not in etiqueta and "layers" not in etiqueta
    assert "material_layers" in etiqueta


def test_entrega_se_activa_solo_si_la_validacion_es_positiva(monkeypatch):
    monkeypatch.setattr(extension, "_version_modelador", lambda: analizar("0.6.4.1"))
    elemento = crear_muro("eje", 0)
    etiqueta = {}
    extension._etiqueta_material_muro(etiqueta, elemento)
    extension._etiqueta_eje_muro(etiqueta, elemento, (0, 0, 0))
    # Simula una capacidad futura; no modifica el anfitrión instalado.
    monkeypatch.setattr(extension, "_problemas_capas_muro", lambda _datos: [])
    entrega = extension._entrega_ifc(elemento, etiqueta, REGLAS)
    assert entrega["layer"] == etiqueta["layer"] and entrega["layers"] == etiqueta["layers"]
    monkeypatch.setattr(extension, "_problemas_capas_muro", lambda _datos: ["No admitido"])
    entrega = extension._entrega_ifc(elemento, etiqueta, REGLAS)
    assert "layer" not in entrega and "layers" not in entrega
    assert "No admitido" in etiqueta["layer_warning"]


def test_exterior_desconocido_no_se_adivina(monkeypatch):
    monkeypatch.setattr(extension, "_version_modelador", lambda: analizar("0.6.4.1"))
    elemento = crear_muro("eje", 0)
    elemento["params"].update(orden_capas="exterior-interior", cara_exterior_resuelta=None)
    etiqueta = {}
    extension._etiqueta_material_muro(etiqueta, elemento)
    assert "layer" not in etiqueta
    assert "indeterminada" in etiqueta["layer_warning"]


@pytest.mark.parametrize(
    "capas",
    [
        [{"material": "", "thickness": 0.3}],
        [{"material": "A", "thickness": float("nan")}],
        [{"material": "A", "thickness": -0.3}],
        [{"material": "A", "thickness": 0.2}],
    ],
)
def test_no_se_inventa_un_material_ni_un_espesor(monkeypatch, capas):
    monkeypatch.setattr(extension, "_version_modelador", lambda: analizar("0.6.4.1"))
    elemento = crear_muro("eje", 0)
    elemento["material_layers"] = capas
    with pytest.raises(ValueError):
        extension._etiqueta_material_muro({}, elemento)
