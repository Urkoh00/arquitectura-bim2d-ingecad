# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta mobiliario concreto en el escritor oficial y relee IGZ e IFC sin modificar el anfitrión.
import os
import sys
from pathlib import Path

sys.path[:0] = [os.environ['INGETRAZO_SRC'], str(Path(__file__).parents[1] / 'arquitectura_ingetrazo')]
import arquitectura_bim as extension
import ifcopenshell
import ifcopenshell.validate
from core.bim import collect_objects
from core.ifc_identity import element_guids
from core.scene import Scene
from formats.ifc import save_ifc
from formats.igz import load_into, save_scene

ruta = Path(sys.argv[1])
contrato = extension.read_contract(ruta)
escena = extension.build_scene(contrato)
extension.check_scene(escena, contrato)
save_scene(escena, ruta.with_suffix('.igz'))
leida = Scene()
load_into(leida, ruta.with_suffix('.igz'))
extension.check_scene(leida, contrato)
objetos = collect_objects(leida)
guids = element_guids(leida, objetos)
por_fuente = {objeto['group'].ext['arquitectura_ingecad']['source_id']: guid
              for objeto, guid in zip(objetos, guids)}
for esquema in ['IFC4', 'IFC4X3_ADD2']:
    salida = ruta.with_name(esquema + '.ifc')
    save_ifc(leida, str(salida), schema=esquema)
    modelo = ifcopenshell.open(str(salida))
    registro = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(modelo, registro, express_rules=True)
    assert not registro.statements, registro.statements
    for elemento in contrato['elements']:
        objeto = modelo.by_guid(por_fuente[elemento['id']])
        assert objeto.is_a() == elemento['ifc_class'], (objeto.is_a(), elemento['ifc_class'])
        assert len(objeto.ContainedInStructure) == 1
    assert len(modelo.by_type('IfcFurniture')) == 1
    assert len(modelo.by_type('IfcSanitaryTerminal')) == 1
    assert len(modelo.by_type('IfcElectricAppliance')) == 1
print('IFC4, IFC4X3_ADD2 e IGZ correctos')
