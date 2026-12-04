# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el inventario coincide con el contrato real de órdenes, perfiles, alias y manual.
import importlib
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope='module')
def inventario():
    modulo = importlib.import_module('scripts.inventario_ordenes')
    return modulo, modulo.generar()


@pytest.mark.parametrize('perfil', ['planos', 'bim', 'termico'])
def test_inventario_es_exactamente_la_especificacion(inventario, perfil):
    script, datos = inventario
    _, perfiles, especificaciones = script.cargar()
    spec = especificaciones[perfil]
    esperadas = set(spec.tools) | set(spec.commands)
    disponibles = {o['orden'] for o in datos['ordenes'] if o['perfiles'][perfil]['disponible']}
    assert disponibles == {n for n in esperadas if perfiles.disponible(n, perfil)}
    menu = {entrada.command for entrada, _ in script.entradas_menu(spec.menu)}
    barra = {entrada.command for entrada in spec.toolbar}
    assert {o['orden'] for o in datos['ordenes'] if o['perfiles'][perfil]['menu']} == menu
    assert {o['orden'] for o in datos['ordenes'] if o['perfiles'][perfil]['barra']} == barra
    aliases = {a: o['orden'] for o in datos['ordenes'] for a in o['perfiles'][perfil]['alias']}
    assert aliases == spec.aliases


def test_manual_y_json_generados_coinciden(inventario):
    script, datos = inventario
    assert json.loads((RAIZ / 'docs/INVENTARIO_ORDENES.json').read_text()) == datos
    manual = (RAIZ / 'docs/MANUAL.md').read_text()
    assert manual == script.actualizar_manual(manual, script.tabla(datos))
    variantes = {o['orden'] for o in datos['ordenes'] if o['variante_textual']}
    assert '-ARQDIAG' in variantes and '-CATALOGOEC' not in variantes


def test_inventario_restaura_el_perfil_del_proceso(monkeypatch, inventario):
    script, _ = inventario
    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    script.generar()
    import os
    assert os.environ['ARQ_PERFIL'] == 'planos'


def test_el_inventario_detecta_una_barra_desactualizada(inventario):
    script, datos = inventario
    import copy
    incompleto = copy.deepcopy(datos)
    leyenda = next(o for o in incompleto['ordenes'] if o['orden'] == 'LEYENDAARQ')
    leyenda['perfiles']['planos']['barra'] = []
    assert script.tabla(incompleto) != script.tabla(datos)


def test_manual_sin_marcadores_se_rechaza(inventario):
    script, datos = inventario
    with pytest.raises(ValueError, match='único bloque'):
        script.actualizar_manual('Manual sin inventario', script.tabla(datos))
