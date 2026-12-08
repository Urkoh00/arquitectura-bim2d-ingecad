# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CURVAS3D con ficha: cotas por orden, perspectiva 2D del terreno y un solo Deshacer.
import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo
from tests.test_fichas_tipos_usos import qapp  # noqa: F401  (fixture)
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session

cargar_perfil()
CN = modulo("curvas_nivel")


def _curvas():
    return [{"puntos": [(0, k), (5, k + 1), (10, k)], "z": 100.0 + 2 * k, "cerrada": False}
            for k in range(3)]


def test_cotas_automaticas():
    assert CN.cotas_automaticas(3, 100, 2.5) == [100, 102.5, 105]
    with pytest.raises(ValueError):
        CN.cotas_automaticas(3, 0, 0)


@pytest.mark.parametrize("tipo", ["axonometrica", "conica"])
def test_perspectiva_plana_con_origen_en_cero(tipo):
    vista = CN.perspectiva(_curvas(), tipo=tipo, exageracion=2)
    puntos = [p for l in vista["lineas"] for p in l]
    assert min(x for x, _y in puntos) == pytest.approx(0) and min(y for _x, y in puntos) == pytest.approx(0)
    assert len(vista["lineas"]) == 3 + 5         # curvas + base y cuatro aristas del zócalo


def test_la_exageracion_aumenta_la_altura_de_la_vista():
    baja = CN.medidas(CN.perspectiva(_curvas(), exageracion=1, zocalo=False)["lineas"])[1]
    alta = CN.medidas(CN.perspectiva(_curvas(), exageracion=5, zocalo=False)["lineas"])[1]
    assert alta > baja


def test_parametros_fuera_de_rango():
    with pytest.raises(ValueError):
        CN.perspectiva(_curvas(), inclinacion=90)
    with pytest.raises(ValueError):
        CN.perspectiva(_curvas(), exageracion=0)
    with pytest.raises(ValueError):
        CN.perspectiva([], tipo="axonometrica")


def _dibujar(sesion):
    espacio = sesion.document.doc.modelspace()
    return [espacio.add_lwpolyline([(0, k), (5, k + 1), (10, k)]) for k in range(3)]


def test_aplicar_eleva_rotula_y_dibuja_en_un_deshacer(plugin):
    sesion = Session(plugin)
    entidades = _dibujar(sesion)
    herramientas = modulo("curvas_tools")
    pares = [(e, {**herramientas.curva_de(e), "z": 100.0 + k}) for k, e in enumerate(entidades)]
    antes = len(sesion.document.doc.modelspace())
    sesion.history.execute(herramientas.orden(pares, {
        "elevar": True, "rotular": True, "perspectiva": True,
        "vista": {"tipo": "axonometrica", "azimut": 225, "inclinacion": 30, "exageracion": 1}}))
    assert [e.dxf.elevation for e in entidades] == [100.0, 101.0, 102.0]
    capas = [e.dxf.layer for e in sesion.document.doc.modelspace()]
    assert capas.count("ARQ-CURVAS3D") == 3 and "ARQ-VISTA-TERRENO" in capas
    vista = [e for e in sesion.document.doc.modelspace() if e.dxf.layer == "ARQ-VISTA-TERRENO"
             and e.dxftype() == "LWPOLYLINE"]
    assert min(p[0] for e in vista for p in e.get_points("xy")) > 10     # a la derecha del plano
    sesion.history.undo()
    assert [e.dxf.elevation for e in entidades] == [0.0, 0.0, 0.0]
    assert len(sesion.document.doc.modelspace()) == antes


def test_sin_ventana_lista_las_curvas(plugin):
    sesion = Session(plugin)
    sesion.tool("CURVAS3D").on_selection(_dibujar(sesion))
    assert sum("curva " in str(t) for t in sesion.out) == 3
    assert sesion.history.depth == 0


def test_ficha_propone_cotas_por_orden_y_previsualiza(plugin, qapp):
    sesion = Session(plugin)
    herramientas = modulo("curvas_tools")
    pares = [(e, herramientas.curva_de(e)) for e in _dibujar(sesion)]
    dialogo, leer = herramientas.formulario(sesion.tool("MURO").ctx, pares)
    try:
        campos = dialogo._arq
        assert [c["z"] for _e, c in pares] == [0.0, 1.0, 2.0]       # sin cotas: por orden
        campos["base"].setValue(100)
        campos["paso"].setValue(5)
        campos["asignar"]()
        assert [c["z"] for _e, c in pares] == [100.0, 105.0, 110.0]
        campos["tabla"].item(1, 3).setText("104,5")
        leer()
        assert pares[1][1]["z"] == 104.5
        assert campos["vista"].lineas
        campos["tabla"].setCurrentCell(2, 3)
        campos["mover"](-1)
        assert campos["tabla"].item(1, 3).text() == repr(110.0)
    finally:
        dialogo.close()
