# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: una propuesta lee el dibujo una vez y conserva los barridos y el estado después de editar.
from copy import deepcopy

import pytest

from scripts.medir_rendimiento import construir
from tests.aceptacion_planos2d import modulo
from tests.test_rendimiento_amueblado import aseo, contar


@pytest.mark.parametrize("k", [1, 2, 3])
@pytest.mark.parametrize("nombre", ["muebles_auto", "bano_distribucion"])
def test_propuesta_decodifica_cada_entidad_una_vez(monkeypatch, k, nombre):
    sesion = construir(k)
    entidad = (
        aseo(sesion) if nombre == "bano_distribucion" else sesion.entidades("space")[0]
    )
    componente = modulo(nombre)
    cuentas = contar(monkeypatch, [(componente, "metadata", "lecturas")])
    antes = modulo("conversion_plan").fingerprint(sesion.document.doc)
    informe = componente.proponer(sesion.document.doc, entidad)
    assert informe["colocadas"]
    assert cuentas["lecturas"] <= len(list(sesion.document.doc.modelspace())) + 1
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == antes


@pytest.mark.parametrize("nombre", ["muebles_auto", "bano_distribucion"])
def test_una_nueva_propuesta_ve_las_ediciones_y_deshacer(nombre):
    sesion = construir(1)
    entidad = (
        aseo(sesion) if nombre == "bano_distribucion" else sesion.entidades("space")[0]
    )
    funcion = modulo(nombre).proponer
    dibujo = sesion.document.doc
    anterior = deepcopy(funcion(dibujo, entidad))
    pared = sesion.entidades("wall")[0]
    orden = modulo("architectural_v10").edit_wall(pared, height=3.5)
    sesion.history.execute(orden)
    assert funcion(dibujo, entidad) == anterior
    sesion.history.undo()
    assert funcion(dibujo, entidad) == anterior
    sesion.history.redo()
    assert funcion(dibujo, entidad) == anterior


@pytest.mark.parametrize("nombre", ["muebles_auto", "bano_distribucion"])
def test_propuesta_relee_copias_borrado_y_tres_ciclos_de_historial(nombre):
    from core.actions import CopyEntitiesCommand, EraseCommand
    from ezdxf.math import Matrix44

    sesion = construir(1)
    entidad = (
        aseo(sesion) if nombre == "bano_distribucion" else sesion.entidades("space")[0]
    )
    funcion = modulo(nombre).proponer
    dibujo = sesion.document.doc
    vacio = deepcopy(funcion(dibujo, entidad))
    posicion, datos = vacio["colocadas"][0]
    crear = modulo("muebles").CrearMueble(posicion, datos)
    sesion.history.execute(crear)
    original = crear.entity
    copiar = CopyEntitiesCommand([original], Matrix44.translate(0.25, 0, 0))
    sesion.history.execute(copiar)
    sesion.history.execute(modulo("wall_network").RegenerateContoursCommand())
    muebles = sesion.entidades("furniture")
    ids = {sesion.datos(m)["id"] for m in muebles}
    assert len(muebles) == len(ids) == 2
    ocupado = deepcopy(funcion(dibujo, entidad))
    assert ocupado != vacio
    sesion.history.execute(EraseCommand(muebles))
    assert funcion(dibujo, entidad) == vacio
    for _ in range(3):
        sesion.history.undo()
        assert funcion(dibujo, entidad) == ocupado
        assert {sesion.datos(m)["id"] for m in sesion.entidades("furniture")} == ids
        sesion.history.redo()
        assert funcion(dibujo, entidad) == vacio
