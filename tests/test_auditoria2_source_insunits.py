# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 2 (mejora #2, remate): tras convertir mm→m, el contrato recuerda el
origen con `source_insunits`; sin conversión no aparece."""
import ezdxf

from arquitectura_ingecad import exchange


def test_contrato_sin_conversion_no_lleva_source_insunits():
    datos = exchange.build(ezdxf.new())
    assert datos["units"] == "m"
    assert "source_insunits" not in datos


def test_contrato_convertido_recuerda_el_origen():
    datos = exchange.build(ezdxf.new(), source_insunits=4)
    assert datos["units"] == "m"
    assert datos["source_insunits"] == 4
