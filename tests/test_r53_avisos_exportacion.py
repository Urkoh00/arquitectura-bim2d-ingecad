# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: avisa de límites virtuales y clases declaradas sin cambiar el contrato.
from types import SimpleNamespace

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def test_exportar_informa_limites_virtuales_y_mobiliario_proxy(plugin, tmp_path):
    sesion = Session(plugin)
    contexto = sesion.tool("MURO").ctx
    sesion.history.execute(modulo(plugin, "particiones_virtuales").create([(0, 0), (2, 0)]))
    datos = modulo(plugin, "muebles_catalogo").definicion("mesita")
    modulo(plugin, "muebles").insertar(contexto, (2, 2), datos)
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    exportacion = SimpleNamespace(
        document=sesion.document, echo=sesion.out.append, host=None, services=None
    )
    resultado = modulo(plugin, "bim_export").exportar_bim(
        exportacion, str(tmp_path / "modelo.arqbim")
    )
    assert resultado["elements"] == antes["elements"]
    assert resultado["virtual_partitions"] == antes["virtual_partitions"]
    mensajes = "\n".join(sesion.out)
    assert "viajan como referencia" in mensajes
    assert resultado["elements"][0]["ifc_class"] == "IfcFurniture"
    assert "piezas de mobiliario declaran" not in mensajes


def test_modelo_sin_esos_elementos_no_recibe_avisos_ajenos(plugin):
    assert modulo(plugin, "bim_export").avisos_limitaciones({"elements": []}) == []
