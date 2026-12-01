# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el dibujo de la representación de cubierta (curvas, flechas, cotas,
#   nombres, cuadro) crea entidades etiquetadas en sus capas, solo cuando el
#   modelo la activa. Caso de referencia del manual (80 m², 32 %).
import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


def _modelo(plugin, pendiente=0.32):
    cubiertas = modulo(plugin, "cubiertas")
    exterior = [(0.0, 0.0), (10.0, 0.0), (10.0, 8.0), (0.0, 8.0)]
    modelo = cubiertas.crear_fuente(exterior, nivel_id="n", origen=(0.0, 0.0),
                                    desfase=0.0, pendiente=pendiente)
    return cubiertas.resolver(modelo)


def _dibujar(plugin, opciones):
    sesion = Session(plugin)
    espacio = sesion.document.doc.modelspace()
    fuente = espacio.add_lwpolyline([(0, 0), (10, 0), (10, 8), (0, 8)], close=True)
    rep_cad = modulo(plugin, "cubiertas_representacion_cad")
    modelo = _modelo(plugin)
    modelo["representation"] = {**rep_cad.opciones_por_defecto(), **opciones}
    creadas = rep_cad.dibujar(espacio, fuente, modelo, elevacion=0.0)
    return sesion, espacio, creadas


def _por_capa(espacio, capa):
    return [e for e in espacio if e.dxf.layer == capa]


def test_desactivada_no_dibuja_nada(plugin):
    _sesion, espacio, creadas = _dibujar(plugin, {"enabled": False})
    assert creadas == []


def test_activada_dibuja_curvas_flechas_cotas_y_nombres(plugin):
    rep_cad = modulo(plugin, "cubiertas_representacion_cad")
    _sesion, espacio, creadas = _dibujar(plugin, {"enabled": True, "equidistancia": 0.20})
    # Curvas: 6 por faldón × 4 = 24 segmentos en su capa.
    assert len(_por_capa(espacio, "ARQ-CUB-NIVEL")) == 24
    # Nombres: un texto por faldón.
    nombres = _por_capa(espacio, "ARQ-CUB-NOMBRE")
    assert len(nombres) == 4
    assert {t.dxf.text for t in nombres} == {"F1", "F2", "F3", "F4"}
    # Cotas de cumbrera: una.
    cotas = _por_capa(espacio, "ARQ-CUB-COTA")
    assert len(cotas) == 1 and cotas[0].dxf.text == "+1.28"
    # Flechas: hay entidades en su capa, con al menos un rótulo "32%".
    flechas = _por_capa(espacio, "ARQ-CUB-PENDIENTE")
    assert flechas
    assert any(getattr(e.dxf, "text", None) == "32%" for e in flechas)
    # Todo lo creado está etiquetado como derivado de esta cubierta.
    meta = _sesion.meta
    assert creadas and all((meta(e) or {}).get("roof_id") for e in creadas)
    assert all((meta(e) or {}).get("derived") for e in creadas)


def test_cuadro_de_superficies_cuando_se_pide(plugin):
    _sesion, espacio, creadas = _dibujar(
        plugin, {"enabled": True, "cuadro": True, "cuadro_insert": [12.0, 8.0]})
    filas = _por_capa(espacio, "ARQ-CUB-CUADRO")
    # Cabecera (2) + 4 faldones + total = 7 líneas.
    assert len(filas) == 7
    assert any("TOTAL" in f.dxf.text and "80.00" in f.dxf.text for f in filas)
