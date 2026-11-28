# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: aplica el comparador íntegro R40 a cubierta, estructura y red de pluviales.
from copy import deepcopy

import pytest

from tests import test_r30_cubiertas_cad as techos
from tests import test_r34_estructura_fichas as fichas
from tests import test_r37_ordenes as resistentes
from tests.aceptacion_planos2d import cargar_perfil, comprobar_deshacer, estado
from tests.escenarios_r27 import modulo

plugin = techos.plugin
qapp = fichas.qapp

# El comparador es el mismo de Planos 2D; la sesión usa el registro completo.
cargar_perfil()


def aceptar_ficha(monkeypatch, modulo_ficha, valores):
    original = modulo_ficha.formulario

    def formulario(*argumentos):
        cuadro, leer = original(*argumentos)

        def aceptar():
            datos = leer()
            datos.update(valores)
            return datos

        cuadro.exec = lambda: 1
        return cuadro, aceptar

    monkeypatch.setattr(modulo_ficha, "formulario", formulario)


@pytest.mark.parametrize("guion", [False, True])
@pytest.mark.parametrize("orden,accion", [
    ("ESTRUCTURACUBIERTA", "generar"),
    ("ESTRUCTURACUBIERTA", "cuadro"),
    ("ESTRUCTURACUBIERTA", "retirar"),
    ("PLUVIALCUBIERTA", "generar"),
    ("PLUVIALCUBIERTA", "cuadro"),
    ("PLUVIALCUBIERTA", "retirar"),
    ("ESTRUCTURAVERIFICAR", "configurar"),
    ("ESTRUCTURAVERIFICAR", "aplicar"),
])
def test_dibujo_edicion_cuadro_y_retirada_un_solo_deshacer(
    plugin, qapp, monkeypatch, guion, orden, accion
):
    monkeypatch.setenv("ARQ_PERFIL", "bim")
    if orden == "ESTRUCTURAVERIFICAR":
        sesion, techo = resistentes.preparado(plugin)
        modulo_ficha = modulo(plugin, "estructura_tools")
    else:
        sesion, techo = techos.crear_caso(plugin, numero=1)
        nombre = ("cubiertas_estructura_tools" if orden == "ESTRUCTURACUBIERTA"
                  else "cubiertas_pluviales_tools")
        modulo_ficha = modulo(plugin, nombre)
        if accion != "generar":
            inicial = sesion.tool("-" + orden)
            inicial.on_selection([techo])
            fichas.responder(inicial)
    sesion.salida = sesion.out
    valores = {"action": accion}
    respuestas = {"action": {
        "generar": "Generar / actualizar", "cuadro": "Cuadro en planta",
        "retirar": "Retirar estructura" if orden == "ESTRUCTURACUBIERTA" else "Retirar red",
        "configurar": "Configurar", "aplicar": "Aplicar propuesta",
    }[accion]}
    if accion == "configurar":
        valores["section.par"] = "C24 100x200"
        respuestas["section.par"] = "C24 100x200"
    if guion:
        def prohibido(*_argumentos):
            pytest.fail("La variante con guion abrió una ficha")
        monkeypatch.setattr(modulo_ficha, "formulario", prohibido)
    else:
        aceptar_ficha(monkeypatch, modulo_ficha, valores)

    def ejecutar():
        herramienta = sesion.tool(("-" if guion else "") + orden)
        herramienta.on_selection([techo])
        if guion:
            fichas.responder(herramienta, respuestas)
        if accion == "cuadro":
            herramienta.on_point((12, 5))

    comprobar_deshacer(sesion, ejecutar)


@pytest.mark.parametrize("orden,accion", [
    ("ESTRUCTURAVERIFICAR", "Verificar"),
    ("ESTRUCTURAVERIFICAR", "Proponer perfiles"),
    ("ESTRUCTURAVERIFICAR", "CSV"),
    ("ESTRUCTURACUBIERTA", "CSV"),
    ("PLUVIALCUBIERTA", "CSV"),
])
def test_consultas_y_csv_no_ocupan_deshacer(plugin, monkeypatch, tmp_path, orden, accion):
    monkeypatch.setenv("ARQ_PERFIL", "bim")
    sesion, techo = resistentes.preparado(plugin)
    sesion.salida = sesion.out
    if orden == "PLUVIALCUBIERTA":
        herramienta = sesion.tool("-PLUVIALCUBIERTA")
        herramienta.on_selection([techo])
        fichas.responder(herramienta)
    antes = estado(sesion)
    profundidad = sesion.history.depth
    ruta = tmp_path / "consulta.csv"
    herramienta = sesion.tool("-" + orden)
    herramienta.on_selection([techo])
    fichas.responder(herramienta, {"action": accion, "path": str(ruta)})
    assert estado(sesion) == antes
    assert sesion.history.depth == profundidad
    if accion == "CSV":
        assert ruta.is_file()


@pytest.mark.parametrize("guion", [False, True])
def test_editar_cubierta_con_estructura_y_red_restaurando_todo(
    plugin, qapp, monkeypatch, guion
):
    monkeypatch.setenv("ARQ_PERFIL", "bim")
    sesion, techo = resistentes.preparado(plugin)
    herramienta = sesion.tool("-PLUVIALCUBIERTA")
    herramienta.on_selection([techo])
    fichas.responder(herramienta)
    sesion.salida = sesion.out
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(techo)
    modelo["base_offset"] += 0.5
    if not guion:
        ficha = modulo(plugin, "cubiertas_ficha")
        original = ficha.formulario

        def formulario(*argumentos):
            cuadro, _leer = original(*argumentos)
            cuadro.exec = lambda: 1
            return cuadro, lambda: modulo(plugin, "cubiertas").resolver(deepcopy(modelo))

        monkeypatch.setattr(ficha, "formulario", formulario)

    def ejecutar():
        herramienta = sesion.tool(("-" if guion else "") + "CUBIERTAARQ")
        herramienta.on_selection([techo])
        if guion:
            fichas.responder(herramienta, {"base_offset": str(modelo["base_offset"])})

    comprobar_deshacer(sesion, ejecutar)
