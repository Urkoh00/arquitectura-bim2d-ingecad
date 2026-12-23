# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el edificio de medida es determinista y asigna cada fuente a su planta real.
from collections import Counter

import pytest


def escenario(**opciones):
    from tests.escenario_grande import crear_edificio
    return crear_edificio(**opciones)


def test_una_planta_conserva_las_proporciones_del_edificio_grande():
    from arquitectura_ingecad.architectural import metadata
    from arquitectura_ingecad.levels import load
    edificio = escenario(plantas=1)
    registros = [metadata(e) for e in edificio.documento.doc.modelspace() if metadata(e)]
    cantidades = Counter(r['kind'] for r in registros)
    assert cantidades['wall'] == 100
    assert cantidades['opening'] == 52
    assert cantidades['space'] == 42
    assert cantidades['slab'] == 1
    assert cantidades['roof'] == 1
    assert cantidades['stair'] == 2
    viviendas = {r['unidad_uso'] for r in registros
                 if r['kind'] == 'space' and r.get('unidad_tipo') == 'vivienda'}
    assert len(viviendas) == 4
    nivel = load(edificio.documento.doc)['levels'][0]
    for r in registros:
        if r['kind'] in {'wall', 'opening', 'space', 'slab', 'roof', 'stair'}:
            assert r['level_id'] == nivel['id']
            if r['kind'] != 'roof':
                assert r['level'] == nivel['name']
    primero = edificio.recintos[0]
    assert primero['area'] == pytest.approx(3.8 * 2.8)


def test_otra_cota_se_asigna_a_su_planta_y_no_a_la_baja_con_desfase():
    from arquitectura_ingecad import mediciones
    from arquitectura_ingecad.architectural import metadata
    edificio = escenario(plantas=1, planta_inicial=1)
    fuentes = [metadata(e) for e in edificio.documento.doc.modelspace() if metadata(e)]
    assert all(r['level'] == 'Planta 1' for r in fuentes if r['kind'] == 'wall')
    _grupos, avisos = mediciones.medir(edificio.documento.doc)
    assert not any('cae en' in aviso or 'por su cota' in aviso for aviso in avisos)


def test_las_identidades_y_la_huella_no_cambian_al_regenerar_el_caso():
    from arquitectura_ingecad import expediente
    uno = escenario(plantas=1)
    dos = escenario(plantas=1)
    assert expediente.huella(uno.documento.doc) == expediente.huella(dos.documento.doc)
    assert [r['id'] for r in uno.recintos] == [r['id'] for r in dos.recintos]


@pytest.mark.lenta
def test_edificio_completo_con_seis_plantas_y_sin_avisos_de_planta_erronea():
    from arquitectura_ingecad import mediciones
    from arquitectura_ingecad.architectural import metadata
    edificio = escenario()
    fuentes = [metadata(e) for e in edificio.documento.doc.modelspace() if metadata(e)]
    cantidades = Counter(r['kind'] for r in fuentes)
    assert (cantidades['wall'], cantidades['opening'], cantidades['space']) == (600, 312, 252)
    assert cantidades['slab'] == 6
    assert cantidades['roof'] == 1
    assert cantidades['stair'] == 2
    assert len({r['level_id'] for r in fuentes if r['kind'] == 'wall'}) == 6
    assert len({r['unidad_uso'] for r in fuentes if r.get('unidad_tipo') == 'vivienda'}) == 24
    _grupos, avisos = mediciones.medir(edificio.documento.doc)
    assert not any('cae en' in aviso or 'por su cota' in aviso for aviso in avisos)
