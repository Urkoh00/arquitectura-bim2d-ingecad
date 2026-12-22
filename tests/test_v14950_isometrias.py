# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: v1.49.50: isometrías NE, NO, SE y SO desde el modelo (ISOMETRIAARQ).
import math

import pytest

from arquitectura_ingecad import isometrias as I
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.geom.perspectiva import ISOMETRICA, MEDIDA_REAL, CamaraParalela
from arquitectura_ingecad.vistas_arq import actualizar, vistas
from tests.escenario_auditoria4 import Sesion


def _caja(s, ancho=8.0, fondo=5.0):
    for a, b in (((0, 0), (ancho, 0)), ((ancho, 0), (ancho, fondo)), ((ancho, fondo), (0, fondo)),
                 ((0, fondo), (0, 0))):
        s.muro(a, b, 0.3)


def test_camara_isometrica_ejes_a_120_grados_y_medida_real():
    cam = CamaraParalela((0.0, 0.0, 0.0), (1.0, 1.0))
    o = cam.proyectar((0.0, 0.0, 0.0))
    ejes = [cam.proyectar(p) for p in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))]
    vectores = [(e[0] - o[0], e[1] - o[1]) for e in ejes]
    # Los tres ejes miden 1 en la imagen…
    assert [math.hypot(*v) for v in vectores] == pytest.approx([1.0, 1.0, 1.0])
    # …y forman 120° entre sí.
    for a, b in ((0, 1), (1, 2), (0, 2)):
        coseno = sum(x * y for x, y in zip(vectores[a], vectores[b]))
        assert math.degrees(math.acos(coseno)) == pytest.approx(120.0)
    # La vertical sube en la imagen y lo más cercano tiene menos profundidad.
    assert vectores[2][0] == pytest.approx(0.0) and vectores[2][1] > 0
    assert cam.proyectar((5, 5, 0))[2] < cam.proyectar((-5, -5, 0))[2]
    assert ISOMETRICA == pytest.approx(35.2644, abs=1e-4) and MEDIDA_REAL == pytest.approx(1.2247, abs=1e-4)


def test_camara_isometrica_rechaza_datos_malos():
    with pytest.raises(ValueError):
        CamaraParalela((0.0, 0.0, 0.0), (0.0, 0.0))
    with pytest.raises(ValueError):
        CamaraParalela((0.0, 0.0, 0.0), (1.0, 0.0), elevacion=90.0)
    with pytest.raises(ValueError):
        CamaraParalela((0.0, 0.0, 0.0), (1.0, 0.0)).encajar([])


def test_esquina_por_el_norte_del_proyecto():
    assert I.esquina_de((1, 1), 0.0) == "NE"
    assert I.esquina_de((-1, 1), 0.0) == "NO"
    assert I.esquina_de((1, -1), 0.0) == "SE"
    assert I.esquina_de((-1, -1), 0.0) == "SO"
    # Con el norte girado 90° (hacia +X), lo que estaba al NE queda al NO.
    assert I.esquina_de((1, 1), 90.0) == "NO"


def test_elegidas_de_texto():
    assert I.elegidas_de_texto("") == I.ESQUINAS
    assert I.elegidas_de_texto("todas") == I.ESQUINAS
    assert I.elegidas_de_texto("ne, so ne") == ("NE", "SO")
    with pytest.raises(ValueError):
        I.elegidas_de_texto("N")


def _lineas(s, vista_id):
    return [e for e in s.d.doc.modelspace()
            if (metadata(e) or {}).get("view_id") == vista_id and e.dxftype() == "LINE"
            and e.dxf.layer == "ARQ-VISTA-VISTO"]


def test_cuatro_isometrias_en_fila_un_deshacer_y_actualizar():
    with Sesion() as s:
        _caja(s)
        cambios = I.generar(s.ctx, (20.0, 0.0))
        assert [c.datos["nombre"] for c in cambios] == ["NE", "NO", "SE", "SO"]
        registradas = {m["nombre"]: m for _e, m in vistas(s.d.doc)}
        assert set(registradas) == {"NE", "NO", "SE", "SO"}
        assert all(m["perspectiva"]["proyeccion"] == "isometrica" for m in registradas.values())
        # Una caja de cuatro muros: cada isometría ve aristas, y van en fila sin solaparse.
        cajas = []
        for c in cambios:
            lineas = _lineas(s, c.datos["id"])
            assert lineas
            xs = [v for e in lineas for v in (e.dxf.start.x, e.dxf.end.x)]
            cajas.append((min(xs), max(xs)))
        assert all(a[1] < b[0] for a, b in zip(cajas, cajas[1:]))
        # Un solo Deshacer quita las cuatro.
        s.h.undo()
        assert vistas(s.d.doc) == []
        s.h.redo()
        # Actualizar tras alargar el edificio regenera la isometría con más medida.
        antes = {c.datos["id"]: len(_lineas(s, c.datos["id"])) for c in cambios}
        s.muro((8, 0), (12, 0), 0.3)
        actualizar(s.ctx)
        despues = {i: len(_lineas(s, i)) for i in antes}
        assert all(despues[i] > 0 for i in despues) and despues != antes


def test_titulo_de_isometria_y_solo_las_elegidas():
    with Sesion() as s:
        _caja(s)
        cambios = I.generar(s.ctx, (20.0, 0.0), ("SO",))
        assert [c.datos["nombre"] for c in cambios] == ["SO"]
        textos = [e.dxf.text for e in s.d.doc.modelspace() if e.dxftype() == "TEXT"]
        assert any(t.startswith("ISOMETRÍA SO") for t in textos)
        # Repetir la misma esquina da otro nombre.
        assert [c.datos["nombre"] for c in I.generar(s.ctx, (60.0, 0.0), ("SO",))] == ["SO (2)"]


def test_orden_isometriaarq_registrada():
    from arquitectura_ingecad import ayuda
    from arquitectura_ingecad.__init__ import TOOL_CLASSES

    assert "ISOMETRIAARQ" in {t.name for t in TOOL_CLASSES}
    assert "ISOMETRIAARQ" in ayuda.ordenes()
