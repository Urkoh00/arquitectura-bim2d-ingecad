# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la orden convierte exterior y patios juntos y conserva los contornos con un Deshacer.
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_r27_creacion_texto import responder
from tests.test_wall_tools import Session

plugin = integracion.plugin


def test_orden_de_linea_convierte_exterior_y_patio_en_un_solo_deshacer(plugin):
    sesion = Session(plugin)
    espacio = sesion.document.doc.modelspace()
    exterior = espacio.add_lwpolyline([(0, 0), (10, 0), (10, 10), (0, 10)], close=True)
    patio = espacio.add_lwpolyline([(3, 3), (7, 3), (7, 7), (3, 7)], close=True)
    profundidad = sesion.history.depth
    herramienta = sesion.tool('-CUBIERTAARQ')
    herramienta.on_selection([patio, exterior])
    if getattr(herramienta, "_campos_texto", None) is not None:
        responder(herramienta)
    cubiertas = [e for e in espacio if (sesion.meta(e) or {}).get('kind') == 'roof']
    assert len(cubiertas) == 1, sesion.out
    modelo = modulo(plugin, 'cubiertas_cad').leer(cubiertas[0])
    assert len(modelo['holes']) == 1
    assert modulo(plugin, 'cubiertas').medir(modelo)['area_planta'] == 84
    assert exterior.dxf.owner is None and patio.dxf.owner is None
    assert sesion.history.depth == profundidad + 1
    sesion.history.undo()
    assert exterior.dxf.owner is not None and patio.dxf.owner is not None
    assert not [e for e in espacio if (sesion.meta(e) or {}).get('kind') == 'roof']
    sesion.history.redo()
    fuente = next(e for e in espacio if (sesion.meta(e) or {}).get('kind') == 'roof')
    assert modulo(plugin, 'cubiertas_cad').leer(fuente)['id'] == modelo['id']


def test_dos_contornos_exteriores_no_se_convierten_en_un_patio_supuesto(plugin):
    sesion = Session(plugin)
    espacio = sesion.document.doc.modelspace()
    a = espacio.add_lwpolyline([(0, 0), (2, 0), (2, 2), (0, 2)], close=True)
    b = espacio.add_lwpolyline([(4, 0), (6, 0), (6, 2), (4, 2)], close=True)
    herramienta = sesion.tool('-CUBIERTAARQ')
    herramienta.on_selection([a, b])
    assert sesion.history.depth == 0
    assert a.dxf.owner is not None and b.dxf.owner is not None
    assert any('exterior' in texto.lower() for texto in sesion.out)
