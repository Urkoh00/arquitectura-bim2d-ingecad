# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las capas derivadas nuevas pertenecen a la regeneración y a su Deshacer/Rehacer.
from copy import deepcopy

import pytest

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo

SPEC = cargar_perfil()


def capas(documento):
    return {
        c.dxf.name: {
            k: v for k, v in c.dxfattribs().items() if k not in ("handle", "owner")
        }
        for c in documento.doc.layers
    }


def preparar(categoria, existente=False):
    sesion = Sesion(SPEC)
    nombre = modulo("wall_categories").LAYERS[categoria]
    if existente:
        sesion.document.doc.layers.add(nombre, color=2, lineweight=50)
    cambio = modulo("architectural_v10").create_wall(
        (0, 0), (5, 0), 0.2, 3, wall_category=categoria
    )
    sesion.history.execute(cambio)
    assert cambio.entity.dxf.layer == (nombre if existente else "0")
    return sesion, nombre, cambio.entity


@pytest.mark.parametrize("categoria", ["particion", "medianera", "sotano", "defensa"])
def test_capa_nueva_desaparece_y_recupera_identidad(categoria):
    sesion, nombre, pared = preparar(categoria)
    antes = capas(sesion.document)
    datos = deepcopy(sesion.datos(pared))
    cambio = modulo("wall_network").RegenerateContoursCommand()
    profundidad = sesion.history.depth
    sesion.history.execute(cambio)
    despues = capas(sesion.document)
    identidad = sesion.document.doc.layers.get(nombre).dxf.handle
    assert sesion.history.depth == profundidad + 1 and nombre not in antes
    for _ in range(3):
        sesion.history.undo()
        assert capas(sesion.document) == antes
        assert sesion.datos(pared) == datos
        sesion.history.redo()
        assert capas(sesion.document) == despues
        assert sesion.document.doc.layers.get(nombre).dxf.handle == identidad


def test_capa_preexistente_no_se_retira_ni_se_reclasifica():
    sesion, nombre, _ = preparar("particion", existente=True)
    antes = capas(sesion.document)
    identidad = sesion.document.doc.layers.get(nombre).dxf.handle
    sesion.history.execute(modulo("wall_network").RegenerateContoursCommand())
    sesion.history.undo()
    assert capas(sesion.document) == antes
    assert sesion.document.doc.layers.get(nombre).dxf.handle == identidad


def test_fallo_despues_de_crear_contornos_no_deja_capas(monkeypatch):
    sesion, _, _ = preparar("particion")
    antes = capas(sesion.document)
    huella = modulo("conversion_plan").fingerprint(sesion.document.doc)
    cambio = modulo("wall_network").RegenerateContoursCommand()

    def fallar(*_):
        raise ValueError("Fallo posterior a los contornos")

    monkeypatch.setattr(cambio, "_new_labels", fallar)
    with pytest.raises(ValueError, match="posterior"):
        sesion.history.execute(cambio)
    assert capas(sesion.document) == antes
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == huella
