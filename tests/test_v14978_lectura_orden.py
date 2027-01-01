# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las consultas se reutilizan solo durante la lectura de la misma orden y dibujo.
from unittest.mock import patch

import pytest
from core.document import Document

from arquitectura_ingecad import indice_orden, level_layers, levels, parameters_arq, wall_constraints


def documento():
    dibujo = Document.new()
    levels.StoreCatalog(levels.load(dibujo)).do(dibujo)
    return dibujo


@pytest.mark.parametrize('consulta', ['niveles', 'opciones', 'nivel_hueco'])
def test_una_consulta_real_por_orden_y_nada_retenido_despues(consulta):
    modelo = documento()
    catalogo = levels.load(modelo)
    if consulta == 'niveles':
        modulo, nombre = levels, 'validate'
        leer = lambda: levels.load(modelo)
    elif consulta == 'opciones':
        modulo, nombre = parameters_arq, 'load_defaults'
        leer = lambda: parameters_arq.general_options(modelo)
    else:
        modulo, nombre = wall_constraints, 'resolve'
        pared = {'id': 'pared', 'base': 0.0, 'height': 3.0,
                 'level_id': catalogo['active'], 'height_constraint': 'fixed'}
        hueco = {'id': 'hueco', 'sill': 0.5}
        leer = lambda: level_layers.opening_level(modelo.doc, hueco, pared)
    with patch.object(modulo, nombre, wraps=getattr(modulo, nombre)) as real:
        with indice_orden.lectura(modelo.doc):
            primero = leer()
            with indice_orden.lectura(modelo.doc):
                assert leer() == primero
            assert leer() == primero
        assert real.call_count == 1
        assert indice_orden.actual(modelo.doc) is None
        with indice_orden.lectura(modelo.doc):
            assert leer() == primero
        assert real.call_count == 2


def test_un_resultado_mutable_no_contamina_otro_lector():
    modelo = documento()
    with indice_orden.lectura(modelo.doc):
        primero = levels.load(modelo)
        original = primero['levels'][0]['elevation']
        primero['levels'][0]['elevation'] = 999
        assert levels.load(modelo)['levels'][0]['elevation'] == original
        primero = parameters_arq.general_options(modelo)
        primero['materiales_constructivos']['ajeno'] = {'dato': 999}
        assert 'ajeno' not in parameters_arq.general_options(modelo)['materiales_constructivos']


def test_otro_dibujo_no_comparte_consultas_y_deshacer_refresca_en_otra_orden():
    primero, segundo = documento(), documento()
    catalogo = levels.load(segundo)
    catalogo['levels'][0]['elevation'] = 4
    cambio = levels.StoreCatalog(catalogo)
    cambio.do(segundo)
    with indice_orden.lectura(primero.doc):
        assert levels.load(primero)['levels'][0]['elevation'] == 0
        with indice_orden.lectura(segundo.doc):
            assert levels.load(segundo)['levels'][0]['elevation'] == 4
        assert levels.load(primero)['levels'][0]['elevation'] == 0
    cambio.undo(segundo)
    with indice_orden.lectura(segundo.doc):
        assert levels.load(segundo)['levels'][0]['elevation'] == 0


def test_un_error_no_se_cachea_y_la_siguiente_lectura_vuelve_a_validar():
    modelo = documento()
    validar = levels.validate
    with patch.object(levels, 'validate', side_effect=[ValueError('fallo sintético'),
                                                     validar(levels.load(modelo))]) as real:
        with indice_orden.lectura(modelo.doc):
            with pytest.raises(levels.CatalogoNivelesInvalido, match='fallo sintético'):
                levels.load(modelo)
            assert levels.load(modelo)['levels']
        assert real.call_count == 2
