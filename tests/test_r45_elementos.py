# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: huecos centrados, recintos por semilla y límites virtuales del contrato.
from copy import deepcopy

import pytest

from tests.aceptacion_planos2d import Sesion, comprobar_deshacer, estado, modulo
from tests.test_r45_importacion import SPEC, importador, propios
from tests.test_r45_lectura import DATOS, minimo


@pytest.fixture
def reactores():
    from core import commands

    for reactor in SPEC.reactors:
        commands.register_reactor(reactor, 'r45-reimportacion')
    yield
    commands.unregister_reactors('r45-reimportacion')


def test_importacion_completa_area_y_volumen_analiticos_en_un_paso():
    sesion = Sesion(SPEC)
    informes = []
    comprobar_deshacer(sesion, lambda: informes.append(importador().importar_datos(sesion.ctx, minimo())))
    informe = informes[0]
    assert informe.aplicado
    assert informe.creados == {'muros': 5, 'huecos': 5, 'recintos': 3, 'separaciones_virtuales': 1}
    assert not informe.avisos
    recintos = {sesion.datos(e)['use']: sesion.datos(e) for e in propios(sesion, 'space')}
    areas = {'pasillo': (3 - 0.15 - 0.06) * 7.7,
             'cocina': (12 - 3 - 0.15 - 0.06) * 3.85,
             'salon': (12 - 3 - 0.15 - 0.06) * 3.85}
    contrato = modulo('exchange').build(sesion.document.doc)
    por_id = {e['id']: e for e in contrato['elements']}
    for uso, registro in recintos.items():
        assert registro['area'] == pytest.approx(areas[uso])
        assert por_id[registro['id']]['volume'] == pytest.approx(areas[uso] * 2.7)
        assert registro['boundary_mode'] == 'walls'
        assert registro['origen'] == 'plantagen'
    assert len(propios(sesion, 'virtual_partition')) == 1
    separacion = propios(sesion, 'virtual_partition')[0]
    assert list(separacion.get_points('xy')) == [(3, 4), (12, 4)]
    assert sesion.datos(separacion)['id'] == 'PG-SV_cocina_salon'
    assert sesion.datos(separacion)['name'] == 'SV_cocina_salon'


@pytest.mark.parametrize('invertir', (False, True))
@pytest.mark.parametrize('mano', ('izquierda', 'derecha'))
@pytest.mark.parametrize('sentido', ('hacia_dentro', 'hacia_fuera'))
def test_huecos_aplican_el_lado_literal_del_eje_incluso_al_invertirlo(invertir, mano, sentido):
    datos = minimo()
    if invertir:
        datos['muros'][0]['eje'].update(x1=12, y1=0, x2=0, y2=0)
    datos['huecos'][0].update(mano=mano, sentido_apertura=sentido)
    sesion = Sesion(SPEC)
    informe = importador().importar_datos(sesion.ctx, datos)
    assert informe.aplicado
    huecos = {sesion.datos(e)['id']: sesion.datos(e) for e in propios(sesion, 'opening')}
    puerta = huecos['PG-D001']
    assert puerta['wall_id'] == 'PG-W001'
    assert puerta['offset'] == pytest.approx(1.5 - 0.9 / 2)
    assert puerta['offset'] + puerta['width'] / 2 == pytest.approx(1.5)
    assert puerta['side'] == (1 if sentido == 'hacia_dentro' else -1)
    assert puerta['hinge'] == (0 if mano == 'izquierda' else 1)
    assert huecos['PG-V001']['sill'] == pytest.approx(0.9)


@pytest.mark.parametrize('semilla', ({'x': 3, 'y': 2}, {'x': 30, 'y': 30}))
def test_semilla_dentro_de_muro_o_fuera_de_edificio_se_omite(semilla):
    datos = minimo()
    datos['recintos'][1]['semilla'] = semilla
    sesion = Sesion(SPEC)
    informe = importador().importar_datos(sesion.ctx, datos)
    assert informe.aplicado
    assert informe.creados['recintos'] == 2
    assert any('cocina' in a and ('semilla' in a or 'cerrad' in a) for a in informe.avisos)
    assert 'PG-cocina' not in {sesion.datos(e)['id'] for e in propios(sesion, 'space')}


def test_semilla_dentro_de_un_pilar_existente_se_omite_sin_tocarlo():
    sesion = Sesion(SPEC)
    herramienta = sesion.herramienta('PILAR')
    herramienta.on_point((7, 2))
    herramienta.on_enter()
    pilar = sesion.entidades('column')[0]
    original = deepcopy(sesion.datos(pilar))
    puntos = list(pilar.get_points('xyb'))
    informes = []
    comprobar_deshacer(sesion, lambda: informes.append(importador().importar_datos(sesion.ctx, minimo())))
    informe = informes[0]
    assert informe.aplicado
    assert informe.creados['recintos'] == 2
    actual = sesion.datos(pilar)
    # La regeneración separa sus franjas al incorporar la cota superior de los muros.
    # La definición propia y la geometría del pilar permanecen iguales.
    assert {k: v for k, v in actual.items() if k != 'insulation_bands'} == {
        k: v for k, v in original.items() if k != 'insulation_bands'}
    assert list(pilar.get_points('xyb')) == puntos
    assert sum(b['height'] for b in actual['insulation_bands']) == pytest.approx(actual['height'])
    assert any('pilar' in a for a in informe.avisos)


def test_dos_semillas_en_el_mismo_recinto_no_duplican_la_superficie():
    datos = minimo()
    datos['recintos'].append({**datos['recintos'][1], 'id': 'otra_cocina',
                              'semilla': {'x': 8, 'y': 2}})
    sesion = Sesion(SPEC)
    informe = importador().importar_datos(sesion.ctx, datos)
    assert informe.aplicado
    assert informe.creados['recintos'] == 3
    assert any('otra_cocina' in a and 'recinto' in a for a in informe.avisos)


def test_reimportacion_completa_no_duplica_ids_y_un_deshacer_recupera_todo(reactores):
    sesion = Sesion(SPEC)
    assert importador().importar_datos(sesion.ctx, minimo()).aplicado
    antes = estado(sesion)
    datos = minimo()
    datos['huecos'][0]['ancho'] = 1
    comprobar_deshacer(sesion, lambda: importador().importar_datos(sesion.ctx, datos))
    ids = [sesion.datos(e)['id'] for e in sesion.document.doc.modelspace()
           if (sesion.datos(e) or {}).get('origen') == 'plantagen']
    assert len(ids) == len(set(ids)) == 14
    sesion.history.undo()
    assert estado(sesion) == antes


def test_no_se_borra_un_muro_que_dejaria_una_carpinteria_manual_huerfana():
    sesion = Sesion(SPEC)
    assert importador().importar_datos(sesion.ctx, minimo()).aplicado
    pared = next(e for e in propios(sesion, 'wall') if sesion.datos(e)['id'] == 'PG-W001')
    sesion.hueco(pared, 7)
    antes = estado(sesion)
    profundidad = sesion.history.depth
    datos = minimo()
    datos['muros'].pop(0)
    informe = importador().importar_datos(sesion.ctx, datos)
    assert not informe.aplicado
    assert any('manual' in a and 'anfitrión' in a for a in informe.avisos)
    assert estado(sesion) == antes
    assert sesion.history.depth == profundidad


def test_ejemplo_real_se_importa_parcialmente_y_reporta_sus_defectos():
    import json

    datos = json.loads((DATOS / 'ejemplo_defensivo.json').read_text())
    sesion = Sesion(SPEC)
    informe = importador().importar_datos(sesion.ctx, datos)
    assert informe.aplicado
    assert informe.creados['muros'] == 10
    assert informe.omitidos['huecos'] >= 8
    assert informe.avisos
    assert not modulo('integrity').audit(sesion.document.doc)


def test_reimportar_conserva_la_carpinteria_manual_si_sigue_cabiendo():
    sesion = Sesion(SPEC)
    assert importador().importar_datos(sesion.ctx, minimo()).aplicado
    pared = next(e for e in propios(sesion, 'wall') if sesion.datos(e)['id'] == 'PG-W001')
    manual = sesion.hueco(pared, 7)
    original = deepcopy(sesion.datos(manual))
    comprobar_deshacer(sesion, lambda: importador().importar_datos(sesion.ctx, minimo()))
    assert sesion.datos(manual) == original
    assert manual in sesion.document.doc.modelspace()


def test_reimportar_no_reduce_un_muro_si_invalida_una_carpinteria_manual():
    sesion = Sesion(SPEC)
    assert importador().importar_datos(sesion.ctx, minimo()).aplicado
    pared = next(e for e in propios(sesion, 'wall') if sesion.datos(e)['id'] == 'PG-W001')
    sesion.hueco(pared, 7)
    antes = estado(sesion)
    profundidad = sesion.history.depth
    datos = minimo()
    datos['muros'][0]['altura'] = 1.9
    informe = importador().importar_datos(sesion.ctx, datos)
    assert not informe.aplicado
    assert any('manual' in aviso for aviso in informe.avisos)
    assert estado(sesion) == antes
    assert sesion.history.depth == profundidad


def test_si_ningun_recinto_se_puede_crear_se_recupera_la_importacion_previa():
    sesion = Sesion(SPEC)
    assert importador().importar_datos(sesion.ctx, minimo()).aplicado
    antes = estado(sesion)
    profundidad = sesion.history.depth
    datos = minimo()
    datos['muros'] = []
    datos['huecos'] = []
    datos['separaciones_virtuales'] = []
    informe = importador().importar_datos(sesion.ctx, datos)
    assert not informe.aplicado
    assert not any(informe.creados.values())
    assert estado(sesion) == antes
    assert sesion.history.depth == profundidad


def test_cota_y_nivel_importados_no_cambian_el_nivel_activo_ni_las_cotas_manuales():
    sesion = Sesion(SPEC)
    manual = sesion.muro((20, 0), (24, 0))
    registro_manual = deepcopy(sesion.datos(manual))
    niveles = modulo('levels')
    activo = niveles.load(sesion.document.doc)['active']
    datos = minimo()
    datos['cabecera'].update(cota_nivel_m=3.4, nivel_por_defecto='planta_alta')
    for muro in datos['muros']:
        muro.update(nivel='planta_alta', cota_base=3.4)
    for recinto in datos['recintos']:
        recinto.update(nivel='planta_alta', cota=3.4)
    informes = []
    comprobar_deshacer(sesion, lambda: informes.append(importador().importar_datos(sesion.ctx, datos)))
    assert informes[0].aplicado
    assert informes[0].creados['recintos'] == 3
    assert niveles.load(sesion.document.doc)['active'] == activo
    assert sesion.datos(manual) == registro_manual
    for clase in ('wall', 'space', 'virtual_partition'):
        assert all(sesion.datos(e)['base'] == 3.4 for e in propios(sesion, clase))



def test_fachada_aislada_no_infiere_el_lado_por_sus_recintos():
    datos = minimo()
    datos['muros'] = datos['muros'][:1]
    datos['huecos'] = datos['huecos'][:1]
    datos['recintos'] = []
    datos['separaciones_virtuales'] = []
    sesion = Sesion(SPEC)
    informe = importador().importar_datos(sesion.ctx, datos)
    assert informe.aplicado
    assert informe.creados['huecos'] == 1
    assert sesion.datos(propios(sesion, 'opening')[0])['side'] == 1
