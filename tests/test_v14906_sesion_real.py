# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: TIPOLOGIAS y CUMPLIMIENTOCTE en una sesión de IngeCAD: selección por services, Deshacer y salto al elemento.
"""Recorridos con Document, History y ToolContext reales de IngeCAD.

El ToolContext de IngeCAD no tiene ``selection`` ni ``document``: la selección
y el documento llegan por ``services`` (el ToolController). Estas pruebas lo
imitan con ``selected_entities``, ``select_entities`` y ``request_selection``.
"""
import pytest
from core.layers import NewLayerCommand

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Services, Session


class Controlador(Services):
    """Los servicios de selección del ToolController que usan estas órdenes."""

    def __init__(self, document):
        super().__init__(document)
        self.seleccion = []
        self.pedidas = 0
        self.encuadres = []

    def selected_entities(self):
        return list(self.seleccion)

    def select_entities(self, entidades):
        self.seleccion = list(entidades)
        return len(self.seleccion)

    def zoom_to_window(self, rect):
        self.encuadres.append(rect)

    def request_selection(self):
        self.pedidas += 1


def sesion(plugin):
    s = Session(plugin)
    s.services = Controlador(s.document)
    muros = modulo(plugin, "architectural_v10")
    s.history.execute(NewLayerCommand(muros.WALL_LAYER))
    puntos = [(0, 0), (6, 0), (6, 5), (0, 5), (0, 0)]
    for inicio, final in zip(puntos, puntos[1:]):
        s.history.execute(muros.create_wall(inicio, final, 0.2, 3, 0, "eje", wall_category="fachada"))
    return s


def responder(herramienta, respuestas):
    for respuesta in respuestas:
        if respuesta == "":
            herramienta.on_enter()
        else:
            assert herramienta.on_option(respuesta) is not False, respuesta


def _espesores(s):
    return sorted(s.meta(e)["thickness"] for e in s.walls().values())


def test_tipologias_por_texto_con_seleccion_de_ingecad_y_deshacer(plugin):
    s = sesion(plugin)
    T = modulo(plugin, "tipologias")
    herramienta = s.tool("-TIPOLOGIAS")
    responder(herramienta, ["Nueva", "Muros", "Ladrillo 24", "", "Fachada (exterior)", "0,24 Ladrillo", "", "", "", ""])
    profundidad = s.history.depth
    # Asignar sin selección previa: la orden pide «designe» a IngeCAD y sigue en on_selection.
    responder(herramienta, ["Asignar"])
    assert s.services.pedidas == 1
    muros = list(s.walls().values())
    herramienta.on_selection(muros[:2])
    responder(herramienta, ["Ladrillo 24"])
    assert s.history.depth == profundidad + 1          # parámetros y muros: un solo Deshacer
    assert _espesores(s) == pytest.approx([0.2, 0.2, 0.24, 0.24])
    valores = modulo(plugin, "parameters_arq").load_defaults(s.document)
    assert {T.estado(valores, "muro", s.meta(e))["estado"] for e in muros[:2]} == {"vinculado"}
    # Con selección previa, Desde no la pide: copia el muro y lo vincula.
    s.services.seleccion = [muros[3]]
    responder(herramienta, ["Desde", "Muro 20"])
    assert s.services.pedidas == 1
    assert s.meta(muros[3])["type_name"] == "Muro 20"
    s.history.undo()
    s.history.undo()
    assert _espesores(s) == pytest.approx([0.2] * 4)
    assert all("tipologia" not in s.meta(e) for e in muros)


def test_cumplimiento_texto_salta_al_elemento_con_el_documento_de_services(plugin):
    s = sesion(plugin)
    herramienta = s.tool("-CUMPLIMIENTOCTE")
    assert any("Cumplimiento CTE:" in linea for linea in s.out)
    numerados = [linea for linea in s.out if linea.lstrip().startswith("[1]")]
    if not numerados:
        pytest.skip("El caso no tiene elementos localizables")
    responder(herramienta, ["1"])
    assert any("seleccionado y encuadrado" in linea for linea in s.out)
    assert s.services.seleccion and s.services.encuadres
