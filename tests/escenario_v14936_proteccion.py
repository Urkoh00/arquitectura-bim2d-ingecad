# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la contraventana del contrato llega a IngeTrazo como IfcShadingDevice, se guarda, se edita con su ventana y sale en el IFC.
import os
import sys
from pathlib import Path

raiz = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGETRAZO_SRC'], str(raiz / 'arquitectura_ingetrazo')]
import arquitectura_bim as extension  # noqa: E402
from formats.ifc import save_ifc  # noqa: E402

ruta = Path(sys.argv[1])
datos, escena, informe = extension.to_igz(ruta, ruta.with_suffix('.igz'))
esperadas = [e for e in datos['elements'] if e['ifc_class'] == 'IfcShadingDevice']
assert len(esperadas) == 2 and len(informe) == len(datos['elements'])
grupos = [g for g in escena.groups if g.layer.startswith('ARQ-PROTECCIONES · ')]
assert len(grupos) == 2 and all(g.mesh.faces for g in grupos), [g.layer for g in escena.groups]
salida = ruta.with_suffix('.ifc')
save_ifc(escena, str(salida))
texto = salida.read_text(encoding='utf-8', errors='replace')
assert texto.count('IFCSHADINGDEVICE(') == 2, 'falta IfcShadingDevice en el IFC'

# Cambiar la ventana en IngeTrazo rehace también su contraventana.
M = extension.__import_edit().shared()
ventana = esperadas[0]['host']
propuesta, pendiente = M.propose(datos['roundtrip'], ventana, {'frame_depth': 0.08})
assert not pendiente
nuevo = M.preview_contract(datos, propuesta, ventana)
assert [e['id'] for e in nuevo['elements']] == [e['id'] for e in datos['elements']]
assert propuesta['records'][ventana]['proteccion'] == 'mallorquina'
propuesta, pendiente = M.propose(datos['roundtrip'], ventana, {'proteccion': 'ninguna'})
assert pendiente, 'quitarla cambia la planta: queda pendiente hasta sincronizar'
