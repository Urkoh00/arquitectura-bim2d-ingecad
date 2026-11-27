# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: aceptación del paquete publicado, órdenes de Planos 2D e integridad al editar.
import ast
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.aceptacion_planos2d import (
    RAIZ,
    Sesion,
    cargar_perfil,
    comprobar_deshacer,
    comprobar_modelo,
    estado,
    inventario,
    modulo,
    puntos,
    preparar_casa,
    responder,
)


SPEC = cargar_perfil()
ORDENES = inventario(SPEC)


@pytest.fixture(autouse=True)
def perfil_planos(monkeypatch):
    monkeypatch.setenv("ARQ_PERFIL", "planos")


def test_declaracion_literal_del_paquete():
    arbol = ast.parse((RAIZ / "arquitectura" / "__init__.py").read_text())
    asignaciones = [
        nodo.value for nodo in arbol.body
        if isinstance(nodo, ast.Assign)
        and any(isinstance(destino, ast.Name) and destino.id == "PLUGIN" for destino in nodo.targets)
    ]
    assert len(asignaciones) == 1
    llamada = asignaciones[0]
    assert isinstance(llamada, ast.Call)
    assert isinstance(llamada.func, ast.Name) and llamada.func.id == "PluginSpec"
    literales = {dato.arg: dato.value.value for dato in llamada.keywords
                 if isinstance(dato.value, ast.Constant)}
    assert literales.get("id") == "arquitectura"
    assert isinstance(literales.get("name"), str) and literales["name"]


def test_primera_regeneracion_deshace_sus_capas_sin_borrar_las_preexistentes():
    from core.layers import NewLayerCommand

    for preexistente in (False, True):
        sesion = Sesion(SPEC)
        capa = modulo("openings").SYMBOL_LAYER
        if preexistente:
            sesion.history.execute(NewLayerCommand(capa, color=2))
        comprobar_deshacer(sesion, lambda: sesion.muro())
        sesion.history.undo()
        assert (capa in sesion.document.doc.layers) == preexistente


CODIGO_LIMPIO = r'''
import importlib.abc
import json
import pathlib
import sys

anfitrion = pathlib.Path(sys.argv[1]).resolve()
paquete = pathlib.Path(sys.argv[2]).resolve()
sys.path.insert(0, str(anfitrion))

class SinDesarrollo(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in {"tests", "vendor", "ingetrazo_ext"}:
            raise ModuleNotFoundError("Dependencia de desarrollo: " + fullname)

sys.meta_path.insert(0, SinDesarrollo())
from core.plugins import load_plugin
cargado = load_plugin(paquete, bundled=False)
assert cargado.available, cargado.reason
assert cargado.spec.id == "arquitectura"
assert cargado.spec.tools
assert not any(n == "tests" or n.startswith("tests.") for n in sys.modules)
print(json.dumps({"id": cargado.spec.id, "version": cargado.spec.version,
                  "herramientas": sorted(cargado.spec.tools), "plataforma": sys.platform}))
'''


def test_instalacion_solo_paquete_publicado(tmp_path):
    paquete = tmp_path / "arquitectura"
    shutil.copytree(RAIZ / "arquitectura", paquete, ignore=shutil.ignore_patterns("__pycache__"))
    anfitrion = Path(sys.modules["core.document"].__file__).resolve().parents[1]
    entorno = dict(os.environ, ARQ_PERFIL="planos", PYTHONDONTWRITEBYTECODE="1")
    resultado = subprocess.run(
        [sys.executable, "-I", "-c", CODIGO_LIMPIO, str(anfitrion), str(paquete)],
        cwd=tmp_path,
        env=entorno,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    datos = json.loads(resultado.stdout.splitlines()[-1])
    assert datos["version"] == SPEC.version
    assert datos["herramientas"] == sorted(SPEC.tools)


@pytest.mark.parametrize("nombre", sorted(ORDENES))
def test_cada_orden_publicada_resuelve_y_se_instancia(nombre):
    assert nombre in SPEC.tools or nombre in SPEC.commands, (nombre, ORDENES[nombre])
    sesion = Sesion(SPEC)
    if nombre in SPEC.tools:
        instancia = SPEC.tools[nombre](sesion.ctx)
        assert callable(instancia.start), nombre
    else:
        assert callable(SPEC.commands[nombre]), nombre
    for alias, destino in SPEC.aliases.items():
        if destino == nombre:
            assert destino in SPEC.tools or destino in SPEC.commands, alias


def test_perfil_publicado_no_ofrece_estructura_ni_pluviales():
    # Se comprueba el límite de publicación, sin ejecutar esos motores.
    for nombre in ("ESTRUCTURACUBIERTA", "PLUVIALCUBIERTA"):
        assert nombre not in ORDENES, nombre
        assert "-" + nombre not in ORDENES, nombre


def test_limite_de_publicacion_conserva_el_registro_en_el_perfil_ampliado():
    perfiles = modulo("perfiles")
    for nombre in ("ESTRUCTURACUBIERTA", "PLUVIALCUBIERTA"):
        assert not perfiles.disponible(nombre, perfiles.PLANOS)
        assert perfiles.disponible(nombre, perfiles.BIM)


RECORRIDOS = (
    "MURO", "MUROCURVO", "MUROPARALELO", "PILAR", "CARPINTERIA", "PUERTAARQ",
    "VENTANAARQ", "HUECOARQ", "RECINTO", "SUPERFICIES", "COTAMUROS", "ESTIRAMURO",
    "PARTEMURO", "UNIRMURO", "DIVIDEMURO", "PIVOTAMURO", "SECCIONARQ", "ALZADOARQ",
)


@pytest.mark.parametrize("nombre", RECORRIDOS)
def test_recorrido_minimo_con_un_deshacer(nombre):
    assert nombre in ORDENES
    sesion = preparar_casa(SPEC)
    if nombre == "SUPERFICIES":
        puntos(sesion.herramienta("RECINTO"), (5, 4))
    if nombre == "UNIRMURO":
        sesion.muro((20, 0), (24, 0))
        sesion.muro((26, 0), (30, 0))

    def accion():
        herramienta = sesion.herramienta(nombre)
        if nombre == "MURO":
            puntos(herramienta, (20, 20), (25, 20))
        elif nombre == "MUROCURVO":
            puntos(herramienta, (20, 20), (25, 20), terminar=False)
            herramienta.on_option("1")
            herramienta.on_enter()
        elif nombre == "MUROPARALELO":
            herramienta.on_option("2")
            puntos(herramienta, (5, 0.15), (5, 3), (5, 4))
        elif nombre == "PILAR":
            puntos(herramienta, (20, 20))
        elif nombre in ("CARPINTERIA", "PUERTAARQ", "VENTANAARQ", "HUECOARQ"):
            puntos(herramienta, (5, 0.15), (7, 0.15))
        elif nombre == "RECINTO":
            puntos(herramienta, (5, 4))
        elif nombre == "SUPERFICIES":
            puntos(herramienta, (20, 20))
        elif nombre == "COTAMUROS":
            puntos(herramienta, (-1, 4), (11, 4))
        elif nombre in ("ESTIRAMURO", "PIVOTAMURO"):
            puntos(herramienta, (9.5, 0.15), (12, 1 if nombre == "PIVOTAMURO" else 0))
        elif nombre == "PARTEMURO":
            puntos(herramienta, (8, 0.15), (6, 0.15), (7, 0.15))
        elif nombre == "UNIRMURO":
            puntos(herramienta, (22, 0.15), (28, 0.15))
        elif nombre == "DIVIDEMURO":
            herramienta.on_option("longitud")
            herramienta.on_option("2")
            puntos(herramienta, (0, 8), (10, 8))
        else:
            puntos(herramienta, (-1, -2), (11, -2), (5, 4), (20, -10))

    comprobar_deshacer(sesion, accion)


def test_cuadro_superficies_actualizar_y_rehacer_conservan_identidad():
    sesion = preparar_casa(SPEC)
    puntos(sesion.herramienta("RECINTO"), (5, 4))
    comprobar_deshacer(sesion, lambda: puntos(sesion.herramienta("SUPERFICIES"), (20, 20)))
    identidades = {sesion.datos(e)["table_id"] for e in sesion.entidades("area_table")}
    assert len(identidades) == 1
    comprobar_deshacer(sesion, lambda: sesion.herramienta("SUPERFICIES").on_option("actualizar"))


@pytest.fixture
def reactores():
    from core.commands import register_reactor, unregister_reactors

    propietario = "aceptacion-r40"
    for reactor in SPEC.reactors:
        register_reactor(reactor, propietario)
    yield
    unregister_reactors(propietario)


@pytest.mark.parametrize("operacion", ("estirar", "partir", "unir", "mover", "borrar"))
def test_editar_muro_con_hueco_conserva_datos_y_restaura(operacion, reactores):
    from core import actions

    sesion = Sesion(SPEC)
    muro = sesion.muro()
    hueco = sesion.hueco(muro)
    identidad = sesion.datos(hueco)["id"]
    if operacion == "unir":
        sesion.muro((12, 0), (16, 0))

    def accion():
        if operacion == "mover":
            sesion.history.execute(actions.move_entities([muro], 0.0, 3.0))
        elif operacion == "borrar":
            sesion.history.execute(actions.EraseCommand([muro]))
        else:
            nombre = {"estirar": "ESTIRAMURO", "partir": "PARTEMURO", "unir": "UNIRMURO"}[operacion]
            herramienta = sesion.herramienta(nombre)
            coordenadas = {
                "estirar": ((9.9, 0.15), (12, 0)),
                "partir": ((8, 0.15), (6, 0.15), (7, 0.15)),
                "unir": ((8, 0.15), (14, 0.15)),
            }
            puntos(herramienta, *coordenadas[operacion])
        if operacion == "borrar":
            assert not sesion.entidades("opening")
        else:
            conservado = next(e for e in sesion.entidades("opening") if sesion.datos(e)["id"] == identidad)
            assert sesion.datos(conservado)["offset"] == pytest.approx(2.0)
            assert sesion.datos(conservado)["wall_id"] == sesion.datos(muro)["id"]

    comprobar_deshacer(sesion, accion)


def test_deshacer_movimiento_restaura_marco_y_permite_otro_movimiento(reactores):
    from core import actions

    sesion = Sesion(SPEC)
    muro = sesion.muro()
    sesion.hueco(muro)
    original = estado(sesion)
    sesion.history.execute(actions.move_entities([muro], 0.0, 3.0))
    sesion.history.undo()
    assert estado(sesion) == original
    comprobar_deshacer(sesion, lambda: sesion.history.execute(actions.move_entities([muro], 1.0, 0.0)))
    assert sesion.datos(muro)["a"] == pytest.approx([1.0, 0.0])


@pytest.mark.parametrize("edicion", ("cubierta", "nivel"))
def test_cubierta_convexa_y_muro_dependiente_conservan_identidad(edicion):
    sesion = Sesion(SPEC)
    contorno = sesion.document.doc.modelspace().add_lwpolyline(
        [(0, 0), (6, 0), (6, 6), (0, 6)], close=True
    )

    def crear():
        herramienta = sesion.herramienta("-CUBIERTAARQ")
        herramienta.on_selection([contorno])
        responder(herramienta)

    comprobar_deshacer(sesion, crear)
    cubierta = sesion.entidades("roof")[0]
    muro = sesion.muro((0, 0.15), (6, 0.15), height_constraint="roof", roof_id=sesion.datos(cubierta)["id"])
    identidad = sesion.datos(muro)["id"]
    altura = sesion.datos(muro)["height"]

    def editar():
        if edicion == "nivel":
            niveles = modulo("levels")
            catalogo = niveles.load(sesion.document)
            catalogo["levels"][0]["elevation"] += 1.0
            niveles.apply(sesion.ctx, catalogo)
        else:
            cad = modulo("cubiertas_cad")
            modelo = cad.leer(cubierta)
            modelo["base_offset"] += 1.0
            modulo("transactions").apply_architectural_change(sesion.ctx, cad.editar(cubierta, modelo), kind="roof")
        assert sesion.datos(muro)["id"] == identidad
        assert sesion.datos(muro)["height"] != altura

    comprobar_deshacer(sesion, editar)
