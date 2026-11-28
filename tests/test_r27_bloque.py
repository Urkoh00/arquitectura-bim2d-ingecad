# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: BLOQUE conserva su pregunta si se pulsa el dibujo antes de elegir tipo.
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session


def test_bloque_punto_sin_tipo_no_modifica_el_dibujo(plugin):
    sesion = Session(plugin)
    herramienta = sesion.tool('BLOQUE')
    herramienta.on_point((2., 3.))
    assert len(sesion.document.doc.modelspace()) == 0
    assert sesion.history.depth == 0
    assert any('tipo' in texto.lower() for texto in sesion.out[-2:])
    herramienta.on_option('1')
    herramienta.on_point((2., 3.))
    # Una pieza completa es ahora un bloque nativo; sus trazos viven en su definición.
    entidades = list(sesion.document.doc.modelspace())
    assert len(entidades) == 1 and entidades[0].dxftype() == 'INSERT'
    assert len(sesion.document.doc.blocks[entidades[0].dxf.name]) > 5
