# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: un recinto con el contorno abierto se informa como aviso; ARQVALIDAR
#   no se interrumpe por él.
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


def _recinto_abierto(plugin):
    sesion = Session(plugin)
    muro = sesion.tool("MURO")
    muro.thickness = 0.30
    for p in [(0, 0), (5, 0), (5, 4), (0, 4), (0, 0)]:
        muro.on_point(p)
    muro.on_enter()
    puntos = [(0.2, 0.2), (4.8, 0.2), (4.8, 3.8), (0.2, 3.8)]
    habitacion = {"outer": puntos, "holes": [], "area": 16.56, "perimeter": 16.4}
    cambio, _ = modulo(plugin, "wall_tools").create_space(
        (2.5, 2.0), habitacion, name="Salón", number=1, height=2.7,
        boundary_mode="polyline",
    )
    sesion.history.execute(cambio)
    # Abrir el contorno del recinto: reproduce un recinto sin cerrar.
    espacio = next(e for e in sesion.document.doc.modelspace()
                   if (sesion.meta(e) or {}).get("kind") == "space")
    espacio.close(False)
    return sesion


def test_arqvalidar_informa_el_recinto_abierto_sin_interrumpirse(plugin):
    sesion = _recinto_abierto(plugin)
    quality = modulo(plugin, "quality")
    report = quality.audit_architecture(sesion.document)   # no debe lanzar
    assert any("Salón" in m for m in report["incidencias"])
