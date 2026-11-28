# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la regeneración reconoce la misma estancia sin fronteras de redondeo.
import pytest

from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = anfitrion.plugin


@pytest.mark.parametrize(
    "desplazamiento,cota,duplicado",
    [(0.02, 0, True), (0.99, 0, True), (1.01, 0, False),
     (0, 0.99, True), (0, 1.01, False)],
)
def test_aviso_compara_contorno_y_cota_con_tolerancia(
    plugin, desplazamiento, cota, duplicado
):
    sesion = Session(plugin)
    tolerancia = modulo(plugin, "geom.soldadura").TOLERANCIA
    # El primer vértice cruza la frontera del antiguo redondeo de siete cifras.
    origen = 0.49 * tolerancia
    for numero, delta in enumerate((0.0, desplazamiento * tolerancia)):
        puntos = [(origen + delta, 0), (4 + delta, 0), (4 + delta, 3),
                  (origen + delta, 3)]
        region = modulo(plugin, "slabs").region(puntos)
        region["perimeter"] = modulo(plugin, "geom.spaces")._perimeter(region["outer"])
        cambio, _ = modulo(plugin, "wall_tools").create_space(
            (2, 1), region, name=f"Estancia {numero}", number=numero,
            height=2.7, base=numero * cota * tolerancia, boundary_mode="polyline"
        )
        sesion.history.execute(cambio)
    regeneracion = modulo(plugin, "wall_network").RegenerateContoursCommand()
    regeneracion._plan_spaces(sesion.document, None)
    avisos = [texto for texto in regeneracion.issues if "misma estancia" in texto]
    assert bool(avisos) is duplicado
