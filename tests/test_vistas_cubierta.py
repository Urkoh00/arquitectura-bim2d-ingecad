# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: SECCIONARQ y ALZADOARQ incluyen la cubierta. El mismo sólido IfcRoof
#   que va a IngeTrazo (exchange.build) se corta en la sección —con su perfil de
#   alero a cumbrera— y aporta su silueta en el alzado, sin geometría aparte.
#   Falla si la cubierta no llega a la vista o no alcanza la cumbrera.
import pytest

from arquitectura_ingecad.geom import vistas as V
from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_r30_cubiertas_cad import crear_caso
from tests.test_wall_tools import Session

plugin = anfitrion.plugin
reactor_on = anfitrion.reactor_on


def _bbox(el):
    pts = [v for cara in el["faces"]
           for anillo in (cara["outer"], *cara["holes"]) for v in anillo]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def _cubierta(plugin):
    """Crea una cubierta por la vía real y devuelve (modelo exchange, elemento IfcRoof)."""
    sesion, _entidad = crear_caso(plugin)
    modelo = modulo(plugin, "exchange").build(sesion.document.doc)
    techos = [e for e in modelo["elements"] if e["ifc_class"] == "IfcRoof"]
    assert len(techos) == 1, "exchange.build debe emitir la cubierta como un IfcRoof"
    return modelo, techos[0]


def test_la_cubierta_es_un_solido_cerrado_con_caras(plugin):
    # La cubierta llega a la vista con las mismas caras 3D que van a IngeTrazo.
    _modelo, techo = _cubierta(plugin)
    assert techo["faces"], "la cubierta debe aportar caras 3D a la vista"
    assert techo["ifc_class"] in V.MASIVOS, "IfcRoof se corta como macizo en sección"
    _x0, _x1, _y0, _y1, z0, z1 = _bbox(techo)
    assert z1 > z0, "la cubierta inclinada tiene desnivel de alero a cumbrera"


def test_la_cubierta_se_corta_en_la_seccion(plugin):
    modelo, techo = _cubierta(plugin)
    x0, x1, y0, y1, z0, z1 = _bbox(techo)
    ym = (y0 + y1) / 2.0
    # línea de corte transversal por el centro de la cubierta, mirando a +y
    cam = V.Camara((x0 - 1.0, ym), (x1 + 1.0, ym), (x0 - 1.0, ym + 1.0), seccion=True)
    vista = V.vista(modelo["elements"], cam)
    assert vista["cortes"], "la cubierta no produce corte en la sección"
    zs = [v[1] for corte in vista["cortes"] for anillo in corte["anillos"] for v in anillo]
    # el perfil cortado va del alero (z0) a la cumbrera (z1)
    assert max(zs) == pytest.approx(z1, abs=1e-6), "el corte debe llegar a la cumbrera"
    assert min(zs) == pytest.approx(z0, abs=1e-6), "el corte debe bajar hasta el alero"


def test_la_cubierta_aporta_su_silueta_en_el_alzado(plugin):
    modelo, techo = _cubierta(plugin)
    x0, x1, y0, y1, z0, z1 = _bbox(techo)
    # alzado frontal (mirando a +y desde delante de la cubierta)
    cam = V.Camara((x0 - 1.0, y0 - 3.0), (x1 + 1.0, y0 - 3.0),
                   ((x0 + x1) / 2.0, y1), seccion=False)
    vista = V.vista(modelo["elements"], cam)
    assert not vista["cortes"], "un alzado no corta: solo proyecta"
    assert vista["vistos"], "la cubierta no aporta líneas vistas en el alzado"
    zs = [v[1] for a, b, _ident in vista["vistos"] for v in (a, b)]
    assert max(zs) == pytest.approx(z1, abs=1e-6), "la silueta debe llegar a la cumbrera"


def test_la_vista_situa_la_cumbrera_sobre_el_terreno(plugin):
    # cotas de la vista: la cubierta queda por encima de su base, no en ±0,00.
    modelo, techo = _cubierta(plugin)
    x0, x1, y0, y1, z0, z1 = _bbox(techo)
    ym = (y0 + y1) / 2.0
    vista = V.vista(modelo["elements"],
                    V.Camara((x0 - 1.0, ym), (x1 + 1.0, ym), (x0 - 1.0, ym + 1.0), seccion=True))
    assert vista["cotas"] == pytest.approx((z0, z1), abs=1e-6)


def _detalles(sesion, papel=None):
    arch = modulo(sesion.plugin, "architectural")
    out = []
    for e in sesion.document.doc.modelspace():
        m = arch.metadata(e) or {}
        if m.get("kind") == "arq_view_detail" and (papel is None or m["role"] == papel):
            out.append(e)
    return out


def test_seccionarq_dibuja_la_cubierta_cortada_con_un_solo_deshacer(plugin):
    # Camino real del comando SECCIONARQ sobre una cubierta: dibuja el corte en
    # las capas ARQ-VISTA-* y un solo Deshacer retira toda la vista.
    sesion, _entidad = crear_caso(plugin)
    modelo = modulo(plugin, "exchange").build(sesion.document.doc)
    techo = next(e for e in modelo["elements"] if e["ifc_class"] == "IfcRoof")
    x0, x1, y0, y1, z0, z1 = _bbox(techo)
    ym = (y0 + y1) / 2.0

    herramienta = sesion.tool("SECCIONARQ")
    for punto in ((x0 - 1.0, ym), (x1 + 1.0, ym), (x0 - 1.0, ym + 1.0),
                  (x1 + 5.0, 0.0)):
        herramienta.on_point(punto)

    cortes = _detalles(sesion, "corte")
    assert cortes, "SECCIONARQ no dibujó el corte de la cubierta"
    zs = [p[1] for e in cortes for p in e.get_points("xy")]
    assert max(zs) == pytest.approx(z1, abs=1e-6), "el corte dibujado llega a la cumbrera"
    assert all(e.dxf.layer.startswith("ARQ-VISTA-") for e in _detalles(sesion))

    sesion.history.undo()
    assert not _detalles(sesion), "un solo Deshacer debe retirar toda la vista"


def _edificio(plugin, numero=7):
    """Cubierta + muros de fachada hasta la cubierta (height_constraint='roof')."""
    from tests.test_r28b_b0_cubiertas import cargar
    sesion = Session(plugin)
    datos = cargar(numero)["model"]
    catalogo = modulo(plugin, "levels").load(sesion.document)
    datos.update(level_id=catalogo["active"], base_offset=3.0, mode="automatic", solution=None)
    transaccion = modulo(plugin, "transactions").apply_architectural_change
    contexto = sesion.tool("MURO").ctx
    transaccion(contexto, modulo(plugin, "cubiertas_cad").crear(datos), kind="roof")
    for a, b in modulo(plugin, "cubiertas").D.segmentos(
            [v["xy"] for v in datos["outer"]["vertices"]]):
        transaccion(contexto, modulo(plugin, "architectural_v10").create_wall(
            a, b, 0.2, reference="izquierda", wall_category="fachada",
            height_constraint="roof", roof_id=datos["id"]))
    return sesion


def test_la_seccion_integra_muros_hasta_cubierta_y_la_propia_cubierta(plugin):
    # Escena real: en la sección aparecen tanto los muros (cortados) como la
    # cubierta, desde la misma definición, y el conjunto llega a la cumbrera.
    sesion = _edificio(plugin)
    modelo = modulo(plugin, "exchange").build(sesion.document.doc)
    clases = {e["ifc_class"] for e in modelo["elements"]}
    assert {"IfcRoof", "IfcWall"} <= clases, "el edificio debe tener muros y cubierta"
    techo = next(e for e in modelo["elements"] if e["ifc_class"] == "IfcRoof")
    x0, x1, y0, y1, z0, z1 = _bbox(techo)
    ym = (y0 + y1) / 2.0
    vista = V.vista(modelo["elements"],
                    V.Camara((x0 - 1.0, ym), (x1 + 1.0, ym), (x0 - 1.0, ym + 1.0), seccion=True))
    assert len(vista["cortes"]) >= 2, "deben cortarse la cubierta y al menos un muro"
    zs = [v[1] for c in vista["cortes"] for anillo in c["anillos"] for v in anillo]
    assert max(zs) == pytest.approx(z1, abs=1e-6), "el corte del conjunto llega a la cumbrera"
    assert min(zs) == pytest.approx(0.0, abs=1e-6), "los muros bajan hasta el terreno (±0,00)"
