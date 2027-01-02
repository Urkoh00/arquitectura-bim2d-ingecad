# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: índices conservadores y validación única conservan los resultados geométricos.
import random
from copy import deepcopy
from unittest.mock import patch

import pytest

from arquitectura_ingecad import (
    cubiertas,
    cubiertas_estructura,
    cubiertas_pluviales,
    ifc_energia,
)
from arquitectura_ingecad.geom import polygon
from arquitectura_ingecad.geom.soldadura import TOLERANCIA
from tests.test_r28b_b0_cubiertas import cargar


def test_resolver_valida_una_sola_vez_despues_de_asignar_identidades():
    modelo = cargar(1)['model']
    modelo['mode'] = 'automatic'
    modelo['base_offset'] = 3.0
    modelo['structure'] = cubiertas_estructura.configuracion()
    modelo['drainage'] = cubiertas_pluviales.configuracion()
    validar = cubiertas.validar_solucion
    vistos = []

    def comprobar(datos):
        vistos.append(deepcopy(datos))
        return validar(datos)

    with patch.object(cubiertas, 'validar_solucion', side_effect=comprobar) as llamada:
        resuelto = cubiertas.resolver(modelo)
    assert llamada.call_count == 1
    assert vistos[0] == resuelto
    assert resuelto['structure']['identities']
    assert resuelto['drainage']['identities']


def test_un_fallo_al_asignar_identidades_no_desactiva_la_validacion_posterior():
    modelo = cargar(1)['model']
    modelo['mode'] = 'automatic'
    modelo['structure'] = cubiertas_estructura.configuracion()
    recibido = []

    def fallar(datos):
        recibido.append(datos)
        raise ValueError('fallo sintético de identidad')

    with patch.object(cubiertas_estructura, 'sincronizar_identidades', side_effect=fallar), \
            pytest.raises(ValueError, match='fallo sintético'):
        cubiertas.resolver(modelo)
    recibido[0]['solution'] = None
    with pytest.raises(ValueError, match='falta'):
        cubiertas.validar_para_lectura(recibido[0])


def test_indice_de_cajas_coincide_con_el_barrido_sin_redondear():
    from arquitectura_ingecad.geom.indice_cajas import IndiceCajas

    azar = random.Random(781)
    cajas = []
    for _ in range(250):
        x, y = azar.uniform(-100, 100), azar.uniform(-100, 100)
        cajas.append((x, y, x + azar.uniform(0, 3), y + azar.uniform(0, 3)))
    cajas += [None, (702345.125, 4301234.125, 702346.125, 4301235.125)]
    indice = IndiceCajas(cajas)
    for caja in [*cajas, (0, 0, 0, 0), (1e-8, -1e-8, 2e-8, 3e-8)]:
        esperados = [i for i, otra in enumerate(cajas)
                     if not polygon.boxes_apart(caja, otra, TOLERANCIA)]
        assert indice.candidatos(caja, margen=TOLERANCIA) == esperados


def test_indice_no_visita_todas_las_cajas_en_cada_consulta():
    from arquitectura_ingecad.geom.indice_cajas import IndiceCajas

    cajas = [(i * 3, 0, i * 3 + 1, 1) for i in range(4096)]
    indice = IndiceCajas(cajas)
    with patch.object(polygon, 'boxes_apart', wraps=polygon.boxes_apart) as comparar:
        assert indice.candidatos((3000, 0, 3001, 1)) == [1000]
    assert comparar.call_count < 100


def test_emparejado_no_compara_cada_limite_con_todos_los_pendientes():
    class LimiteContado(dict):
        consultas = 0

        def __getitem__(self, clave):
            if clave in ('recinto', 'adyacente', 'elemento'):
                type(self).consultas += 1
            return super().__getitem__(clave)

    cara = {'outer': [(0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)], 'holes': []}
    limites = [LimiteContado(recinto=f'r{i}', adyacente=f'ausente{i}',
                             elemento=f'muro{i}', cara=cara, motivo='') for i in range(100)]
    resuelto = ifc_energia._emparejar(limites)
    assert LimiteContado.consultas < 2000
    assert len(resuelto) == 100
    for i, limite in enumerate(resuelto):
        assert limite['id'] == f'r{i}|limite|{i}'
        assert limite['correspondiente'] is None
        assert limite['motivo'] == 'No hay cara correspondiente congruente en el modelo; límite 2b'
