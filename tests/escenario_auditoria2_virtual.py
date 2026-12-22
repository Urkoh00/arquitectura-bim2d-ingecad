# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba la polilínea abierta, persistencia IGZ y exclusión del escritor IFC real.
import json
import os
import sys
from pathlib import Path

raiz = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGETRAZO_SRC'], str(raiz / 'arquitectura_ingetrazo')]
import arquitectura_bim as extension
import ifcopenshell
import ifcopenshell.validate
from core.bim import collect_objects
from core.scene import Scene
from formats.ifc import save_ifc
from formats.igz import load_into, save_scene

ruta = Path(sys.argv[1])
contrato = extension.read_contract(ruta)
original = json.dumps(contrato, sort_keys=True)
# También se verifica la misma traslación que reciben los sólidos topográficos.
offset = (1, 2, 0.5)
escena = extension.build_scene(contrato, offset)
virtuales = contrato.get('virtual_partitions', [])
ayudas = [g for g in escena.groups if g.layer == 'ARQ-PARTICIONES-VIRTUALES']
assert len(ayudas) == len(virtuales)
assert any(l.name == 'ARQ-PARTICIONES-VIRTUALES' for l in escena.layers) == bool(virtuales)
for grupo, registro in zip(ayudas, virtuales):
    assert grupo.ifc is None
    assert grupo.ext['arquitectura_ingecad']['source_id'] == registro['id']
    assert grupo.ext['arquitectura_ingecad']['kind'] == 'virtual_partition'
    assert grupo.ext['arquitectura_ingecad']['record'] == registro
    assert not grupo.locked and not grupo.mesh.faces
    assert len(grupo.mesh.edges) == len(registro['points']) - 1
    puntos = [(v.position.x(), v.position.y(), v.position.z()) for v in grupo.mesh.vertices]
    esperados = [(p[0] - offset[0], p[1] - offset[1], registro['base'] - offset[2])
                 for p in registro['points']]
    assert puntos == esperados, (puntos, esperados)
for registro in contrato['elements']:
    if registro['ifc_class'] == 'IfcSpace':
        grupo = next(g for g in escena.groups if g.ifc and g.ifc['guid'] == registro['guid'])
        from PySide6.QtGui import QVector3D

        esperados = {QVector3D(*(p[i] - offset[i] for i in range(3))).toTuple()
                     for cara in registro['faces'] for anillo in
                     [cara['outer'], *cara.get('holes', [])] for p in anillo}
        assert {v.position.toTuple() for v in grupo.mesh.vertices} == esperados
        assert grupo.ext['arquitectura_ingecad']['params'] == registro['params']
assert json.dumps(contrato, sort_keys=True) == original
save_scene(escena, ruta.with_suffix('.igz'))
reabierta = Scene()
load_into(reabierta, ruta.with_suffix('.igz'))
assert extension.check_scene(reabierta, contrato)
assert len(collect_objects(reabierta)) == len(contrato['elements'])
for ayuda in ayudas:
    copia = next(g for g in reabierta.groups if g.ext == ayuda.ext)
    assert copia.ifc is None and len(copia.mesh.edges) == len(ayuda.mesh.edges)
if ayudas:
    from core.history import History, MoveGroupCommand
    from PySide6.QtGui import QVector3D

    grupo = next(g for g in reabierta.groups if g.layer == 'ARQ-PARTICIONES-VIRTUALES')
    historial = History(reabierta)
    antes = [v.position.toTuple() for v in grupo.mesh.vertices]
    historial.execute(MoveGroupCommand(grupo, QVector3D(1, 0, 0)))
    despues = [v.position.toTuple() for v in grupo.mesh.vertices]
    assert despues != antes
    assert grupo.ext['arquitectura_ingecad']['source_id'] == virtuales[0]['id']
    historial.undo()
    assert [v.position.toTuple() for v in grupo.mesh.vertices] == antes
    historial.redo()
    assert [v.position.toTuple() for v in grupo.mesh.vertices] == despues
    historial.undo()
assert (reabierta.plugin_data['arquitectura_ingecad']['models'][contrato['project']['name']]
        ['virtual_partitions']) == virtuales
save_ifc(reabierta, str(ruta.with_suffix('.ifc')))
modelo = ifcopenshell.open(str(ruta.with_suffix('.ifc')))
assert not modelo.by_type('IfcVirtualElement')
informe = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(modelo, informe, express_rules=True)
assert not informe.statements, informe.statements
print(json.dumps({'ayudas': len(ayudas), 'ifc_valido': True, 'recinto_intacto': True}))
