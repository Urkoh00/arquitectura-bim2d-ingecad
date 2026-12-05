# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la exportación CSV conserva la selección y el archivo previo al corregir una ruta.
import csv
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_r30_cubiertas_cad import crear_caso

plugin = integracion.plugin


@pytest.mark.parametrize("orden", ["CUBCSV", "-CUBCSV"])
@pytest.mark.parametrize("ruta_incorrecta", ["", "cuadro.txt"])
def test_ruta_rechazada_se_corrige_sin_redesignar(plugin, tmp_path, orden, ruta_incorrecta):
    sesion, entidad = crear_caso(plugin)
    herramienta = sesion.tool(orden)
    herramienta.on_selection([entidad])
    modelo = deepcopy(herramienta.modelo)
    huella = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)
    profundidad = sesion.history.depth
    herramienta.on_option(ruta_incorrecta)
    assert herramienta._campos_texto is not None
    assert herramienta._campos_texto[herramienta._indice_texto].clave == "path"
    assert "<fin>" not in sesion.out
    ruta = tmp_path / "superficies.csv"
    herramienta.on_option(str(ruta))
    assert sesion.out[-1] == "<fin>"
    with ruta.open() as archivo:
        filas = list(csv.DictReader(archivo, delimiter=";"))
    assert filas[-1]["nombre"] == "TOTAL"
    esperado = modulo(plugin, "cubiertas_representacion").cuadro_superficies(modelo)
    assert float(filas[-1]["area_proyectada"]) == pytest.approx(esperado["total_proyectada"])
    assert herramienta.modelo == modelo
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == huella
    assert sesion.history.depth == profundidad


@pytest.mark.parametrize("orden", ["CUBCSV", "-CUBCSV"])
@pytest.mark.parametrize("fallo", ["permisos", "escritura_parcial"])
def test_error_de_archivo_permite_reintentar_y_conserva_el_anterior(
    plugin, monkeypatch, tmp_path, orden, fallo
):
    sesion, entidad = crear_caso(plugin)
    herramienta = sesion.tool(orden)
    herramienta.on_selection([entidad])
    ruta = tmp_path / "superficies.csv"
    anterior = b"archivo del proyectista\n"
    ruta.write_bytes(anterior)
    archivos = set(tmp_path.iterdir())
    contador = 0
    escribir = csv.DictWriter.writerow

    def rechazar(escritor, fila):
        nonlocal contador
        contador += 1
        if fallo == "permisos" or contador == 2:
            raise PermissionError("Fallo de E/S inducido")
        return escribir(escritor, fila)

    with monkeypatch.context() as contexto:
        contexto.setattr(csv.DictWriter, "writerow", rechazar)
        herramienta.on_option(str(ruta))
    assert ruta.read_bytes() == anterior
    assert set(tmp_path.iterdir()) == archivos
    assert herramienta._campos_texto is not None
    assert herramienta._valores_texto["path"] == str(ruta)
    assert "<fin>" not in sesion.out
    herramienta.on_enter()
    assert sesion.out[-1] == "<fin>"
    assert ruta.read_bytes() != anterior


@pytest.mark.parametrize("orden", ["CUBCSV", "-CUBCSV"])
@pytest.mark.parametrize("tipo_error", [ValueError, KeyError, TypeError])
def test_lectura_invalida_se_informa_sin_abrir_preguntas(
    plugin, monkeypatch, orden, tipo_error
):
    sesion, entidad = crear_caso(plugin)
    incidencias = modulo(plugin, "incidencias_ejecucion")
    incidencias.limpiar()
    antes = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)

    def rechazar(*_):
        raise tipo_error("Fuente incompleta inducida")

    monkeypatch.setattr(modulo(plugin, "cubiertas_cad"), "leer", rechazar)
    herramienta = sesion.tool(orden)
    herramienta.on_selection([entidad])
    assert sesion.out[-1] == "<fin>"
    assert getattr(herramienta, "_campos_texto", None) is None
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == antes
    registros = incidencias.consultar(sesion.document.doc)
    assert registros[-1]["handle"] == entidad.dxf.handle
    assert registros[-1]["tipo"] == tipo_error.__name__


@pytest.mark.parametrize("orden", ["CUBCSV", "-CUBCSV"])
def test_datos_incoherentes_al_exportar_no_se_tratan_como_ruta_incorrecta(
    plugin, monkeypatch, tmp_path, orden
):
    sesion, entidad = crear_caso(plugin)
    herramienta = sesion.tool(orden)
    herramienta.on_selection([entidad])

    def rechazar(*_):
        raise KeyError("faldones incompletos inducidos")

    monkeypatch.setattr(modulo(plugin, "cubiertas_representacion"), "escribir_csv", rechazar)
    herramienta.on_option(str(tmp_path / "superficies.csv"))
    assert herramienta._campos_texto is None
    assert sesion.out[-1] == "<fin>"
    assert not list(tmp_path.iterdir())
