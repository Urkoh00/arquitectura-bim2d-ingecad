# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la revisión previa a imprimir comparte validadores, avisa y nunca modifica ni bloquea.
from copy import deepcopy

from arquitectura_ingecad import architectural, architectural_v10 as A
from tests.escenario_auditoria4 import Sesion


def modulo():
    from arquitectura_ingecad import impresion_arq
    return impresion_arq


def test_avisos_reutilizan_la_integridad_y_el_estado_de_las_vistas():
    revisar = modulo()
    from arquitectura_ingecad.vistas_arq import generar
    with Sesion() as s:
        muro = s.muro((0, 0), (5, 0))
        abrir = A.create_opening(muro, 1, 0.9, 0, 2.1, kind='door')
        s.aplicar(abrir, kind='opening')
        generar(s.ctx, {'tipo': 'alzado', 'nombre': 'Prueba', 'p': [-1, -2], 'q': [6, -2],
                        'lado': [2, 0], 'profundidad': None, 'insert': [20, 0]})
        s.aplicar(A.edit_wall(muro, height=3.1))
        m = deepcopy(architectural.metadata(muro))
        m.pop('level_id')
        m.pop('level')
        architectural._xdata(s.d.doc.modelspace(), muro, m)
        puerta = deepcopy(architectural.metadata(abrir.entity))
        puerta['wall_id'] = 'muro_inexistente'
        architectural._xdata(s.d.doc.modelspace(), abrir.entity, puerta)
        antes = s.foto()
        avisos = revisar.recoger(s.d.doc)
        assert any('vista' in a.casefold() and 'obsoleta' in a for a in avisos)
        assert any('nivel' in a.casefold() for a in avisos)
        assert any('anfitrión' in a for a in avisos)
        assert s.foto() == antes
        assert revisar.avisar(s.ctx) is None
        assert s.foto() == antes


def test_las_capas_auxiliares_visibles_no_imprimibles_se_distinguen_de_las_ocultas():
    revisar = modulo()
    with Sesion() as s:
        capa = s.d.doc.layers.new('ARQ-PROYECCION-SUPERIOR', dxfattribs={'plot': 0})
        s.d.doc.modelspace().add_line((0, 0), (1, 0), dxfattribs={'layer': capa.dxf.name})
        assert any('ARQ-PROYECCION-SUPERIOR' in a for a in revisar.recoger(s.d.doc))
        capa.off()
        assert not any('ARQ-PROYECCION-SUPERIOR' in a for a in revisar.recoger(s.d.doc))


def test_fallo_de_diagnostico_no_veta_la_impresion(monkeypatch):
    revisar = modulo()
    with Sesion() as s:
        def fallar(_):
            raise ValueError('Catálogo dañado de prueba')
        monkeypatch.setattr(revisar, 'recoger', fallar)
        assert revisar.avisar(s.ctx) is None
        assert any('No se pudo completar' in a for a in s.avisos)
