# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: M5-b (parte sin LISP) — el diálogo de cubierta ofrece una pendiente y
#   un vuelo únicos por defecto (el caso habitual: todos los faldones iguales) y
#   solo despliega el detalle por arista bajo demanda.
import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


from tests.test_fichas import qt  # noqa: E402,F401


def _sesion_modelo(plugin, pendiente=0.5):
    sesion = Session(plugin)
    niveles = modulo(plugin, "levels")
    catalogo = niveles.load(sesion.document)
    cubiertas = modulo(plugin, "cubiertas")
    exterior = [(0.0, 0.0), (6.0, 0.0), (6.0, 4.0), (0.0, 4.0)]
    modelo = cubiertas.crear_fuente(exterior, nivel_id=catalogo["active"],
                                    origen=(0.0, 0.0), desfase=3.0, pendiente=pendiente)
    return sesion, modelo, catalogo


def _modelo(plugin, pendiente=0.5):
    _sesion, modelo, catalogo = _sesion_modelo(plugin, pendiente)
    return modelo, catalogo


def _campo(lista, clave):
    return next(c for c in lista if c.clave == clave)


def test_por_defecto_pendiente_unica_visible_y_detalle_oculto(plugin):
    ficha = modulo(plugin, "cubiertas_ficha")
    modelo, catalogo = _modelo(plugin)
    lista, datos = ficha.campos(modelo, catalogo)
    assert datos["detalle_por_lado"] is False
    assert datos["pendiente_unica"] == pytest.approx(0.5)
    # La pendiente única se ve; las pendientes por arista, no.
    assert _campo(lista, "pendiente_unica").visible(datos)
    por_lado = [c for c in lista if c.clave.endswith(".slope")]
    assert por_lado and not any(c.visible(datos) for c in por_lado)


def test_pendiente_unica_se_aplica_a_todos_los_faldones(plugin):
    ficha = modulo(plugin, "cubiertas_ficha")
    modelo, catalogo = _modelo(plugin)
    _lista, datos = ficha.campos(modelo, catalogo)
    datos["pendiente_unica"] = 0.7
    nuevo = ficha.aplicar_campos(modelo, datos)
    aleros = [lado for lado in nuevo["edges"] if lado["role"] == "eave"]
    assert aleros and all(lado["slope"] == pytest.approx(0.7) for lado in aleros)


def test_detalle_por_lado_despliega_las_aristas(plugin):
    ficha = modulo(plugin, "cubiertas_ficha")
    modelo, catalogo = _modelo(plugin)
    lista, datos = ficha.campos(modelo, catalogo)
    datos["detalle_por_lado"] = True
    por_lado = [c for c in lista if c.clave.endswith(".slope")]
    assert all(c.visible(datos) for c in por_lado)
    assert not _campo(lista, "pendiente_unica").visible(datos)


def test_pendientes_distintas_activan_el_detalle_por_defecto(plugin):
    ficha = modulo(plugin, "cubiertas_ficha")
    modelo, catalogo = _modelo(plugin)
    # Rompemos la uniformidad: una arista con otra pendiente.
    modelo["edges"][0]["slope"] = 0.9
    _lista, datos = ficha.campos(modelo, catalogo)
    assert datos["detalle_por_lado"] is True


def test_detalle_desactivado_no_cambia_el_papel_de_las_aristas(plugin):
    ficha = modulo(plugin, "cubiertas_ficha")
    modelo, catalogo = _modelo(plugin)
    modelo["edges"][0]["role"] = "gable"
    modelo["edges"][0]["slope"] = None
    _lista, datos = ficha.campos(modelo, catalogo)
    datos["detalle_por_lado"] = False
    datos["pendiente_unica"] = 0.6
    nuevo = ficha.aplicar_campos(modelo, datos)
    assert nuevo["edges"][0]["role"] == "gable"
    assert nuevo["edges"][0]["slope"] is None
    aleros = [lado for lado in nuevo["edges"] if lado["role"] == "eave"]
    assert all(lado["slope"] == pytest.approx(0.6) for lado in aleros)


def test_dialogo_oculta_las_aristas_por_defecto_y_las_despliega(plugin, qt):
    ficha = modulo(plugin, "cubiertas_ficha")
    sesion, modelo, _catalogo = _sesion_modelo(plugin)
    dialogo, _leer = ficha.formulario(sesion.tool("MURO").ctx, modelo)
    controles = dialogo._arq_cubierta["campos"]
    por_lado = [k for k in controles if k.endswith(".slope")]
    assert por_lado
    # Por defecto: pendiente única visible, aristas ocultas.
    assert not controles["pendiente_unica"].isHidden()
    assert all(controles[k].isHidden() for k in por_lado)
    # Al activar el detalle, se despliegan las aristas y se oculta la única.
    controles["detalle_por_lado"].setChecked(True)
    assert controles["pendiente_unica"].isHidden()
    assert not controles[por_lado[0]].isHidden()
    dialogo.reject()
