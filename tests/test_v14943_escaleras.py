# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escalera de caracol y puntos nuevos en el recorrido de una escalera (v1.49.43).
import math

import pytest

from arquitectura_ingecad import escalera_tools as ET
from arquitectura_ingecad import escaleras as E
from arquitectura_ingecad import escaleras_agarres as EA
from arquitectura_ingecad.geom import solids
from arquitectura_ingecad.geom.soldadura import es_estanco
from tests.escenario_auditoria4 import Sesion
from tests.test_v14939_agarres_escalera import AGARRE, _arrastrar, _escalera, _iguales, _puntos

CARACOL = {"stair_type": "caracol", "width": 0.9, "core": 0.1, "turn": 300.0, "risers": 15, "rise": 2.8,
           "use": "restringido"}


# --- caracol ---------------------------------------------------------------------------------

def test_la_caracol_reparte_los_peldanos_en_sectores_iguales():
    d = E.normalizar(CARACOL)
    eje, lineas = E.eje_y_lineas(d)
    assert len(lineas) == 15 and E.tramos(d) == [15]
    angulos = [math.atan2(l.punto[0] - eje.centro[0], eje.centro[1] - l.punto[1]) for l in lineas]
    pasos = {round(math.degrees((b - a) % (2 * math.pi)), 6) for a, b in zip(angulos, angulos[1:])}
    assert pasos == {round(300 / 14, 6)}
    # Línea de huella en el centro (anchura menor de 1 m): radio 0,1 + 0,45.
    assert d["going"] == pytest.approx(0.55 * math.radians(300) / 14)
    for linea in lineas:                                   # contrahuellas radiales, del núcleo al borde
        assert math.dist(linea.izquierda, eje.centro) == pytest.approx(0.1)
        assert math.dist(linea.derecha, eje.centro) == pytest.approx(1.0)
    assert E.tipo_ifc(d) == "SPIRAL_STAIR" and E.nombre_tipo(d) == "De caracol"


@pytest.mark.parametrize("origen,grados,derecha", (((0.0, 0.0), 0.0, False), ((702345.12, 4301234.56), 37.0, True)))
def test_la_caracol_es_un_solido_cerrado(origen, grados, derecha):
    d = {**E.normalizar({**CARACOL, "mirrored": derecha}), "position": list(origen), "rotation": grados}
    prismas = E.celdas(d)
    caras = solids.boundary(prismas)
    volumen = math.fsum(abs(E._area(p)) * (z1 - z0) for p, (z0, z1) in prismas)
    from arquitectura_ingecad.exchange import _faces_json
    assert es_estanco(_faces_json(caras))[0] and volumen > 0
    # Planta: un sector de corona de 300°, sin solaparse.
    sector = math.radians(300) / 2 * (1.0 ** 2 - 0.1 ** 2)
    planta = math.fsum(abs(E._area(p)) for p in E.huella_planta(d))
    assert planta == pytest.approx(sector, rel=0.01)


def test_la_caracol_se_comprueba_como_tramo_curvo():
    filas = {f[0]: f for f in E.comprobaciones(E.normalizar(CARACOL))}
    assert "Huella en el lado ancho" in filas and "Huella en el lado estrecho" in filas
    general = {f[0]: f for f in E.comprobaciones(E.normalizar({**CARACOL, "use": "general", "width": 1.2,
                                                                  "risers": 17}))}
    assert "Huella a 50 cm del borde interior" in general


@pytest.mark.parametrize("extra,texto", (({"turn": 360.0}, "giro total"), ({"turn": 45.0}, "giro total"),
                                         ({"core": 2.0}, "núcleo")))
def test_la_caracol_rechaza_lo_que_no_se_construye(extra, texto):
    with pytest.raises(ValueError, match=texto):
        E.normalizar({**CARACOL, **extra})


def test_la_caracol_en_el_ifc(tmp_path):
    from tests.test_v14934_ifc_directo import _geometria, _modelo

    with Sesion() as s:
        ET.insertar(s.ctx, (3.0, 2.0), 0.0, dict(CARACOL))
        contrato, ifc, _avisos = _modelo(s, tmp_path / "caracol.ifc")
        _geometria(contrato, ifc)
        (escalera,) = ifc.by_type("IfcStair")
        assert escalera.PredefinedType == "SPIRAL_STAIR"


def test_la_ficha_ensena_la_vuelta_y_el_nucleo():
    from PySide6.QtWidgets import QApplication

    from arquitectura_ingecad.escaleras_ficha import formulario

    app = QApplication.instance() or QApplication([])
    ficha, leer = formulario(type("C", (), {"services": None})(), E.normalizar(CARACOL))
    c = ficha._arq
    assert not c["turn"].isHidden() and not c["core"].isHidden() and c["corner"].isHidden()
    c["turn"].setValue(270.0)
    assert leer()["turn"] == 270.0
    c["stair_type"].setCurrentIndex(c["stair_type"].findData("recta"))
    assert c["turn"].isHidden()
    app.processEvents()


def test_las_opciones_por_texto():
    campos = {c.clave for c in ET.campos_edicion()}
    assert {"turn", "core"} <= campos


# --- puntos nuevos --------------------------------------------------------------------------

def test_los_agarres_de_punto_nuevo():
    with Sesion() as s:
        e = _escalera(s, ((0, 0), (3, 0), (3, 2)))
        agarres = AGARRE.grips(e)
        nuevos = [g for g in agarres if g[2] == EA.NUEVO]
        assert [g[:2] for g in nuevos] == [pytest.approx((0.75, 0.0)), pytest.approx((3.0, 1.0))]
        assert agarres[3][2] == EA.TODA and agarres[3][:2] == pytest.approx((1.5, 0.0))
        antes = s.foto()
        _arrastrar(s, e, 5, (3.6, 1.0))                            # punto nuevo en el segundo lado
        assert _iguales(_puntos(e), [(0, 0), (3, 0), (3.6, 1.0), (3, 2)])
        s.h.undo()
        assert s.foto() == antes


@pytest.mark.parametrize("sitio,esperado", (
    ((1.5, 0.4), [(0, 0), (1.5, 0.4), (3, 0), (3, 2)]),             # en el lado más cercano
    ((-1.0, 0.0), [(-1.0, 0.0), (0, 0), (3, 0), (3, 2)]),          # antes del arranque
    ((3.0, 3.5), [(0, 0), (3, 0), (3, 2), (3.0, 3.5)]),            # más allá de la llegada
))
def test_insertar_un_punto(sitio, esperado):
    with Sesion() as s:
        datos = E.leer(_escalera(s, ((0, 0), (3, 0), (3, 2))))
        assert _iguales(EA.insertar(datos, sitio), esperado)


def test_la_orden_puntoescalera():
    with Sesion() as s:
        e = _escalera(s, ((0, 0), (3, 0), (3, 2)), risers=18)
        from arquitectura_ingecad.escalera_puntos_tools import PuntoEscaleraTool

        ctx = type("Ctx", (), {"document": s.d, "execute": s.h.execute, "echo": s.avisos.append,
                               "prompt": s.avisos.append, "set_prompt": s.avisos.append,
                               "finish": lambda self=None: None, "services": None})()
        herramienta = PuntoEscaleraTool(ctx)
        herramienta.start()
        herramienta.on_selection([e])
        herramienta.on_point((4.5, 3.6))                           # prolonga la llegada con un giro
        assert _iguales(_puntos(e), [(0, 0), (3, 0), (3, 2), (4.5, 3.6)])
        assert herramienta.on_option("Q")
        herramienta.on_point((3.1, 2.1))                           # quita el punto (3, 2)
        assert _iguales(_puntos(e), [(0, 0), (3, 0), (4.5, 3.6)])
        s.h.undo()
        assert len(_puntos(e)) == 4
        herramienta.on_point((4.5, 3.6))
        herramienta.on_point((3.0, 0.1))
        assert len(_puntos(e)) == 2
        herramienta.on_point((0.1, 0.1))
        assert "al menos dos" in " ".join(s.avisos[-2:]) and len(_puntos(e)) == 2
