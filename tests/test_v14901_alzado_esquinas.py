# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ALZADOARQ dibuja las aristas verticales de esquinas y extremos de muros (1.49.01).
import copy
import uuid
from pathlib import Path

import ezdxf
import pytest
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo

plugin = integracion.plugin
DXF = Path(__file__).parent / 'dxf' / '34.dxf'


def _planta_en_l(plugin):
    arq = modulo(plugin, 'architectural')
    origen = ezdxf.readfile(DXF)
    plantilla = next(arq.metadata(e) for e in origen.modelspace()
                     if (arq.metadata(e) or {}).get('kind') == 'wall')
    doc = ezdxf.new(setup=True)
    doc.header['$INSUNITS'] = 6
    msp = doc.modelspace()
    puntos = [(0, 0), (10, 0), (10, 4), (6, 4), (6, 8), (0, 8)]
    for i, a in enumerate(puntos):
        b = puntos[(i + 1) % len(puntos)]
        datos = copy.deepcopy(plantilla)
        datos.update(a=list(a), b=list(b), id=uuid.uuid4().hex)
        arq._xdata(msp, msp.add_lwpolyline([a, b], dxfattribs={'layer': 'ARQ-MUROS3D'}), datos)
    return modulo(plugin, 'exchange').build(doc)


@pytest.mark.parametrize('p, q, lado, esperadas', [
    ((12, -1), (12, 9), (0, 4), [0.85, 5.15, 9.15]),      # fachada escalonada: tres aristas
    ((-1, -2), (11, -2), (5, 5), [0.85, 11.15]),           # fachada recta: dos esquinas
])
def test_alzado_dibuja_las_esquinas(plugin, p, q, lado, esperadas):
    V = modulo(plugin, 'geom.vistas')
    vista = V.vista(_planta_en_l(plugin)['elements'], V.Camara(p, q, lado, seccion=False))
    verticales = sorted({a[0] for a, b, _ in vista['vistos']
                         if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) > 0.5})
    assert verticales == pytest.approx(esperadas)
