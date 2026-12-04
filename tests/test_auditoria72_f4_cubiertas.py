# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cubiertas y pluviales informan la lectura rechazada y conservan la transacción y el campo.
from types import SimpleNamespace

import pytest

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo

SPEC = cargar_perfil()


def cubierta():
    sesion = Sesion(SPEC)
    nivel = modulo("levels").load(sesion.document)["active"]
    modelo = modulo("cubiertas").crear_fuente(
        [(0, 0), (6, 0), (6, 5), (0, 5)], nivel_id=nivel, pendiente=0.3
    )
    cambio = modulo("cubiertas_cad").crear(modelo)
    modulo("transactions").apply_architectural_change(sesion.ctx, cambio, kind="roof")
    return sesion, cambio.entity


@pytest.mark.parametrize(
    "nombre", ["PLUVIALCUBIERTA", "-PLUVIALCUBIERTA", "CUBIERTAARQ", "CUBEDIT"]
)
@pytest.mark.parametrize("tipo_error", [ValueError, KeyError])
def test_lectura_cad_rechazada_informa_y_no_cambia_el_dibujo(
    monkeypatch, nombre, tipo_error
):
    sesion, entidad = cubierta()
    huella = modulo("conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth

    def fallar(*_, **_opciones):
        raise tipo_error("Fuente de cubierta dañada")

    monkeypatch.setattr(modulo("cubiertas_cad"), "leer", fallar)
    sesion.herramienta(nombre).on_selection([entidad])
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == huella
    assert sesion.history.depth == profundidad
    assert sum("Fuente de cubierta dañada" in t for t in sesion.salida) == 1
    assert sesion.salida[-1] == "<fin>"


@pytest.mark.parametrize("nombre", ["CUBIERTAARQ", "CUBEDIT"])
@pytest.mark.parametrize("fallo", ["leer", "aplicar", "cancelar"])
def test_aceptacion_qt_fallida_o_cancelada_no_deja_cambios(monkeypatch, nombre, fallo):
    sesion, entidad = cubierta()
    modulo_ficha = modulo("cubiertas_ficha")
    antes = modulo("conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth

    def leer():
        if fallo == "leer":
            raise ValueError("Parámetros rechazados")
        return modulo("cubiertas_cad").leer(entidad)

    monkeypatch.setattr(
        modulo_ficha,
        "formulario",
        lambda *_: (
            SimpleNamespace(exec=lambda: 0 if fallo == "cancelar" else 1),
            leer,
        ),
    )
    if fallo == "aplicar":

        def fallar(*_, **_opciones):
            raise ValueError("Parámetros rechazados")

        monkeypatch.setattr(
            modulo("transactions"), "apply_architectural_change", fallar
        )
    sesion.herramienta(nombre).on_selection([entidad])
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == antes
    assert sesion.history.depth == profundidad
    assert sum("Parámetros rechazados" in t for t in sesion.salida) == int(
        fallo != "cancelar"
    )
    assert sesion.salida[-1] == "<fin>"


@pytest.mark.parametrize("fallo", ["leer", "aplicar", "resumen", "cancelar"])
def test_pluviales_preparan_la_aceptacion_antes_del_cambio(monkeypatch, fallo):
    sesion, entidad = cubierta()
    modulo_pluviales = modulo("cubiertas_pluviales_tools")
    modelo = modulo("cubiertas_cad").leer(entidad)
    _, valores = modulo_pluviales.campos(modelo)
    valores["action"] = "retirar"
    anterior = modulo("conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth

    def fallar(*_, **_opciones):
        raise ValueError("Preparación rechazada")

    monkeypatch.setattr(
        modulo_pluviales,
        "formulario",
        lambda *_: (
            SimpleNamespace(exec=lambda: 0 if fallo == "cancelar" else 1),
            fallar if fallo == "leer" else lambda: valores,
        ),
    )
    if fallo == "resumen":
        monkeypatch.setattr(modulo("cubiertas_pluviales"), "medir", fallar)
    if fallo == "aplicar":
        monkeypatch.setattr(
            modulo("transactions"), "apply_architectural_change", fallar
        )
    sesion.herramienta("PLUVIALCUBIERTA").on_selection([entidad])
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == anterior
    assert sesion.history.depth == profundidad
    assert sum("Preparación rechazada" in t for t in sesion.salida) == int(
        fallo != "cancelar"
    )
    assert sesion.salida[-1] == "<fin>"


@pytest.mark.parametrize(
    "nombre", ["PLUVIALCUBIERTA", "-PLUVIALCUBIERTA", "CUBIERTAARQ", "CUBEDIT"]
)
def test_contorno_cad_real_alterado_no_abre_la_ficha_ni_cambia_el_modelo(
    monkeypatch, nombre
):
    sesion, entidad = cubierta()
    puntos = list(entidad.get_points("xy"))
    puntos[0] = (puntos[0][0] + 0.13, puntos[0][1])
    entidad.set_points(puntos, format="xy")
    anterior = modulo("conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth

    def no_abrir(*_):
        pytest.fail("No debe abrir la ficha de un contorno rechazado")

    monkeypatch.setattr(modulo("cubiertas_ficha"), "formulario", no_abrir)
    monkeypatch.setattr(modulo("cubiertas_pluviales_tools"), "formulario", no_abrir)
    sesion.herramienta(nombre).on_selection([entidad])
    assert modulo("conversion_plan").fingerprint(sesion.document.doc) == anterior
    assert sesion.history.depth == profundidad
    assert sum("Contorno CAD de cubierta alterado" in t for t in sesion.salida) == 1
    assert sesion.salida[-1] == "<fin>"
