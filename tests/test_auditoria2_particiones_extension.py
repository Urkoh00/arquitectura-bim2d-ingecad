# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el límite virtual viaja como ayuda editable sin contaminar IFC ni recintos.
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_defensas_y_particiones import _box
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session, draw


@pytest.mark.skipif(not os.environ.get('INGETRAZO_SRC'),
                    reason='recorrido en ventana real: requiere INGETRAZO_SRC con las fuentes de IngeTrazo')
@pytest.mark.parametrize('con_particion', [True, False])
def test_ayuda_virtual_y_recinto_conservado_en_ingetrazo(plugin, tmp_path, con_particion):  # noqa: F811
    sesion = Session(plugin)
    _box(sesion)
    if con_particion:
        draw(sesion.tool('PARTICIONVIRTUAL'), (3, 0), (3, 5))
    sesion.tool('RECINTO').on_point((1.5, 2.5))
    contrato = sesion.export(tmp_path)
    ruta = tmp_path / 'virtual.arqbim'
    ruta.write_text(json.dumps(contrato), encoding='utf-8')
    proceso = subprocess.run(
        [sys.executable, "-X", "utf8", '-I', str(Path(__file__).with_name('escenario_auditoria2_virtual.py')),
         str(ruta)], env=os.environ.copy(), text=True, encoding="utf-8", capture_output=True, timeout=90, check=False)
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr


@pytest.mark.parametrize('defecto', ['lista', 'repetida', 'puntos', 'altura', 'nivel', 'clase'])
def test_lectura_rechaza_ayudas_invalidas_antes_de_crear_escena(plugin, tmp_path, defecto):  # noqa: F811
    from copy import deepcopy

    from tests.test_c1_d2 import bridge

    sesion = Session(plugin)
    _box(sesion)
    draw(sesion.tool('PARTICIONVIRTUAL'), (3, 0), (3, 5))
    contrato = deepcopy(sesion.export(tmp_path))
    fila = contrato['virtual_partitions'][0]
    if defecto == 'lista':
        contrato['virtual_partitions'] = None
    elif defecto == 'repetida':
        contrato['virtual_partitions'].append(deepcopy(fila))
    elif defecto == 'puntos':
        fila['points'] = [[0, 0], [0, 0]]
    elif defecto == 'altura':
        fila['height'] = 0
    elif defecto == 'nivel':
        fila['level'] = 'Inexistente'
    elif defecto == 'clase':
        fila['ifc_class'] = 'IfcWall'
    with pytest.raises(ValueError):
        bridge().validate_contract(contrato)
