# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: humo IFC del contrato importado por los lectores y escritores oficiales.
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGETRAZO_SRC'], str(RAIZ / 'arquitectura_ingetrazo')]

import arquitectura_bim as extension
import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.shape
import ifcopenshell.validate
from core.ifc_identity import stable_guid
from core.scene import Scene
from formats.ifc import save_ifc
from formats.igz import load_into, save_scene


def verificar(ruta):
    ruta = Path(ruta)
    contrato = extension.read_contract(str(ruta))
    escena = extension.build_scene(contrato)
    extension.check_scene(escena, contrato)
    save_scene(escena, ruta.with_suffix('.igz'))
    releida = Scene()
    load_into(releida, ruta.with_suffix('.igz'))
    extension.check_scene(releida, contrato)
    destino = ruta.with_suffix('.ifc')
    save_ifc(releida, str(destino))
    modelo = ifcopenshell.open(str(destino))
    registro = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(modelo, registro, express_rules=True)
    fuentes = {e['id']: e for e in contrato['elements']}
    volumenes = []
    for grupo in releida.groups:
        identificador = (grupo.ext or {}).get('arquitectura_ingecad', {}).get('source_id')
        fuente = fuentes.get(identificador)
        if fuente is None or fuente['ifc_class'] != 'IfcWall':
            continue
        guid = stable_guid(releida.ifc_namespace, 'element', 'group', grupo.uid)
        elemento = modelo.by_guid(guid)
        geometria = ifcopenshell.geom.create_shape(ifcopenshell.geom.settings(), elemento)
        volumen = abs(ifcopenshell.util.shape.get_volume(geometria.geometry))
        error = abs(volumen - fuente['volume'])
        tolerancia = max(1e-5, extension._float32_volume_tolerance(fuente) * 5)
        assert error <= tolerancia, (identificador, volumen, fuente['volume'])
        volumenes.append(error)
    clases = ('IfcWall', 'IfcDoor', 'IfcWindow', 'IfcSpace')
    resultado = {'clases': {clase: len(modelo.by_type(clase)) for clase in clases},
                 'errores_express': len(registro.statements),
                 'vanos_contrato': sum(len(e.get('openings', [])) for e in contrato['elements']),
                 'vanos_ifc': len(modelo.by_type('IfcOpeningElement')),
                 'relaciones_vaciado': len(modelo.by_type('IfcRelVoidsElement')),
                 'relaciones_relleno': len(modelo.by_type('IfcRelFillsElement')),
                 'error_maximo_volumen_muros': max(volumenes, default=0)}
    assert not registro.statements, registro.statements
    assert resultado['clases']['IfcWall'] > 0
    assert resultado['clases']['IfcSpace'] > 0
    return resultado


if __name__ == '__main__':
    print(json.dumps(verificar(sys.argv[1]), ensure_ascii=False))
