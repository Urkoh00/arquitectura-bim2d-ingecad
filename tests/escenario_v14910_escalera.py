# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la escalera del contrato llega a IngeTrazo como IfcStair en su capa y se escribe en el IFC.
import os
import sys
from pathlib import Path

raiz = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGETRAZO_SRC'], str(raiz / 'arquitectura_ingetrazo')]
import arquitectura_bim as extension  # noqa: E402
from formats.ifc import save_ifc  # noqa: E402

contrato = extension.read_contract(Path(sys.argv[1]))
escena = extension.build_scene(contrato)
# Desde la 1.49.55, una capa por familia y planta, en la carpeta de la familia.
assert any(capa.folder == 'ARQ-ESCALERAS' for capa in escena.layers)
escaleras = [g for g in escena.groups if g.layer.startswith('ARQ-ESCALERAS · ')]
assert len(escaleras) == 1 and escaleras[0].mesh.faces, escaleras
salida = Path(sys.argv[1]).with_suffix('.ifc')
save_ifc(escena, str(salida))
texto = salida.read_text(encoding='utf-8', errors='replace')
assert 'IFCSTAIR(' in texto, 'falta IfcStair en el IFC'
# El escritor de IngeTrazo entrega el tipo y el material de su tabla de entrega; los
# peldaños (Pset_StairCommon) viajan en el IGZ, no en el IFC.
assert '.QUARTER_TURN_STAIR.' in texto and 'Hormig' in texto
