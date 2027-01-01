# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: regresiones de la limpieza de E: datos exactos, recintos y operaciones deshacibles.
from copy import deepcopy

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session


def test_normalizar_no_redondea_el_espesor_de_las_capas(plugin):
    parametros = modulo(plugin, "parameters_arq")
    capas = [[0.11500023, "Hoja"], [0.07000011, "Partición"]]
    original = deepcopy(capas)
    tipo = parametros.normalise_type({"name": "Preciso", "layers": capas})
    assert tipo["thickness"] == 0.18500034
    assert tipo["layers"] == original


def test_el_listado_agrupa_espesores_por_tolerancia_sin_modificarlos(plugin):
    parametros = modulo(plugin, "parameters_arq")
    tipos = [{"name": "Uno", "thickness": 0.3}, {"name": "Dos", "thickness": 0.30000000000000004}]
    antes = deepcopy(tipos)
    assert parametros.wall_types_text(tipos).count("[") == 1
    assert tipos == antes


@pytest.mark.parametrize(
    "espesores,total",
    [
        ([0.025, 0.07, 0.025], 0.12),
        ([0.025000001, 0.07, 0.025000002], 0.120000003),
    ],
)
def test_suma_de_espesores_decimales_sin_limitar_su_precision(plugin, espesores, total):
    parametros = modulo(plugin, "parameters_arq")
    tipo = parametros.normalise_type(
        {"name": "Capas declaradas", "layers": [[espesor, "Material"] for espesor in espesores]}
    )
    assert tipo["thickness"] == total


def test_espesor_declarado_coherente_no_se_recalcula_al_leer_el_tipo(plugin):
    parametros = modulo(plugin, "parameters_arq")
    declarado = {"name": "Espesor declarado", "thickness": 0.185,
                 "layers": [[0.11500023, "Hoja"], [0.07000011, "Partición"]]}
    tipo = parametros.normalise_type(declarado)
    assert tipo["thickness"] == declarado["thickness"]
    assert tipo["layers"] == declarado["layers"]


@pytest.mark.parametrize("texto", ["Espesor", "2.5", "1", "infinito"])
def test_la_respuesta_al_numero_de_partes_no_se_reinterpreta_como_otra_opcion(plugin, texto):
    sesion = Session(plugin)
    herramienta = sesion.tool("DIVIDEMURO")
    antes = (herramienta.parts, herramienta.thickness)
    assert herramienta.on_option("Número de partes")
    assert herramienta.on_option(texto)
    assert (herramienta.parts, herramienta.thickness) == antes
    assert herramienta.pending is None
    assert any("entero" in str(mensaje) for mensaje in sesion.out)


@pytest.mark.parametrize('vuelo', [0.0, 0.035])
def test_crear_similar_defensa_conserva_la_albardilla(plugin, monkeypatch, vuelo):
    sesion = Session(plugin)
    dc = modulo(plugin, "double_click")
    datos = {
        "thickness": 0.2,
        "height": 1.1,
        "defense_type": "antepecho",
        "coping": "derecha",
        "coping_overhang": vuelo,
    }
    monkeypatch.setitem(dc._PRESETS, "DEFENSA", datos)
    herramienta = sesion.tool("DEFENSA")
    assert herramienta.bim["coping"] == "derecha"
    assert herramienta.bim["coping_overhang"] == vuelo


@pytest.mark.parametrize("etiquetas", [None, [(1000, "{ilegible")], [(1000, "{}")]])
def test_deshacer_parcela_restituye_el_xdata_original_incluso_si_es_ilegible(plugin, etiquetas):
    sesion = Session(plugin)
    parcelas = modulo(plugin, "parcelario_tools")
    entidad = sesion.document.doc.modelspace().add_lwpolyline([(0, 0), (3, 0), (3, 2)], close=False)
    if etiquetas is not None:
        sesion.document.doc.appids.new(parcelas.APPID)
        entidad.set_xdata(parcelas.APPID, etiquetas)
    puntos = list(entidad.get_points("xyseb"))
    orden = parcelas.GuardarParcela(entidad, [(0, 0), (4, 0), (4, 3)], {"referencia": "Inventada"})
    sesion.history.execute(orden)
    sesion.history.undo()
    assert list(entidad.get_points("xyseb")) == puntos
    assert not entidad.closed
    assert entidad.has_xdata(parcelas.APPID) == (etiquetas is not None)
    if etiquetas is not None:
        assert list(entidad.get_xdata(parcelas.APPID)) == etiquetas
    sesion.history.redo()
    sesion.history.undo()
    if etiquetas is not None:
        assert list(entidad.get_xdata(parcelas.APPID)) == etiquetas


def test_recinto_existente_se_reconoce_con_otro_inicio_y_sentido_del_anillo(plugin, monkeypatch):
    from tests.test_defensas_y_particiones import _box

    sesion = Session(plugin)
    _box(sesion)
    recinto = sesion.tool("RECINTO")
    recinto.on_point((3, 2))
    antes = sesion.history.depth
    envolvente = modulo(plugin, "space_envelope")
    leer = envolvente.outline

    def otro_inicio(*args, **kwargs):
        datos, motivo = leer(*args, **kwargs)
        if datos:
            datos = deepcopy(datos)
            vertices = list(reversed(datos["outer"]))
            datos["outer"] = [[x + 1e-8, y] for x, y in vertices[1:] + vertices[:1]]
        return datos, motivo

    monkeypatch.setattr(envolvente, "outline", otro_inicio)
    recinto.on_point((3, 2))
    assert sesion.history.depth == antes
    assert any("ya es el recinto" in str(mensaje) for mensaje in sesion.out)


def test_duplicar_tipologias_repetidamente_da_nombres_y_identidades_distintos(plugin, monkeypatch):
    from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QPushButton, QTableWidget

    QApplication.instance() or QApplication([])
    sesion = Session(plugin)
    interfaz = modulo(plugin, "tipologias_tools")
    parametros = modulo(plugin, "parameters_arq")
    valores = parametros.load_defaults(sesion.document)
    cantidad_inicial = len(valores["wall_types"])
    avisos = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: avisos.append(args[-1]))

    def aceptar(cuadro):
        tabla = cuadro.findChild(QTableWidget)
        tabla.selectRow(0)
        boton = next(b for b in cuadro.findChildren(QPushButton) if b.text() == "Duplicar")
        boton.click()
        tabla.selectRow(0)
        boton.click()
        return QDialog.Accepted

    monkeypatch.setattr(QDialog, "exec", aceptar)
    familias, _opciones = interfaz.ficha(None, valores, sesion.document)
    tipos = familias["muro"]
    assert not avisos
    assert len(tipos) == cantidad_inicial + 2
    assert len({tipo["name"] for tipo in tipos}) == len(tipos)
    assert len({tipo["id"] for tipo in tipos}) == len(tipos)


def test_registro_no_reexporta_nombres_de_la_biblioteca_estandar(plugin):
    registro = modulo(plugin, "registro_ordenes")
    assert not {"Path", "math", "os", "defaultdict"} & set(registro.__all__)
