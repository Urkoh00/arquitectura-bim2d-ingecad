# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ALZADOARQ dibuja las aristas verticales de esquinas y extremos de muros (1.49.01).
import copy
import uuid
from pathlib import Path

import ezdxf
import pytest

from arquitectura_ingecad import architectural as arq
from arquitectura_ingecad.exchange import build
from arquitectura_ingecad.geom import vistas as V

DXF = Path(__file__).parent / 'dxf' / '34.dxf'


def planta(puntos, extra=()):
    """Dibujo en metros con muros de la plantilla de 34.dxf: el polígono cerrado y ``extra``."""
    origen = ezdxf.readfile(DXF)
    plantilla = next(arq.metadata(e) for e in origen.modelspace()
                     if (arq.metadata(e) or {}).get('kind') == 'wall')
    doc = ezdxf.new(setup=True)
    doc.header['$INSUNITS'] = 6
    for appid in origen.appids:
        if appid.dxf.name not in doc.appids:
            doc.appids.new(appid.dxf.name)
    msp = doc.modelspace()
    tramos = [(a, puntos[(i + 1) % len(puntos)]) for i, a in enumerate(puntos)] + list(extra)
    ids = []
    for a, b in tramos:
        datos = copy.deepcopy(plantilla)
        datos.update(a=list(a), b=list(b), id=uuid.uuid4().hex)
        arq._xdata(msp, msp.add_lwpolyline([a, b], dxfattribs={'layer': 'ARQ-MUROS3D'}), datos)
        ids.append(datos['id'])
    return doc, ids


@pytest.mark.parametrize('p, q, lado, esperadas', [
    ((12, -1), (12, 9), (0, 4), [0.85, 5.15, 9.15]),      # fachada escalonada: tres aristas
    ((-1, -2), (11, -2), (5, 5), [0.85, 11.15]),           # fachada recta: dos esquinas
])
def test_alzado_dibuja_las_esquinas(p, q, lado, esperadas):
    doc, _ids = planta([(0, 0), (10, 0), (10, 4), (6, 4), (6, 8), (0, 8)])
    vista = V.vista(build(doc)['elements'], V.Camara(p, q, lado, seccion=False))
    verticales = sorted({a[0] for a, b, _ in vista['vistos']
                         if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) > 0.5})
    assert verticales == pytest.approx(esperadas)
