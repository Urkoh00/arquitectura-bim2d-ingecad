# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: importación y sustitución por origen, con geometría e historial reales.
from copy import deepcopy

import pytest

from tests.aceptacion_planos2d import (
    Sesion,
    cargar_perfil,
    comprobar_deshacer,
    estado,
    modulo,
)
from tests.test_r45_lectura import minimo

SPEC = cargar_perfil()


def importador():
    return modulo('importar_plantagen')


def solo_muros():
    datos = minimo()
    for nombre in ('huecos', 'recintos', 'separaciones_virtuales'):
        datos[nombre] = []
    return datos


def propios(sesion, clase):
    return [e for e in sesion.entidades(clase) if sesion.datos(e).get('origen') == 'plantagen']


def test_muros_conservan_ejes_medidas_y_origen_en_un_paso():
    sesion = Sesion(SPEC)
    datos = solo_muros()
    informes = []
    comprobar_deshacer(sesion, lambda: informes.append(importador().importar_datos(sesion.ctx, datos)))
    informe = informes[0]
    assert informe.aplicado
    assert informe.creados['muros'] == 5
    assert not informe.avisos
    assert len(propios(sesion, 'wall')) == 5
    por_id = {sesion.datos(e)['id']: e for e in propios(sesion, 'wall')}
    for origen in datos['muros']:
        entidad = por_id['PG-' + origen['id']]
        registro = sesion.datos(entidad)
        assert registro['origen'] == 'plantagen' and registro['variante'] == 1
        assert registro['thickness'] == origen['espesor']
        assert registro['height'] == origen['altura']
        assert registro['base'] == origen['cota_base']
        assert registro['reference'] == origen['referencia']
        eje = origen['eje']
        assert list(entidad.get_points('xy')) == [(eje['x1'], eje['y1']), (eje['x2'], eje['y2'])]
        assert registro['wall_category'] == ('fachada' if origen['cara_exterior'] else 'particion')


def test_reimportar_sustituye_solo_el_origen_y_deshace_el_reemplazo():
    sesion = Sesion(SPEC)
    manual = sesion.muro((20, 0), (25, 0))
    manual_antes = deepcopy(sesion.datos(manual))
    assert importador().importar_datos(sesion.ctx, solo_muros()).aplicado
    anterior = estado(sesion)
    profundidad = sesion.history.depth
    nuevos = solo_muros()
    nuevos['cabecera']['variante'] = 2
    nuevos['muros'].pop()
    for registro in nuevos['muros']:
        registro['altura'] = 3
    informe = importador().importar_datos(sesion.ctx, nuevos)
    assert informe.aplicado and informe.creados['muros'] == 4
    assert sesion.history.depth == profundidad + 1
    assert sesion.datos(manual) == manual_antes
    assert len(propios(sesion, 'wall')) == 4
    assert {sesion.datos(e)['variante'] for e in propios(sesion, 'wall')} == {2}
    despues = estado(sesion)
    sesion.history.undo()
    assert estado(sesion) == anterior
    sesion.history.redo()
    assert estado(sesion) == despues


@pytest.mark.parametrize('incorrecta', (True, False))
def test_entrada_desconocida_o_vacia_no_borra_una_importacion(incorrecta):
    sesion = Sesion(SPEC)
    assert importador().importar_datos(sesion.ctx, solo_muros()).aplicado
    antes = estado(sesion)
    profundidad = sesion.history.depth
    datos = solo_muros()
    if incorrecta:
        datos['cabecera']['schema'] = 'desconocido'
    else:
        datos['muros'] = []
    resultado = importador().importar_datos(sesion.ctx, datos)
    assert not resultado.aplicado
    assert resultado.avisos
    assert estado(sesion) == antes
    assert sesion.history.depth == profundidad


def test_prefijo_no_autoriza_borrar_ni_sobrescribir_un_elemento_manual():
    sesion = Sesion(SPEC)
    manual = sesion.muro((20, 0), (25, 0))
    registro = {**sesion.datos(manual), 'id': 'PG-W001'}
    modulo('architectural')._xdata(sesion.document.doc.modelspace(), manual, registro)
    informe = importador().importar_datos(sesion.ctx, solo_muros())
    assert informe.aplicado
    assert sesion.datos(manual) == registro
    assert len(propios(sesion, 'wall')) == 4
    assert any('PG-W001' in aviso for aviso in informe.avisos)
    assert informe.omitidos['muros'] == 1


def test_fallo_en_la_tercera_entidad_no_deja_parcial_ni_reemplazo(monkeypatch):
    sesion = Sesion(SPEC)
    assert importador().importar_datos(sesion.ctx, solo_muros()).aplicado
    antes = estado(sesion)
    profundidad = sesion.history.depth
    espacio = sesion.document.doc.modelspace()
    original = espacio.add_lwpolyline
    contador = [0]

    def crear_y_fallar(*args, **kwargs):
        entidad = original(*args, **kwargs)
        contador[0] += 1
        if contador[0] == 3:
            raise RuntimeError('Fallo inyectado en la importación')
        return entidad

    monkeypatch.setattr(espacio, 'add_lwpolyline', crear_y_fallar)
    with pytest.raises(RuntimeError, match='inyectado'):
        importador().importar_datos(sesion.ctx, solo_muros())
    assert estado(sesion) == antes
    assert sesion.history.depth == profundidad


def test_dxf_persiste_origen_identidad_y_reimportacion(tmp_path):
    from core.document import Document

    sesion = Sesion(SPEC)
    assert importador().importar_datos(sesion.ctx, solo_muros()).aplicado
    ruta = tmp_path / 'importado.dxf'
    sesion.document.save_as(ruta)
    releida = Document.load(ruta)
    registros = [modulo('architectural').metadata(e) for e in releida.doc.modelspace()]
    muros = [r for r in registros if r and r.get('origen') == 'plantagen']
    assert {r['id'] for r in muros} == {'PG-W001', 'PG-W002', 'PG-W003', 'PG-W004', 'PG-W005'}
    assert all(r['variante'] == 1 for r in muros)
