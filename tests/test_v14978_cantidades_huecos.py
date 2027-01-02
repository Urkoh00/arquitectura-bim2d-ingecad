# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cada IfcOpeningElement del IFC directo lleva Qto_OpeningElementBaseQuantities con las medidas declaradas del hueco (v1.49.78, adenda F.3).
import datetime

import pytest

from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import exchange as X
from arquitectura_ingecad import ifc_directo as I
from tests.escenario_auditoria4 import Sesion

ifcopenshell = pytest.importorskip("ifcopenshell")
FECHA = datetime.datetime(2026, 12, 17, 12, tzinfo=datetime.timezone.utc)


def _cantidades(abertura):
    """{nombre: valor} de Qto_OpeningElementBaseQuantities; None si no lo tiene."""
    for rel in abertura.IsDefinedBy:
        grupo = rel.RelatingPropertyDefinition
        if grupo.is_a("IfcElementQuantity") and grupo.Name == "Qto_OpeningElementBaseQuantities":
            return {q.Name: q[3] for q in grupo.Quantities}
    return None


def _exportar(s, ruta):
    cuerpos = {}
    contrato = X.build(s.d.doc, project="Huecos", cuerpos=cuerpos)
    I.escribir(contrato, cuerpos, ruta, version="prueba", fecha=FECHA)
    return ifcopenshell.open(str(ruta))


@pytest.mark.parametrize("bulge", (0.0, 0.4))
def test_cada_hueco_lleva_ancho_alto_profundidad_y_area_declarados(tmp_path, bulge):
    with Sesion() as s:
        muro = s.aplicar(A.create_wall((0, 0), (6, 0), 0.3, 2.7, bulge=bulge, reference="izquierda"))
        s.aplicar(A.create_opening(muro, 1.5, 1.2, 0.9, 1.2, kind="window"))
        s.aplicar(A.create_opening(muro, 3.5, 0.825, 0.0, 2.1, kind="door"))
        m = _exportar(s, tmp_path / "h.ifc")
    medidas = sorted((_cantidades(o) for o in m.by_type("IfcOpeningElement")), key=lambda q: q["Width"])
    # Sin redondeos: el ancho es el declarado sobre el eje, también en el muro curvo.
    assert medidas == [
        {"Width": 0.825, "Height": 2.1, "Depth": 0.3, "Area": 0.825 * 2.1},
        {"Width": 1.2, "Height": 1.2, "Depth": 0.3, "Area": 1.2 * 1.2},
    ]
    assert all(q[3].__class__ is float for o in m.by_type("IfcOpeningElement")
               for r in o.IsDefinedBy if r.RelatingPropertyDefinition.is_a("IfcElementQuantity")
               for q in r.RelatingPropertyDefinition.Quantities)


def test_sin_volumen_que_no_se_declara(tmp_path):
    """El volumen no se inventa: se omite (regla 5), no se escribe 0."""
    with Sesion() as s:
        muro = s.aplicar(A.create_wall((0, 0), (4, 0), 0.24, 2.7))
        s.aplicar(A.create_opening(muro, 1.0, 1.0, 1.0, 1.0, kind="window"))
        m = _exportar(s, tmp_path / "v.ifc")
    (abertura,) = m.by_type("IfcOpeningElement")
    assert "Volume" not in _cantidades(abertura)
