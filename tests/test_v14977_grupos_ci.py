# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba con trabajadores reales que las pruebas del paquete no escriben a la vez.
import ast
import json
import os
from pathlib import Path
import subprocess
import sys


def test_los_constructores_del_paquete_comparten_un_solo_trabajador(tmp_path):
    origen = Path(__file__).with_name('conftest.py')
    arbol = ast.parse(origen.read_text(encoding='utf-8'))
    seleccion = [ast.Import(names=[ast.alias(name='pytest')])]
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign) and any(
            isinstance(destino, ast.Name) and destino.id == 'CONSTRUYEN_PAQUETE'
            for destino in nodo.targets
        ):
            seleccion.append(nodo)
        elif isinstance(nodo, ast.FunctionDef) and nodo.name == 'pytest_collection_modifyitems':
            seleccion.append(nodo)
    # Se usa el hook real sin el arranque de los anfitriones: esta comprobación
    # necesita el ciclo de xdist, no otro IngeCAD en cada trabajador de prueba.
    codigo = ast.unparse(ast.Module(body=seleccion, type_ignores=[]))
    (tmp_path / 'conftest.py').write_text(codigo, encoding='utf-8')
    casos = '''import json
import os
from pathlib import Path
import pytest

@pytest.mark.parametrize('numero', range(4))
def test_registrar_trabajador(numero):
    nombre = Path(__file__).name
    datos = {'archivo': nombre, 'trabajador': os.environ['PYTEST_XDIST_WORKER']}
    Path(nombre + '_' + str(numero) + '.json').write_text(json.dumps(datos))
'''
    paquetes = {'test_paquete.py', 'test_r43_paquete_ci.py', 'test_usabilidad6_paquete.py'}
    for nombre in paquetes | {'test_libre.py'}:
        (tmp_path / nombre).write_text(casos, encoding='utf-8')
    entorno = dict(os.environ)
    entorno.pop('PYTEST_ADDOPTS', None)
    proceso = subprocess.run(
        [sys.executable, '-X', 'utf8', '-m', 'pytest', '-q', '-n', '2', '--dist', 'loadgroup',
         '--confcutdir', str(tmp_path), str(tmp_path)],
        cwd=tmp_path, env=entorno, capture_output=True, text=True,
        encoding='utf-8', timeout=90, check=False,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    registros = [json.loads(ruta.read_text()) for ruta in tmp_path.glob('test_*.py_*.json')]
    assert len(registros) == 16
    assert len({registro['trabajador'] for registro in registros}) == 2
    escritores = {registro['trabajador'] for registro in registros if registro['archivo'] in paquetes}
    assert len(escritores) == 1, (
        'Varios trabajadores pueden sustituir el mismo ZIP: ' + repr(sorted(escritores))
    )
    libres = {registro['trabajador'] for registro in registros if registro['archivo'] == 'test_libre.py'}
    assert len(libres) == 1
