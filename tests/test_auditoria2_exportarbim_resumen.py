# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 2 (mejora #1): al exportar, el resumen dice cuántas particiones
virtuales se omiten y cuántas piezas declaran una clase IFC distinta de la que
se transfiere. No bloquea; el usuario decide."""
from arquitectura_ingecad.bim_export import avisos_limitaciones


def test_resumen_cuenta_particiones_virtuales_y_clases_declaradas():
    datos = {
        "virtual_partitions": [{"id": "a"}, {"id": "b"}],
        "elements": [
            {"ifc_class": "IfcBuildingElementProxy",
             "psets": {"ARQ_Mobiliario": {"ClaseIFCDeclarada": "IfcSanitaryTerminal"}}},
            {"ifc_class": "IfcWall", "psets": {}},
        ],
    }
    avisos = avisos_limitaciones(datos)
    texto = " ".join(avisos)
    assert "2" in texto and "virtual" in texto.lower()   # recuento de límites virtuales
    assert "1 piez" in texto and "IfcSanitaryTerminal" in texto


def test_sin_limitaciones_no_avisa():
    datos = {"elements": [{"ifc_class": "IfcWall", "psets": {}}]}
    assert avisos_limitaciones(datos) == []
