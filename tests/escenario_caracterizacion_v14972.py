# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: salidas previas de auditorías y transformaciones, sin depender de métodos heredados del anfitrión.
from copy import deepcopy
from unittest.mock import patch

import ezdxf

from tests.escenario_grande import _Identidades


def auditorias():
    from core.document import Document
    from arquitectura_ingecad import architectural, architectural_v10, integrity, quality

    resultados = []
    for caso in range(5):
        documento = Document.new()
        dibujo = documento.doc
        with patch('uuid.uuid4', _Identidades()):
            if caso:
                orden = architectural_v10.create_wall((0, 0), (5, 0), 0.3, 3)
                orden.do(documento)
                if caso == 2:
                    otra = architectural_v10.create_wall((0, 2), (5, 2), 0.3, 3)
                    otra.do(documento)
                    datos = architectural.metadata(otra.entity)
                    datos['id'] = architectural.metadata(orden.entity)['id']
                    architectural._xdata(dibujo.modelspace(), otra.entity, datos)
                if caso == 3:
                    portador = dibujo.modelspace().add_point((2, 0))
                    architectural._xdata(dibujo.modelspace(), portador, {
                        'kind': 'opening', 'id': 'huerfano', 'wall_id': 'ausente',
                        'type': 'door', 'offset': 1.0, 'width': 0.9, 'height': 2.1,
                        'sill': 0.0, 'side': 1, 'hinge': 'left'})
                if caso == 4:
                    orden.entity.set_xdata(architectural.APPID, [(1000, '{datos ilegibles')])
            resultados.append({'caso': caso, 'integridad': integrity.audit(dibujo),
                               'calidad': quality.audit_architecture(documento)})
    return resultados


def transformaciones():
    from arquitectura_ingecad.frame import Affine, transform_record

    registros = [
        {'kind': 'wall', 'id': 'm', 'a': [0, 0], 'b': [5, 0], 'thickness': 0.3,
         'height': 3.0, 'base': 0.0, 'bulge': 0.25, 'reference': 'izquierda',
         'cara_exterior': 'derecha', 'layers': [[0.1, 'A'], [0.2, 'B']]},
        {'kind': 'column', 'id': 'c', 'center': [2, 3], 'rotation': 30.0,
         'shape': 'rect', 'width': 0.3, 'depth': 0.4, 'height': 3.0, 'base': 0.0,
         'cover': 0.02, 'insulation_thickness': 0.04, 'polygon': [[0, 0]]},
        {'kind': 'column', 'id': 'c', 'center': [2, 3], 'shape': 'circle',
         'radius': 0.2, 'height': 3.0, 'base': 0.0},
        {'kind': 'column', 'id': 'c', 'center': [2, 3], 'shape': 'steel',
         'profile': 'IPE100', 'height': 3.0, 'base': 0.0},
        {'kind': 'opening', 'id': 'o', 'offset': 1.0, 'width': 1.7, 'height': 2.1,
         'sill': 0.1, 'leaf': 0.8, 'leaf2': 0.8, 'frame_width': 0.05,
         'frame_depth': 0.1, 'leaf_thickness': 0.04, 'chord': 1.7,
         'main_leaf': 'right', 'side': 1},
        {'kind': 'furniture', 'id': 'f', 'position': [2, 3], 'rotation': 25.0,
         'base': 3.2, 'height': 0.8, 'level_offset': 0.2, 'width': 1.0, 'depth': 0.6},
        {'kind': 'stair', 'id': 's', 'position': [2, 3], 'base': 0.2,
         'level_offset': 0.2, 'width': 1.0, 'going': 0.28, 'landing': 1.0,
         'gap': 0.1, 'rise': 3.0, 'waist': 0.15, 'path': [[0, 0], [3, 0]]},
        {'kind': 'ramp', 'id': 'r', 'position': [2, 3], 'base': 0.2,
         'level_offset': 0.2, 'width': 1.2, 'rise': 0.5, 'waist': 0.15,
         'slope': 0.08, 'max_run': 9.0, 'landing': 1.5, 'radius': 3.0},
        {'kind': 'drain', 'id': 'd', 'position': [2, 3], 'base': 0.0,
         'level_offset': 0.0},
        {'kind': 'elevator', 'id': 'e', 'position': [2, 3], 'base': 0.0,
         'level_offset': 0.0, 'shaft_width': 1.8, 'shaft_depth': 1.7,
         'cabin_width': 1.1, 'cabin_depth': 1.4, 'door_width': 0.8,
         'rise': 3.0, 'cabin_height': 2.2},
        {'kind': 'slab', 'id': 'l', 'thickness': 0.3, 'base': 3.0, 'height': 0.3},
        {'kind': 'space', 'id': 'p', 'base': 0.0, 'height': 3.0,
         'boundary': [[0, 0], [4, 0], [4, 3], [0, 3]], 'seed': [2, 1],
         'ref_vertex': [0, 0], 'islands': [[[1, 1], [1.2, 1], [1.2, 1.2]]]},
        {'kind': 'auxiliar', 'id': 'a', 'base': 0.0, 'height': 1.0},
    ]
    marcos = [
        ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)),
        ((2, 3, 4), (0, 1, 0), (-1, 0, 0), (0, 0, 1)),
        ((2, 3, 4), (2, 0, 0), (0, 2, 0), (0, 0, 2)),
        ((0, 0, 0), (2, 0, 0), (0, 3, 0), (0, 0, 1)),
        ((0, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1)),
        ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, -1)),
    ]
    salida = []
    for indice, registro in enumerate(registros):
        for numero, marco in enumerate(marcos):
            original = deepcopy(registro)
            try:
                valor = transform_record(registro, Affine(marco))
            except ValueError as error:
                valor = {'error': str(error)}
            assert registro == original
            salida.append({'registro': indice, 'marco': numero, 'resultado': valor})
    dibujo = ezdxf.new()
    eje = dibujo.modelspace().add_lwpolyline([(2, 1, -0.5), (6, 1, 0)], format='xyb')
    salida.append({'eje_cad_autoritativo': transform_record(registros[0], Affine(marcos[0]), eje)})
    return salida


CARACTERIZADORES = {'auditorias': auditorias, 'transformaciones': transformaciones}
