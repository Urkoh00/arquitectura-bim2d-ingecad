# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: capa de representación de cubierta (cuadro de superficies, flechas de
#   pendiente, cotas de cumbrera y nombres de faldón) sobre el caso de referencia
#   del manual del LISP: planta 80 m² (10×8), pendiente 32 %, cuatro aguas.
import math
import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


def _modelo(plugin, pendiente=0.32):
    sesion = Session(plugin)
    cubiertas = modulo(plugin, "cubiertas")
    exterior = [(0.0, 0.0), (10.0, 0.0), (10.0, 8.0), (0.0, 8.0)]  # 80 m², semiluz 4
    modelo = cubiertas.crear_fuente(exterior, nivel_id="n", origen=(0.0, 0.0),
                                    desfase=0.0, pendiente=pendiente)
    return cubiertas.resolver(modelo)


def test_nombres_de_faldon_estables_y_unicos(plugin):
    rep = modulo(plugin, "cubiertas_representacion")
    modelo = _modelo(plugin)
    nombres = rep.nombrar_faldones(modelo)
    assert len(nombres) == 4
    assert sorted(nombres.values()) == ["F1", "F2", "F3", "F4"]
    # Estables: repetir la llamada da el mismo nombre por faldón.
    assert rep.nombrar_faldones(modelo) == nombres


def test_cuadro_superficies_real_y_proyectada_con_totales(plugin):
    rep = modulo(plugin, "cubiertas_representacion")
    modelo = _modelo(plugin)
    cuadro = rep.cuadro_superficies(modelo)
    assert len(cuadro["faldones"]) == 4
    # Proyectada total = área de planta = 80 m².
    assert cuadro["total_proyectada"] == pytest.approx(80.0, abs=1e-6)
    # Real total = 80·√(1+0,32²).
    assert cuadro["total_real"] == pytest.approx(80.0 * math.sqrt(1 + 0.32 ** 2), abs=1e-4)
    for fila in cuadro["faldones"]:
        assert fila["pendiente_pct"] == pytest.approx(32.0, abs=1e-6)
        assert fila["area_real"] >= fila["area_proyectada"]
        assert fila["nombre"].startswith("F")
    # La suma de filas reproduce los totales.
    assert math.fsum(f["area_proyectada"] for f in cuadro["faldones"]) == pytest.approx(80.0, abs=1e-6)


def test_flechas_de_pendiente_descendentes_con_porcentaje(plugin):
    rep = modulo(plugin, "cubiertas_representacion")
    cubiertas = modulo(plugin, "cubiertas")
    modelo = _modelo(plugin)
    flechas = rep.flechas_pendiente(modelo)
    assert len(flechas) == 4
    for flecha in flechas:
        assert flecha["pendiente_pct"] == pytest.approx(32.0, abs=1e-6)
        ox, oy, _oz = flecha["origen"]
        dx, dy = flecha["direccion"]
        assert math.hypot(dx, dy) == pytest.approx(1.0, abs=1e-9)
        # La flecha baja: avanzar en su dirección reduce la cota del faldón.
        plano = next(f["plane"] for f in modelo["solution"]["facets"]
                     if f["id"] == flecha["faldon_id"])
        antes = cubiertas.cota(plano, (ox, oy))
        despues = cubiertas.cota(plano, (ox + dx * 0.1, oy + dy * 0.1))
        assert despues < antes


def test_representacion_no_invalida_la_solucion(plugin):
    """La representación es presentación, no geometría: fijarla u editar su
    equidistancia no debe re-resolver la cubierta."""
    cubiertas = modulo(plugin, "cubiertas")
    modelo = _modelo(plugin)
    modelo["representation"] = {"enabled": True, "equidistancia": 0.20}
    cubiertas.validar_solucion(modelo)  # no lanza
    modelo["representation"]["equidistancia"] = 0.50
    cubiertas.validar_solucion(modelo)  # sigue sin lanzar


def test_cotas_de_cumbrera(plugin):
    rep = modulo(plugin, "cubiertas_representacion")
    modelo = _modelo(plugin)
    cumbreras = rep.cotas_cumbrera(modelo)
    # Un rectángulo a cuatro aguas tiene una cumbrera.
    assert len(cumbreras) == 1
    # Incremento sobre el alero (desfase 0 → alero en z=0): 4·0,32 = 1,28 m.
    assert cumbreras[0]["cota"] == pytest.approx(1.28, abs=1e-6)
