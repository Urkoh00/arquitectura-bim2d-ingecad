# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las ventanas de tejado y las buhardillas llegan a IngeTrazo, se guardan y salen en su IFC.
import os
import sys
from pathlib import Path

raiz = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGETRAZO_SRC'], str(raiz / 'arquitectura_ingetrazo')]
import arquitectura_bim as extension  # noqa: E402
from formats.ifc import save_ifc  # noqa: E402

ruta = Path(sys.argv[1])
datos, escena, informe = extension.to_igz(ruta, ruta.with_suffix('.igz'))
assert len(informe) == len(datos['elements'])
assert len([g for g in escena.groups if g.layer.startswith('ARQ-CUBIERTAS · ')]) == 2
assert len([g for g in escena.groups if g.layer.startswith('ARQ-CARPINTERIA · ')]) == 2
salida = ruta.with_suffix('.ifc')
save_ifc(escena, str(salida))
texto = salida.read_text(encoding='utf-8', errors='replace')
assert texto.count('IFCROOF(') == 2 and texto.count('IFCWINDOW(') == 2
# La escena guarda los huecos y quién los rellena, aunque ese IngeTrazo no los escriba en su IFC.
huecos = {h['guid'] for g in escena.groups for h in (g.ifc or {}).get('openings', [])}
rellenos = {g.ifc['fills'] for g in escena.groups if (g.ifc or {}).get('fills')}
assert len(huecos) == 3 and len(rellenos) == 2 and rellenos < huecos
