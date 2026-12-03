# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los datos ilegibles dejan diagnóstico y los fallos de programación no se ocultan.
from types import SimpleNamespace

import ezdxf
import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo

plugin = integracion.plugin


def test_pilar_ilegible_no_pasa_por_pequeno_y_deja_motivo(plugin):
    superficies = modulo(plugin, "superficies")
    diagnosticos = modulo(plugin, "incidencias_ejecucion")
    diagnosticos.limpiar()
    assert (
        superficies.small_columns([("pilar_ilegible", {"polygon": [["texto", 0]]})])
        == set()
    )
    registros = diagnosticos.consultar()
    assert registros[-1]["operacion"] == "superficies.small_columns"
    assert registros[-1]["identificador"] == "pilar_ilegible"
    assert registros[-1]["tipo"] == "ValueError"
    assert registros[-1]["ubicacion"]
    texto = modulo(plugin, "diagnostico").texto(
        {
            "versiones": {},
            "perfil": "Planos 2D",
            "extension": None,
            "dibujo_activo": False,
            "errores": {},
            "incidencias_ejecucion": registros,
        }
    )
    assert "pilar_ilegible" in texto and "ValueError" in texto


def test_bloque_no_descomponible_identifica_handle_y_dibujo(plugin):
    conversion = modulo(plugin, "conversion_plan")
    incidencias = modulo(plugin, "incidencias_ejecucion")
    incidencias.limpiar()
    documento = ezdxf.new()
    otro = ezdxf.new()

    def ilegible():
        raise ValueError("bloque sintético ilegible")

    entidad = SimpleNamespace(
        dxf=SimpleNamespace(layer="BLOQUES", handle="AA"),
        dxftype=lambda: "INSERT",
        virtual_entities=ilegible,
        doc=documento,
    )
    assert conversion.layers_present(SimpleNamespace(modelspace=lambda: [entidad])) == [
        "BLOQUES"
    ]
    assert incidencias.consultar(documento)[-1]["handle"] == "AA"
    assert not incidencias.consultar(otro)


def test_fallo_de_programacion_no_se_convierte_en_resultado_parcial(
    plugin, monkeypatch
):
    superficies = modulo(plugin, "superficies")
    poligonos = modulo(plugin, "geom.polygon")

    def fallo(_puntos):
        raise RuntimeError("defecto sintético de programación")

    monkeypatch.setattr(poligonos, "area", fallo)
    with pytest.raises(RuntimeError, match="programación"):
        superficies.small_columns([("pilar", {"polygon": [(0, 0), (1, 0), (0, 1)]})])


def test_diario_acotado_sin_persistir_ni_alterar_documento(plugin):
    incidencias = modulo(plugin, "incidencias_ejecucion")
    incidencias.limpiar()
    for i in range(90):
        incidencias.registrar(
            "operacion", ValueError("dato no válido"), identificador=str(i)
        )
    registros = incidencias.consultar()
    assert len(registros) == incidencias.MAX_INCIDENCIAS == 64
    assert registros[-1]["identificador"] == "89"
    registros[-1]["tipo"] = "alterado"
    assert incidencias.consultar()[-1]["tipo"] == "ValueError"
    incidencias.limpiar()
