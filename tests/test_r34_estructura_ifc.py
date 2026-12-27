# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba las barras con el escritor oficial en otro proceso sin modificarlo.
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests import test_r34_estructura_cad as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin
CADENA = """
import json
import math
import sys
from pathlib import Path
sys.path[:0] = [sys.argv[1], sys.argv[2]]
import arquitectura_bim as extension
import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.shape
import ifcopenshell.validate
from core.scene import Scene
from core.ifc_identity import stable_guid
from formats.igz import load_into, save_scene
from formats.ifc import save_ifc
ruta = Path(sys.argv[3])
contrato = extension.read_contract(str(ruta))
escena = extension.build_scene(contrato)
extension.check_scene(escena, contrato)
save_scene(escena, ruta.with_suffix('.igz'))
leida = Scene()
load_into(leida, ruta.with_suffix('.igz'))
extension.check_scene(leida, contrato)
save_ifc(leida, str(ruta.with_suffix('.ifc')))
modelo = ifcopenshell.open(str(ruta.with_suffix('.ifc')))
registro = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(modelo, registro, express_rules=True)
barras = modelo.by_type('IfcBeam') + modelo.by_type('IfcMember')
fuentes = {e['id']: e for e in contrato['elements']}
esperadas = {}
for grupo in leida.groups:
    if (grupo.ifc or {}).get('class') not in ('IfcBeam', 'IfcMember'):
        continue
    fuente = fuentes[grupo.ext['arquitectura_ingecad']['source_id']]
    assert grupo.ifc['storey']['name'] == fuente['level']
    esperadas[stable_guid(leida.ifc_namespace, 'element', 'group', grupo.uid)] = fuente
assert set(esperadas) == {e.GlobalId for e in barras}
errores_volumen = []
longitudes_distintas = []
for barra in barras:
    fuente = esperadas[barra.GlobalId]
    assert barra.PredefinedType == fuente['enums']['PredefinedType']
    assert ifcopenshell.util.element.get_material(barra) is not None
    forma = ifcopenshell.geom.create_shape(ifcopenshell.geom.settings(), barra)
    volumen = abs(ifcopenshell.util.shape.get_volume(forma.geometry))
    # El escritor serializa cada coordenada a seis decimales, además de float32.
    # La cota de error usa superficie por desplazamiento máximo de los vértices.
    tolerancia = extension._float32_volume_tolerance(fuente)
    tolerancia += 2 * math.sqrt(3) * 0.5e-6 * fuente['quantities']['GrossSurfaceArea']
    error = abs(volumen - fuente['volume'])
    assert error <= tolerancia
    errores_volumen.append(error)
    cantidades = ifcopenshell.util.element.get_psets(barra)
    juego = 'Qto_BeamBaseQuantities' if barra.is_a('IfcBeam') else 'Qto_MemberBaseQuantities'
    longitud_ifc = cantidades[juego]['Length']
    if abs(longitud_ifc - fuente['quantities']['Length']) > 1e-5:
        longitudes_distintas.append({'papel': fuente['params']['role'],
                                    'longitud_contrato': fuente['quantities']['Length'],
                                    'longitud_ifc': longitud_ifc})
    assert ifcopenshell.util.element.get_container(barra).is_a('IfcBuildingStorey')
save_ifc(leida, str(ruta.with_name('repetida.ifc')))
repetida = ifcopenshell.open(str(ruta.with_name('repetida.ifc')))
assert {e.GlobalId for e in repetida.by_type('IfcBeam') + repetida.by_type('IfcMember')} == set(esperadas)
print(json.dumps({'errores_express': len(registro.statements), 'barras': len(barras),
                  'clases': sorted({e.is_a() for e in barras}),
                  'geometria_material_y_uuid_nativo_verificados': True,
                  'nivel_conservado_en_igz': True,
                  'maximo_error_volumen': max(errores_volumen),
                  'longitudes_ifc_del_anfitrion_distintas': longitudes_distintas,
                  'plantas_ifc': [e.Name for e in modelo.by_type('IfcBuildingStorey')]}))
"""


def test_barras_por_cadena_oficial_con_igz_y_lectura_ifc(plugin, tmp_path):
    pytest.importorskip("ifcopenshell")
    sesion, _techo = casos.crear_estructura(plugin)
    ruta = tmp_path / "estructura_sintetica.arqbim"
    modulo(plugin, "exchange").write(sesion.document.doc, str(ruta))
    extension = Path(__file__).resolve().parents[1] / "arquitectura_ingetrazo"
    resultado = subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "-I",
            "-c",
            CADENA,
            os.environ["INGETRAZO_SRC"],
            str(extension),
            str(ruta),
        ],
        capture_output=True,
        check=False,
        text=True,
        encoding="utf-8",
        timeout=180,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
    )
    assert resultado.returncode == 0, (
        resultado.stdout[-2000:] + resultado.stderr[-3000:]
    )
    resumen = json.loads(resultado.stdout.strip().splitlines()[-1])
    assert resumen["errores_express"] == 0
    assert resumen["barras"] == 41
    assert resumen["clases"] == ["IfcBeam", "IfcMember"]
