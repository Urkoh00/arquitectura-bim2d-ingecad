# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba el IFC multicapa real del plugin contra la propuesta aislada de IngeTrazo.
import json
import math
import os
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGETRAZO_SRC'], str(RAIZ / 'arquitectura_ingetrazo')]

import arquitectura_bim as extension
import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.placement
import ifcopenshell.validate
import numpy as np
from core.bim import collect_objects
from core.ifc_identity import element_guids
from core.scene import Scene
from core.takeoff import takeoff
from formats.ifc import save_ifc
from formats.igz import load_into, save_scene


ruta = Path(sys.argv[1])
contrato = extension.read_contract(ruta)
escena = extension.build_scene(contrato)
save_scene(escena, ruta.with_suffix('.igz'))
leida = Scene()
load_into(leida, ruta.with_suffix('.igz'))
extension.check_scene(leida, contrato)
fuentes = {elemento['id']: elemento for elemento in contrato['elements']}
objetos = collect_objects(leida)
origenes = {guid: objeto['group'] for objeto, guid in zip(objetos, element_guids(leida, objetos))}
assert len(origenes) == 9
assert all(grupo.ifc['delivery'].get('layers') for grupo in leida.groups)
metrado = {elemento['global_id']: elemento for elemento in takeoff(leida)['elements']}
resultados = []
for esquema in ('IFC4', 'IFC4X3_ADD2'):
    destino = ruta.with_suffix('.' + esquema + '.ifc')
    save_ifc(leida, str(destino), schema=esquema)
    modelo = ifcopenshell.open(str(destino))
    registro = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(modelo, registro, express_rules=True)
    assert not registro.statements, registro.statements
    comparadas = 0
    for entidad in modelo.by_type('IfcWall'):
        grupo = origenes[entidad.GlobalId]
        fuente = fuentes[grupo.ext['arquitectura_ingecad']['source_id']]
        uso = ifcopenshell.util.element.get_material(entidad)
        assert uso.is_a('IfcMaterialLayerSetUsage')
        esperado = grupo.ifc['layer']
        assert uso.LayerSetDirection == esperado['axis']
        assert uso.DirectionSense == esperado['sense']
        assert math.isclose(uso.OffsetFromReferenceLine, esperado['offset'], abs_tol=1e-9)
        assert [capa.Material.Name for capa in uso.ForLayerSet.MaterialLayers] == [
            capa['material'] for capa in fuente['material_layers']]
        assert [capa.LayerThickness for capa in uso.ForLayerSet.MaterialLayers] == [
            capa['thickness'] for capa in fuente['material_layers']]
        transformacion = ifcopenshell.util.placement.get_local_placement(entidad.ObjectPlacement)
        inicio = np.asarray(grupo.ifc['axis']['start'])
        direccion = np.asarray(grupo.ifc['axis']['end']) - inicio
        direccion /= np.linalg.norm(direccion)
        normal = np.array([-direccion[1], direccion[0], 0])
        np.testing.assert_allclose(transformacion[:3, 0], direccion, atol=1e-7)
        np.testing.assert_allclose(transformacion[:3, 1], normal, atol=1e-7)
        np.testing.assert_allclose(transformacion[:3, 3], inicio, atol=1e-7)
        configuracion = ifcopenshell.geom.settings()
        configuracion.set('use-world-coords', True)
        forma = ifcopenshell.geom.create_shape(configuracion, entidad)
        vertices = np.asarray(forma.geometry.verts).reshape(-1, 3)
        originales = [np.asarray(punto) for cara in fuente['faces'] for punto in cara['outer']]
        assert max(min(np.linalg.norm(vertices - punto, axis=1)) for punto in originales) < 3e-5
        cantidades = ifcopenshell.util.element.get_psets(entidad, qtos_only=True)
        valores = {nombre: valor for campos in cantidades.values() for nombre, valor in campos.items()}
        for nombre, dato in metrado[entidad.GlobalId]['quantities'].items():
            assert math.isclose(valores[nombre], dato['value'], rel_tol=1e-6, abs_tol=1e-6)
            comparadas += 1
    resultados.append({'esquema': esquema, 'muros': len(modelo.by_type('IfcWall')),
                       'cantidades_ifc_metrado': comparadas, 'errores_express': 0})
salida = {'muros': 9, 'resultados': resultados, 'capas_activas_sin_cambiar_contrato': True}
ruta.with_suffix('.r48b.json').write_text(json.dumps(salida, ensure_ascii=False, indent=2))
print(json.dumps(salida, ensure_ascii=False))
