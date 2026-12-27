# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las prestaciones y el clima se conservan en el dibujo, el catálogo y Deshacer.
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = anfitrion.plugin


def test_clima_y_objetivo_persisten_con_deshacer(plugin, tmp_path):
    from core.document import Document

    sesion = Session(plugin)
    parametros = modulo(plugin, "parameters_arq")
    ctx = sesion.tool("MURO").ctx
    parametros.guardar_verano(ctx, 4, 0.4)
    datos = parametros.load_defaults(sesion.document)["general"]
    assert (datos["severidad_verano"], datos["g_objetivo"]) == (4, 0.4)
    ruta = tmp_path / "clima.dxf"
    sesion.document.save_as(ruta)
    assert parametros.load_defaults(Document.load(ruta))["general"] == datos
    sesion.history.undo()
    assert parametros.load_defaults(sesion.document)["general"]["severidad_verano"] is None
    sesion.history.redo()
    assert parametros.load_defaults(sesion.document)["general"]["g_objetivo"] == 0.4


@pytest.mark.parametrize(
    "clave,valor",
    [
        ("severidad_verano", 0),
        ("severidad_verano", True),
        ("severidad_verano", "4"),
        ("g_objetivo", float("nan")),
        ("g_objetivo", 1.1),
    ],
)
def test_configuracion_no_admite_valores_falsos(plugin, clave, valor):
    parametros = modulo(plugin, "parameters_arq")
    datos = deepcopy(parametros.DEFAULTS)
    datos["general"][clave] = valor
    with pytest.raises(ValueError):
        parametros.validate_defaults(datos)


def test_prestaciones_se_crean_se_borran_y_persisten(plugin, tmp_path):
    from core.document import Document

    sesion = Session(plugin)
    api = modulo(plugin, "architectural_v10")
    metadatos = modulo(plugin, "architectural").metadata
    sesion.history.execute(api.create_wall((0, 0), (6, 0), thickness=0.4))
    muro = next(iter(sesion.walls().values()))
    orden = api.create_opening(
        muro, 1, 1.2, 0.8, 1.2, "window", he_uh=1.4, he_clase_aire=3, he_envolvente="si"
    )
    sesion.history.execute(orden)
    entidad = next(
        e for e in sesion.document.doc.modelspace() if (metadatos(e) or {}).get("kind") == "opening"
    )
    original = metadatos(entidad)
    assert original["he_uh"] == 1.4
    sin_cambio = api.edit_opening(entidad, niche_depth=None)
    sesion.history.execute(sin_cambio)
    assert 'niche_depth' not in metadatos(entidad)
    sesion.history.undo()
    sesion.history.execute(api.edit_opening(entidad, he_uh=None))
    assert metadatos(entidad)["he_uh"] is None
    sesion.history.undo()
    assert metadatos(entidad) == original
    ruta = tmp_path / "hueco.dxf"
    sesion.document.save_as(ruta)
    copia = Document.load(ruta)
    assert metadatos(copia.doc.entitydb[entidad.dxf.handle]) == original


def test_bibliotecahe_verano_no_depende_de_biblioteca_instalada(plugin):
    sesion = Session(plugin)
    biblioteca = modulo(plugin, "biblioteca_termica")
    parametros = modulo(plugin, "parameters_arq")
    biblioteca.biblioteca_he(sesion.tool("MURO").ctx, "verano", "4", "0.4")
    datos = parametros.load_defaults(sesion.document)["general"]
    assert datos["severidad_verano"] == 4 and datos["g_objetivo"] == 0.4


def test_codigo_compartido_valida_he_sin_cargar_el_anfitrion():
    raiz = Path(__file__).resolve().parents[1]
    programa = """
import sys
sys.path.insert(0, sys.argv[1])
from arq_shared import he_huecos, openings
registro = openings.normalise(dict(type='window', width=1.2, height=1.2, sill=1,
                                  he_envolvente='si', he_uh=1.5))
resultado = he_huecos.comprobar(registro, dict(zona_cte='C'))
assert registro['he_uh'] == 1.5
assert resultado['transmitancia']['estado'] == 'CUMPLE'
assert 'tools.base' not in sys.modules
assert 'core.plugins' not in sys.modules
"""
    proceso = subprocess.run(
        [sys.executable, "-X", "utf8", "-I", "-c", programa, str(raiz / "arquitectura_ingetrazo")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=30,
    )
    assert proceso.returncode == 0, proceso.stderr
