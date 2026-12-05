# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: un pilar incompleto impide amueblar sin ocultar el obstáculo ni alterar el dibujo.
from copy import deepcopy

import pytest

from core.layers import NewLayerCommand
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_r49_ficha_y_amueblado import crear_recinto

SPEC = cargar_perfil()


def caso():
    sesion = Sesion(SPEC)
    crear_recinto(sesion, "Aseo accesible")
    sesion.history.execute(NewLayerCommand("ARQ-PILARES"))
    orden = modulo("columns").column_command((4.5, 4.5), {
        "shape": "rect", "width": 0.3, "depth": 0.3, "height": 3,
        "base": 0, "rotation": 0, "cover": 0, "insulation_mode": "sin"})
    sesion.history.execute(orden)
    return sesion, sesion.entidades("space")[0], orden.entity


def modificar(sesion, pilar, clave, valor=None, eliminar=False):
    datos = deepcopy(sesion.datos(pilar))
    if eliminar:
        datos.pop(clave)
    else:
        datos[clave] = valor
    modulo("architectural")._xdata(sesion.document.doc.modelspace(), pilar, datos)
    return datos


@pytest.mark.parametrize("clave", ["height", "base", "width", "shape"])
def test_falta_un_dato_rechaza_con_identidad_y_sin_cambios(clave):
    sesion, recinto, pilar = caso()
    datos = modificar(sesion, pilar, clave, eliminar=True)
    antes = modulo("conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth
    with pytest.raises(ValueError) as error:
        modulo("bano_distribucion").proponer(sesion.document.doc, recinto)
    assert datos["id"] in str(error.value)
    assert pilar.dxf.handle in str(error.value)
    assert "pilar" in str(error.value).lower()
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == antes
    assert sesion.history.depth == profundidad
    assert sesion.datos(pilar) == datos
    assert not sesion.entidades("furniture")


@pytest.mark.parametrize("clave,valor", [
    ("height", 0), ("height", -1), ("height", float("nan")),
    ("height", float("inf")), ("height", None), ("height", "sin dato"),
    ("base", float("nan")), ("base", None), ("depth", -0.3),
])
def test_medida_invalida_no_se_convierte_en_obstaculo_nulo(clave, valor):
    sesion, recinto, pilar = caso()
    datos = modificar(sesion, pilar, clave, valor)
    antes = modulo("conversion_plan").fingerprint(sesion.document.doc)
    with pytest.raises(ValueError) as error:
        modulo("muebles_auto").proponer(sesion.document.doc, recinto)
    assert datos["id"] in str(error.value)
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == antes
    assert not sesion.entidades("furniture")


def test_orden_de_amueblado_rechazada_no_crea_historial_ni_muebles():
    sesion, _, pilar = caso()
    datos = modificar(sesion, pilar, "height", eliminar=True)
    antes = modulo("conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth
    with pytest.raises(ValueError, match=datos["id"]):
        modulo("muebles_auto").amueblar(sesion.ctx, (2, 2))
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == antes
    assert sesion.history.depth == profundidad
    assert not sesion.entidades("furniture")


@pytest.mark.parametrize("base", [0, 4])
def test_pilar_valido_mantiene_sus_datos_y_la_propuesta_no_escribe(base):
    sesion, recinto, pilar = caso()
    modificar(sesion, pilar, "base", base)
    antes = modulo("conversion_plan").fingerprint(sesion.document.doc)
    datos = deepcopy(sesion.datos(pilar))
    informe = modulo("bano_distribucion").proponer(sesion.document.doc, recinto)
    assert informe["colocadas"]
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == antes
    assert sesion.datos(pilar) == datos


def test_reparar_el_pilar_permite_amueblar_y_deshacer_en_un_paso():
    sesion, _, pilar = caso()
    originales = deepcopy(sesion.datos(pilar))
    modificar(sesion, pilar, "height", eliminar=True)
    with pytest.raises(ValueError, match=originales["id"]):
        modulo("muebles_auto").amueblar(sesion.ctx, (2, 2))
    modulo("architectural")._xdata(sesion.document.doc.modelspace(), pilar, originales)
    profundidad = sesion.history.depth
    informe = modulo("muebles_auto").amueblar(sesion.ctx, (2, 2))
    assert informe["colocadas"]
    assert sesion.history.depth == profundidad + 1
    ids = {sesion.datos(e)["id"] for e in sesion.entidades("furniture")}
    sesion.history.undo()
    assert not sesion.entidades("furniture")
    assert sesion.datos(pilar) == originales
    sesion.history.redo()
    assert {sesion.datos(e)["id"] for e in sesion.entidades("furniture")} == ids


def test_altura_derivada_se_resuelve_sin_inventar_ni_escribir_los_datos():
    sesion, recinto, pilar = caso()
    niveles = modulo("levels")
    catalogo = niveles.load(sesion.document)
    catalogo["levels"].append({"id": "alta", "name": "Planta alta", "elevation": 3})
    sesion.history.execute(niveles.StoreCatalog(catalogo))
    datos = deepcopy(sesion.datos(pilar))
    datos.update(height_constraint="level", level_id=catalogo["active"], top_level_id="alta")
    datos.pop("height")
    datos.pop("base")
    modulo("architectural")._xdata(sesion.document.doc.modelspace(), pilar, datos)
    informe = modulo("bano_distribucion").proponer(sesion.document.doc, recinto)
    assert informe["colocadas"]
    assert sesion.datos(pilar) == datos
