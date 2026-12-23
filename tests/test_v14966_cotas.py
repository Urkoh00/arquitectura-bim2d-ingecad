# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: pendientes derivadas y continuación de cadenas mediante dimensiones nativas y un solo Deshacer.
from types import SimpleNamespace

import pytest

from arquitectura_ingecad import cubiertas, cubiertas_cad, rampas, rampa_tools
from arquitectura_ingecad import architectural, cotas
from tests.escenario_auditoria4 import Sesion


def modulo():
    from arquitectura_ingecad import cotas_pendiente
    return cotas_pendiente


def test_pendiente_del_faldon_usa_su_superficie_real_y_no_la_longitud_de_la_cota():
    cp = modulo()
    with Sesion() as s:
        from arquitectura_ingecad.levels import load
        fuente = cubiertas.crear_fuente([(0, 0), (6, 0), (6, 4), (0, 4)],
                                       nivel_id=load(s.d)['active'], desfase=3, pendiente=0.32)
        s.h.execute(cubiertas_cad.crear(fuente))
        info = cp.medir(s.d.doc, fuente['id'], (3, 0.5))
        assert info['porcentaje'] == pytest.approx(32.0)
        cp.crear(s.ctx, fuente['id'], (3, 0.5), (10, 0))
        cota = list(s.d.doc.modelspace().query('DIMENSION'))[0]
        assert '32' in cota.dxf.text and '%' in cota.dxf.text
        assert cota.dxf.dimstyle == cotas.DIM_STYLE
        assert cp.estado(s.d.doc, cota) == 'al día'
        s.h.undo()
        assert not list(s.d.doc.modelspace().query('DIMENSION'))
        s.h.redo()
        assert len(list(s.d.doc.modelspace().query('DIMENSION'))) == 1


def test_la_cota_de_rampa_se_invalida_y_se_actualiza_sin_cambiar_el_modelo():
    cp = modulo()
    with Sesion() as s:
        datos = rampas.registro((0, 0), 0, {'rise': 0.3, 'slope': 6.0})
        cambio = rampa_tools.CrearRampa(datos)
        s.h.execute(cambio)
        contrato = s.contrato()
        cp.crear(s.ctx, datos['id'], (1, 0), (10, 2))
        assert s.contrato() == contrato
        original = list(s.d.doc.modelspace().query('DIMENSION'))[0]
        identificador = architectural.metadata(original)['id']
        s.h.execute(rampa_tools.EditarRampa(cambio.entity, {'slope': 8.0}))
        assert cp.estado(s.d.doc, original) == 'obsoleta'
        cp.actualizar(s.ctx)
        actual = list(s.d.doc.modelspace().query('DIMENSION'))[0]
        assert '8' in actual.dxf.text
        assert architectural.metadata(actual)['id'] == identificador
        assert cp.estado(s.d.doc, actual) == 'al día'
        s.h.undo()
        assert original in s.d.doc.modelspace()
        s.h.redo()
        assert len(list(s.d.doc.modelspace().query('DIMENSION'))) == 1


def test_continuar_dos_cotas_no_escribe_hasta_confirmar_y_solo_deja_un_deshacer():
    from arquitectura_ingecad import cota_cadena_tools as cadena
    from tools.base import ToolContext
    with Sesion() as s:
        s.h.execute(cotas._StyleCommand(0.2))
        s.h.execute(cotas.dimension_commands([((0, 0), (2, 0), (0, 1))], s.d)[0])
        base = list(s.d.doc.modelspace().query('DIMENSION'))[0]
        servicios = SimpleNamespace(window=SimpleNamespace(document=s.d), pick_entity=lambda _p: base)
        tool = cadena.CotaCadenaTool(ToolContext(s.h.execute, s.avisos.append, s.avisos.append,
                                               lambda: None, services=servicios))
        tool.start()
        tool.on_point((1, 1))
        tool.on_point((5, 0))
        tool.on_point((8, 0))
        assert len(list(s.d.doc.modelspace().query('DIMENSION'))) == 1
        tool.on_enter()
        assert len(list(s.d.doc.modelspace().query('DIMENSION'))) == 3
        s.h.undo()
        assert list(s.d.doc.modelspace().query('DIMENSION')) == [base]
        s.h.redo()
        assert len(list(s.d.doc.modelspace().query('DIMENSION'))) == 3


def test_barrido_existente_mide_las_caras_interiores_en_vez_de_los_ejes():
    with Sesion() as s:
        s.muro((0, 0), (0, 4), espesor=0.3)
        s.muro((5, 0), (5, 4), espesor=0.3)
        puntos = cotas.crossings(cotas.outline_edges(s.d.doc), (-1, 2), (6, 2))
        assert [p[0] for p in puntos] == pytest.approx([-0.15, 0.15, 4.85, 5.15])
