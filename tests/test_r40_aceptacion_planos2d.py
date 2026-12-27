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
    comprobar_solucion_comun,
    estado,
    inventario,
    modulo,
    preparar_casa,
    puntos,
    responder,
)

SPEC = cargar_perfil()
ORDENES = inventario(SPEC)


@pytest.mark.parametrize("nombre", sorted(SPEC.tools))
def test_cada_herramienta_del_perfil_tiene_recorrido(nombre, monkeypatch):
    from tests import recorridos_planos2d as recorridos

    base = nombre.lstrip("-")
    if base in recorridos.CONSULTAS or base in recorridos.CONFIGURACION:
        # Estas órdenes se inventarían y se instancian; no dibujan un elemento.
        return
    assert base in recorridos.RECORRIDOS, "Falta declarar el recorrido de " + nombre
    sesion = recorridos.preparar(SPEC, nombre)
    comprobar_deshacer(sesion, lambda: recorridos.ejecutar(sesion, nombre, monkeypatch))


@pytest.fixture(autouse=True)
def perfil_planos(monkeypatch):
    monkeypatch.setenv("ARQ_PERFIL", "planos")


def test_declaracion_literal_del_paquete():
    arbol = ast.parse((RAIZ / "arquitectura_ingecad" / "__init__.py").read_text())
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
    assert literales.get("id") == "arquitectura_ingecad"
    assert isinstance(literales.get("name"), str) and literales["name"]


def test_la_puerta_de_aceptacion_no_certifica_otro_sistema_como_windows(tmp_path, monkeypatch):
    from scripts import aceptar_planos2d

    monkeypatch.setattr(aceptar_planos2d.sys, "platform", "linux")
    assert aceptar_planos2d.ejecutar(["--salida", str(tmp_path)]) == 2
    resultado = json.loads((tmp_path / "resultado.json").read_text())
    assert not resultado["windows"]
    assert resultado["resultado"] == "PENDIENTE"
    assert resultado["bateria"] == {}


def test_primera_regeneracion_deshace_sus_capas_sin_borrar_las_preexistentes():
    from core.layers import NewLayerCommand

    for preexistente in (False, True):
        sesion = Sesion(SPEC)
        capa = modulo("openings").SYMBOL_LAYER
        if preexistente:
            sesion.history.execute(NewLayerCommand(capa, color=2))
        comprobar_deshacer(sesion, lambda sesion=sesion: sesion.muro())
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
        if fullname.split(".")[0] in {"tests", "vendor", "arquitectura_ingetrazo"}:
            raise ModuleNotFoundError("Dependencia de desarrollo: " + fullname)

sys.meta_path.insert(0, SinDesarrollo())
from core.plugins import load_plugin
cargado = load_plugin(paquete, bundled=False)
assert cargado.available, cargado.reason
assert cargado.spec.id == "arquitectura_ingecad"
assert cargado.spec.tools
assert not any(n == "tests" or n.startswith("tests.") for n in sys.modules)
print(json.dumps({"id": cargado.spec.id, "version": cargado.spec.version,
                  "herramientas": sorted(cargado.spec.tools), "plataforma": sys.platform}))
'''


@pytest.mark.parametrize("modulo_ausente", (None, "wall_tools.py"))
def test_instalacion_solo_paquete_publicado(tmp_path, modulo_ausente):
    paquete = tmp_path / "arquitectura_ingecad"
    shutil.copytree(RAIZ / "arquitectura_ingecad", paquete, ignore=shutil.ignore_patterns("__pycache__"))
    if modulo_ausente:
        (paquete / modulo_ausente).unlink()
    anfitrion = Path(sys.modules["core.document"].__file__).resolve().parents[1]
    entorno = dict(os.environ, ARQ_PERFIL="planos", PYTHONDONTWRITEBYTECODE="1")
    resultado = subprocess.run(
        [sys.executable, "-X", "utf8", "-I", "-c", CODIGO_LIMPIO, str(anfitrion), str(paquete)],
        cwd=tmp_path,
        env=entorno,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=90,
        check=False,
    )
    if modulo_ausente:
        assert resultado.returncode != 0
        assert "wall_tools" in resultado.stdout + resultado.stderr
        return
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    datos = json.loads(resultado.stdout.splitlines()[-1])
    assert datos["version"] == SPEC.version
    assert datos["herramientas"] == sorted(SPEC.tools)


def test_una_orden_de_menu_sin_registro_no_pasa_el_arnes():
    from dataclasses import replace

    from core.plugins import MenuItem

    incompleto = replace(SPEC, menu=(*SPEC.menu, MenuItem("Caso de control", "ORDEN_AUSENTE")))
    detectadas = inventario(incompleto)
    assert "ORDEN_AUSENTE" in detectadas
    assert "ORDEN_AUSENTE" not in incompleto.tools
    assert "ORDEN_AUSENTE" not in incompleto.commands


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


def test_perfil_publicado_no_ofrece_estructura_y_admite_trazado_de_pluviales():
    for nombre in ("ESTRUCTURACUBIERTA",):
        assert nombre not in ORDENES, nombre
        assert "-" + nombre not in ORDENES, nombre
    assert {"PLUVIALCUBIERTA", "-PLUVIALCUBIERTA"} <= set(ORDENES)


def test_limite_de_publicacion_conserva_el_registro_en_el_perfil_ampliado():
    perfiles = modulo("perfiles")
    for nombre in ("ESTRUCTURACUBIERTA",):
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


def test_segunda_rejilla_no_borra_la_capa_de_la_primera_al_deshacer():
    sesion = Sesion(SPEC)
    sesion.herramienta("EJES").on_point((0, 0))
    comprobar_deshacer(sesion, lambda: sesion.herramienta("EJES").on_point((20, 0)))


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


def test_partir_realoja_el_hueco_del_tramo_nuevo_sin_perder_identidad():
    sesion = Sesion(SPEC)
    muro = sesion.muro()
    hueco = sesion.hueco(muro, 8.0)
    identidad = sesion.datos(hueco)["id"]
    original = sesion.datos(muro)["id"]

    def partir():
        puntos(sesion.herramienta("PARTEMURO"), (5, 0.15), (6, 0.15), (7, 0.15))
        assert sesion.datos(hueco)["id"] == identidad
        assert sesion.datos(hueco)["wall_id"] != original
        assert sesion.datos(hueco)["offset"] == pytest.approx(1.0)
        assert tuple(hueco.get_points("xy")[0]) == pytest.approx((8.0, 0.0))

    comprobar_deshacer(sesion, partir)


@pytest.mark.parametrize("tipo", ("L", "T", "X"))
def test_editar_encuentros_regenera_planta_y_solidos_sin_solapes(tipo, reactores):
    from core import actions

    sesion = Sesion(SPEC)
    extremos = {"L": ((0, 0), (0, 5)), "T": ((5, 0), (5, 5)), "X": ((5, -5), (5, 5))}
    sesion.muro()
    contiguo = sesion.muro(*extremos[tipo])
    resultado = comprobar_solucion_comun(sesion)
    # Un oráculo analítico de la unión impide aceptar huecos o una solución vacía.
    area = sum(geometria["area"] for geometria in resultado.walls.values())
    esperado = {"L": 4.5, "T": 4.455, "X": 5.91}[tipo]
    assert area == pytest.approx(esperado, abs=1e-7)

    def editar():
        sesion.history.execute(actions.move_entities([contiguo], 0.4, 0.0))
        comprobar_solucion_comun(sesion)

    comprobar_deshacer(sesion, editar)
    comprobar_solucion_comun(sesion)


def test_muro_curvo_con_hueco_sigue_el_arco_y_recorta_el_intrados():
    import math

    sesion = Sesion(SPEC)
    muro = sesion.muro(bulge=0.25)
    hueco = sesion.hueco(muro)
    identidad = sesion.datos(hueco)["id"]
    comprobar_solucion_comun(sesion)

    def estirar():
        herramienta = sesion.herramienta("ESTIRAMURO")
        sesion.servicios.designada = muro
        herramienta.on_point((10, 0))
        sesion.servicios.designada = None
        geometria = modulo("wall_tools").spec_of(sesion.datos(muro))
        herramienta.on_point(geometria.point(geometria.length + 1.0, 0.0))
        herramienta.on_enter()
        assert sesion.datos(hueco)["id"] == identidad
        assert sesion.datos(hueco)["wall_id"] == sesion.datos(muro)["id"]
        resultado = comprobar_solucion_comun(sesion)
        marco = resultado.specs[sesion.datos(muro)["id"]]
        centro = modulo("openings").plan_symbol(marco, sesion.datos(hueco))
        assert centro
        arcos = [e for e in sesion.entidades("junction_edge") if e.dxftype() == "ARC"]
        assert len(arcos) >= 4, "El vano debe interrumpir ambas caras curvas"
        for entidad in arcos:
            assert math.dist(tuple(entidad.dxf.center)[:2], marco.c) <= 1e-7

    comprobar_deshacer(sesion, estirar)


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
