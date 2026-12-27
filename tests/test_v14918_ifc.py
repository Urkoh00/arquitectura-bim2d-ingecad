# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: adopta clases concretas sin inventar entidades para clases abstractas ni perder sus vistas.
import os
import subprocess
import sys
from pathlib import Path

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo


def test_catalogo_fisico_por_cadena_oficial_y_dos_esquemas(tmp_path):
    sesion = Sesion(cargar_perfil())
    catalogo = modulo('muebles_catalogo')
    for i, tipo in enumerate(['cama_individual', 'inodoro', 'lavadora', 'mampara']):
        modulo('muebles').insertar(sesion.ctx, (i * 3, 0), catalogo.definicion(tipo))
    ruta = tmp_path / 'mobiliario.arqbim'
    modelo = modulo('exchange').write(sesion.document.doc, ruta)
    assert {e['ifc_class'] for e in modelo['elements']} == {
        'IfcFurniture', 'IfcSanitaryTerminal', 'IfcElectricAppliance', 'IfcBuildingElementProxy'}
    proceso = subprocess.run([sys.executable, "-X", "utf8", '-I', str(Path(__file__).with_name('escenario_v14918_ifc.py')),
                              str(ruta)], capture_output=True, text=True, encoding="utf-8", timeout=180, check=False, env=os.environ.copy())
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    assert 'IGZ correctos' in proceso.stdout
