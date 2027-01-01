# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la huella de IngeTrazo detecta conectividad distinta con iguales vértices y recuentos.
import os
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.skipif(not os.environ.get("INGETRAZO_SRC"), reason="Requiere el IngeTrazo vigente")
def test_huella_topologica_con_el_motor_real():
    programa = """import sys
sys.path[:0] = sys.argv[1:3]
from PySide6.QtGui import QVector3D
from core.group import Group
from core.mesh import Mesh
import _arqbim_sync as sync

puntos = [QVector3D(0, 0, 0), QVector3D(2, 0, 0),
          QVector3D(2, 2, 0), QVector3D(0, 2, 0)]
def grupo(caras):
    malla = Mesh()
    for indices in caras:
        malla.add_face([puntos[i] for i in indices])
    return Group(malla)

original = grupo([(0, 1, 2), (0, 2, 3)])
otra_diagonal = grupo([(0, 1, 3), (1, 2, 3)])
reordenado = grupo([(2, 3, 0), (1, 2, 0)])
assert len(original.mesh.vertices) == len(otra_diagonal.mesh.vertices) == 4
assert len(original.mesh.edges) == len(otra_diagonal.mesh.edges) == 5
assert len(original.mesh.faces) == len(otra_diagonal.mesh.faces) == 2
assert sync.huella(original) != sync.huella(otra_diagonal), 'No detecta la diagonal sustituida'
assert sync.huella(original) == sync.huella(reordenado), 'Depende del orden de almacenamiento'
reordenado.mesh.faces[0].attrs['color'] = '#ff0000'
assert sync.huella(original) == sync.huella(reordenado), 'Incluye el aspecto'
invertido = grupo([(2, 1, 0), (3, 2, 0)])
assert sync.huella(original) != sync.huella(invertido), 'No detecta el cambio de orientación'
original.mesh.faces[0].interior = True
assert sync.huella(original) != sync.huella(reordenado), 'Ignora una cara interior'
print('Conectividad, orientación, orden y aspecto comprobados')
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
            str(Path(__file__).resolve().parents[1] / "arquitectura_ingetrazo"),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
