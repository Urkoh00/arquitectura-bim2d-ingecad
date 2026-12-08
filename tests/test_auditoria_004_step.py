# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 004: el analizador STEP no debe abortar toda la importación por un
token malformado; usa ValueError (capturado), no `assert` ni `AttributeError`."""
import pytest

from arquitectura_ingecad import catalogo_constructivo as C


def test_lista_sin_parentesis_lanza_valueerror_no_assertion():
    lector = C._Lector("X", {})
    with pytest.raises(ValueError):
        lector.lista()


def test_referencia_almohadilla_malformada_lanza_valueerror():
    lector = C._Lector("# ", {})   # '#' sin dígitos
    with pytest.raises(ValueError):
        lector.valor()


def test_leer_step_aisla_la_entidad_ilegible_y_cuenta_el_resto():
    texto = (
        "ISO-10303-21;\nHEADER;\nFILE_SCHEMA(('IFC4'));\nENDSEC;\n"
        "DATA;\n"
        "#1=IFCMATERIAL('Hormigon');\n"
        "#2=IFCBADREF(#);\n"          # '#' malformado: antes AttributeError y abortaba
        "ENDSEC;\nEND-ISO-10303-21;\n"
    )
    entidades, _cabecera, avisos = C.leer_step(texto)
    assert 1 in entidades                      # la buena se lee
    assert avisos.get("entidades_ilegibles", 0) >= 1   # la mala se aísla
