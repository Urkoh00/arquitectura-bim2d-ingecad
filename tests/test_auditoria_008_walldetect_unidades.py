# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 008: con `$INSUNITS=0` (sin unidades), el reconocimiento no debe
asumir siempre milímetros; un plano dibujado en metros no debe escalarse x1000.
"""
import ezdxf

from arquitectura_ingecad.vendor import walldetect


def _doc(span, insunits=0):
    doc = ezdxf.new()
    doc.header["$INSUNITS"] = insunits
    msp = doc.modelspace()
    msp.add_line((0, 0), (span, span))
    return doc


def test_sin_unidades_dibujo_en_metros_no_se_escala():
    # una vivienda de ~12 unidades con $INSUNITS=0: son metros, escala 1.0
    assert walldetect._unit(_doc(12.0, insunits=0)) == 1.0


def test_sin_unidades_dibujo_grande_se_toma_como_mm():
    # 12000 unidades con $INSUNITS=0: milímetros, escala 0.001
    assert walldetect._unit(_doc(12000.0, insunits=0)) == 0.001


def test_con_unidades_metros_declaradas_manda_la_cabecera():
    assert walldetect._unit(_doc(12.0, insunits=6)) == 1.0        # 6 = metros
    assert walldetect._unit(_doc(12000.0, insunits=4)) == 0.001   # 4 = milímetros
