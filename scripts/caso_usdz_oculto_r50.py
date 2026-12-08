# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: caso mínimo del hijo oculto que el escritor USD 0.6.4.2 incluye, y de la protección de R50.
import json
import os
from pathlib import Path
import sys
import zipfile

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(RAIZ / "arquitectura_ingetrazo")]
from PySide6.QtGui import QVector3D
from core.group import Group
from core.mesh import Mesh
from core.scene import Scene
from core.version import __version__
from formats.igz import save_scene
from formats.usd import save_usdz
from _arq_presentacion import exportar_usdz

assert __version__ == "0.6.4.2", "Repetir la revisión para otra publicación"
salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
escena = Scene()
malla = Mesh()
puntos = [
    QVector3D(*p)
    for p in (
        (0, 0, 0),
        (1, 0, 0),
        (1, 1, 0),
        (0, 1, 0),
        (0, 0, 1),
        (1, 0, 1),
        (1, 1, 1),
        (0, 1, 1),
    )
]
for indices in (
    (0, 3, 2, 1),
    (4, 5, 6, 7),
    (0, 1, 5, 4),
    (1, 2, 6, 5),
    (2, 3, 7, 6),
    (3, 0, 4, 7),
):
    malla.add_face([puntos[i] for i in indices])
hijo = Group(malla, name="Oculto_para_ensayo")
hijo.hidden = True
raiz = Group(Mesh(), name="Contenedor_visible")
raiz.children = [hijo]
escena.groups.append(raiz)
assert escena.entity_visible(raiz) and not escena.entity_visible(hijo)
save_scene(escena, salida / "hijo_oculto.igz")
save_usdz(escena, salida / "escritor_nativo.usdz")
with zipfile.ZipFile(salida / "escritor_nativo.usdz") as archivo:
    assert "Oculto_para_ensayo" in archivo.read(archivo.namelist()[0]).decode()
try:
    exportar_usdz(escena, salida / "salida_protegida.usdz")
except ValueError as error:
    mensaje = str(error)
else:
    raise AssertionError("R50 debía rechazar esta exportación")
assert not (salida / "salida_protegida.usdz").exists()
resultado = {
    "version": __version__,
    "geometria": "Un cubo oculto dentro de un grupo visible",
    "escritor_nativo_incluye_oculto": True,
    "r50_rechaza_salida_ambigua": True,
    "mensaje": mensaje,
    "identificador_upstream": "pendiente; no comunicado",
}
(salida / "RESULTADO.json").write_text(
    json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
)
print(json.dumps(resultado, ensure_ascii=False))
