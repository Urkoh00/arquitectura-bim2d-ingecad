# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la importación real conserva ayudas virtuales dentro del contenedor deshacible.
import os
import subprocess
import sys
from pathlib import Path

from tests import test_ingecad_integration as integracion
from tests.test_auditoria3_cierre_recintos import caso

plugin = integracion.plugin


def test_importacion_sincronizada_con_ayudas_virtuales(plugin, tmp_path):
    import json

    _, contrato = caso(plugin, tmp_path)
    ruta = tmp_path / "virtual.arqbim"
    ruta.write_text(json.dumps(contrato))
    programa = """
import sys,json
from pathlib import Path
sys.path[:0]=[sys.argv[1],str(Path(sys.argv[2])/'arquitectura_ingetrazo')]
import arquitectura_bim as api
import _arqbim_sync as sync
from core.scene import Scene
from core.history import History
contrato=json.loads(Path(sys.argv[3]).read_text())
escena=Scene(); h=History(escena)
cmd=sync.prepare(escena,api.build_scene(contrato),contrato,'modelo',api.definition(contrato))
assert h.execute(cmd),h.last_error
raiz,=escena.groups
ayudas=[g for g in raiz.children if g.ext['arquitectura_ingecad'].get('kind')=='virtual_partition']
assert len(ayudas)==1 and ayudas[0].ifc is None
ids=[g.ext['arquitectura_ingecad']['source_id'] for g in raiz.children]
assert len(ids)==len(set(ids))
api.check_scene(escena,contrato)
h.undo();assert not escena.groups
h.redo();assert escena.groups[0] is raiz
assert sync.prepare(escena,api.build_scene(contrato),contrato,'modelo',api.definition(contrato)) is None
print('Importación y Deshacer/Rehacer correctos')
"""
    proceso = subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "-I",
            "-c",
            programa,
            os.environ["INGETRAZO_SRC"],
            str(Path(__file__).parents[1]),
            str(ruta),
        ],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=90,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
