# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la clasificación por capa o designación llega al muro curvo y a su capa nativa.
import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def plano_clasificado(plugin, asignacion, rangos):
    sesion = Session(plugin)
    dibujo = sesion.document.doc
    conversion = modulo(plugin, "conversion_plan")
    clasificacion = conversion.Classification()
    for nombre, papel, centro, radio, espesor in (
        ("Origen partición", "particiones", (0, 0), 4, 0.15),
        ("Origen medianera", "medianeras", (20, 0), 5, 0.3),
    ):
        dibujo.layers.new(nombre)
        for desplazamiento in (-espesor / 2, espesor / 2):
            arco = dibujo.modelspace().add_arc(
                centro, radio + desplazamiento, 10, 100, dxfattribs={"layer": nombre}
            )
            if asignacion == "designacion":
                clasificacion.assign([arco.dxf.handle], papel)
        if asignacion == "capa":
            clasificacion.layers[nombre] = papel
    if rangos:
        clasificacion.thickness_ranges = {
            "particiones": [0.07, 0.2],
            "medianeras": [0.2, 0.5],
        }
    propuesta = conversion.analyse(
        dibujo, (-7, -7), (27, 8), clasificacion, origin="conservar"
    )
    return sesion, conversion, propuesta


@pytest.mark.parametrize("asignacion", ["capa", "designacion"])
@pytest.mark.parametrize("rangos", [False, True])
def test_conversion_curva_conserva_categoria_nombre_y_capa(
    plugin, asignacion, rangos, tmp_path
):
    import ezdxf

    sesion, conversion, propuesta = plano_clasificado(plugin, asignacion, rangos)
    assert len(propuesta.result[3]) == 2
    antes = conversion.fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth
    assert conversion.commit(sesion.tool("LINEASAMURO").ctx, propuesta)
    assert sesion.history.depth == profundidad + 1
    registros = [sesion.meta(e) for e in sesion.walls().values()]
    assert {r["wall_category"] for r in registros} == {"particion", "medianera"}
    for entidad in sesion.walls().values():
        datos = sesion.meta(entidad)
        papel = "particiones" if datos["a"][0] < 10 else "medianeras"
        categoria = "particion" if papel == "particiones" else "medianera"
        capa = "ARQ-PARTICIONES" if papel == "particiones" else "ARQ-MEDIANERAS"
        assert datos["wall_role"] == papel
        assert datos["wall_category"] == categoria
        assert datos["name"] == datos["type_name"] == conversion.ROLES[papel]
        assert entidad.dxf.layer.split("@")[0] == capa
        assert datos["bulge"] != 0
    assert set(propuesta.curved_roles) == {"particiones", "medianeras"}
    contrato = modulo(plugin, "exchange").build(sesion.document.doc)
    assert {e["enums"]["PredefinedType"] for e in contrato["elements"]} == {
        "USERDEFINED",
        "PARTITIONING",
    }
    ruta = tmp_path / "clasificacion_curvas.dxf"
    sesion.document.doc.saveas(ruta)
    assert (
        modulo(plugin, "exchange").build(ezdxf.readfile(ruta))["elements"]
        == contrato["elements"]
    )
    sesion.history.undo()
    assert conversion.fingerprint(sesion.document.doc) == antes
    sesion.history.redo()
    assert modulo(plugin, "exchange").build(sesion.document.doc) == contrato


def test_plan_sin_clasificacion_curva_no_inventa_categoria(plugin):
    sesion, conversion, propuesta = plano_clasificado(plugin, "capa", False)
    propuesta.curved_roles = []
    antes = conversion.fingerprint(sesion.document.doc)
    with pytest.raises(ValueError, match="Clasificación de muros curvos incompleta"):
        conversion.commit(sesion.tool("LINEASAMURO").ctx, propuesta)
    assert conversion.fingerprint(sesion.document.doc) == antes
