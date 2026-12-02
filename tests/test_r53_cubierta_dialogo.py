# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el diálogo muestra el caso real y sus salidas sin cambiar la geometría por presentarlas.
import math

import pytest

from tests import test_ingecad_integration as integracion
from tests import test_r29b_fichas_perfil as perfiles
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin
qapp = perfiles.qapp


def caso(plugin):
    sesion = Session(plugin)
    catalogo = modulo(plugin, "levels").load(sesion.document)
    modelo = modulo(plugin, "cubiertas").crear_fuente(
        [(0, 0), (10, 0), (10, 8), (0, 8)],
        nivel_id=catalogo["active"],
        pendiente=0.32,
        desfase=2.85,
    )
    return sesion, modulo(plugin, "cubiertas").resolver(modelo)


def test_nueva_cubierta_por_contorno_ofrece_representacion_activada(plugin):
    sesion = Session(plugin)
    polilinea = sesion.document.doc.modelspace().add_lwpolyline(
        [(0, 0), (10, 0), (10, 8), (0, 8)], close=True
    )
    herramienta = sesion.tool("CUBIERTAARQ")
    herramienta._preparar_fuente(sesion.document, [polilinea])
    opciones = herramienta.modelo["representation"]
    assert opciones["enabled"]
    assert all(opciones[k] for k in ("curvas", "flechas", "cotas", "nombres"))
    assert not opciones["cuadro"]


def test_esquema_del_caso_analitico_usa_la_solucion_y_la_cota_real(plugin):
    _sesion, modelo = caso(plugin)
    datos = modulo(plugin, "cubiertas_esquema").datos_esquema(modelo, 0)
    assert datos["area_proyectada"] == pytest.approx(80)
    assert datos["area_real"] == pytest.approx(80 * math.hypot(1, 0.32))
    assert datos["cota_alero"] == pytest.approx(2.85)
    assert datos["cota_cumbrera"] == pytest.approx(4.13)
    assert datos["ancho_seccion"] == pytest.approx(8)


def test_dialogo_vincula_figura_pendiente_y_salidas_sin_alterar_el_solido(plugin, qapp):
    from PySide6.QtWidgets import QTabWidget

    sesion, modelo = caso(plugin)
    modulo_ficha = modulo(plugin, "cubiertas_ficha")
    dialogo, leer = modulo_ficha.formulario(sesion.tool("MURO").ctx, modelo)
    try:
        assert any(p.count() >= 3 for p in dialogo.findChildren(QTabWidget))
        estado = dialogo._arq_cubierta
        controles = estado["campos"]
        controles["rep_enabled"].setChecked(True)
        controles["rep_equidistancia"].setValue(0.10)
        controles["rep_cuadro"].setChecked(True)
        controles["pendiente_unica"].setText("32")
        qapp.processEvents()
        nuevo = leer()
        assert nuevo["representation"]["enabled"]
        assert nuevo["representation"]["equidistancia"] == pytest.approx(0.1)
        assert nuevo["representation"]["cuadro_insert"] is not None
        assert estado["esquema"].datos["cota_cumbrera"] == pytest.approx(4.13)
        cubiertas = modulo(plugin, "cubiertas")
        assert cubiertas.solido(nuevo) == cubiertas.solido(modelo)
        assert cubiertas.huella_entrada(nuevo) == cubiertas.huella_entrada(modelo)
        unidades = controles["rep_pendiente_unidad"]
        unidades.setCurrentIndex(unidades.findData("grados"))
        assert "°" in controles["pendiente_unica"].text()
        assert cubiertas.huella_entrada(leer()) == cubiertas.huella_entrada(modelo)
    finally:
        dialogo.close()
