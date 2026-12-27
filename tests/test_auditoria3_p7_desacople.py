# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la separación de módulos conserva clases, comandos y operaciones nativas.
import ast
import inspect
from pathlib import Path

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo

plugin = integracion.plugin


def test_herramientas_heredadas_salen_del_registro_sin_copiar_clases(plugin):
    registro = modulo(plugin, "__init__")
    # El cargador puede dar otro nombre al paquete; las clases registradas son
    # la misma implementación, no adaptadores recreados al importar el módulo.
    heredadas = modulo(plugin, "legacy_tools")
    paquete = __import__(
        plugin.tools["MURO"].__module__.rsplit(".", 1)[0], fromlist=["x"]
    )
    assert paquete.ArchitectureTool is heredadas.ArchitectureTool
    for nombre in ("CAPASARQ", "CAPASAUTO", "-CURVAS3D", "-VERTPOLY", "AYUDAARQ"):
        assert plugin.tools[nombre].__module__ == heredadas.__name__
    arbol = ast.parse(Path(paquete.__file__).read_text(encoding="utf-8"))
    assert not any(isinstance(n, ast.ClassDef) for n in arbol.body)
    assert registro.PLUGIN.id == paquete.PLUGIN.id


def test_utilidades_de_murol_y_clonado_no_se_duplican(plugin):
    ordenes = modulo(plugin, "wall_tools")
    operaciones = modulo(plugin, "wall_operaciones")
    esquemas = modulo(plugin, "esquemas_modelo")
    for nombre in (
        "walls_in",
        "line_of",
        "spec_of",
        "sub_wall",
        "specs_in",
        "reshape_wall",
        "apply",
    ):
        assert getattr(ordenes, nombre) is getattr(operaciones, nombre)
    assert ordenes._props is esquemas.propiedades_clonado_muro
    for clase in ("ParteMuroTool", "BorraTramoTool"):
        assert "split_wall" in inspect.getsource(getattr(ordenes, clase))
