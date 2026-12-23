# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: proyecciones de plantas vecinas, vigencia, historial y ausencia en el contrato físico.
from copy import deepcopy

import pytest

from arquitectura_ingecad import escalera_tools, escaleras, levels, slabs
from tests.escenario_auditoria4 import Sesion


def edificio(sesion):
    catalogo = levels.load(sesion.d)
    baja = catalogo['active']
    catalogo['levels'].append({'id': 'alta', 'name': 'Primera', 'elevation': 3.0})
    sesion.h.execute(levels.StoreCatalog(catalogo))
    crear = slabs.create([(-1, -1), (7, -1), (7, 5), (-1, 5)],
                         [[(2, 1), (3, 1), (3, 2), (2, 2)]], top=3.0,
                         level_id='alta', level='Primera', slab_kind='balcon')
    sesion.h.execute(crear)
    escalera = escaleras.registro((0, 0), 0, {'rise': 3.0, 'risers': 18, 'slab_hole': 'no'})
    escalera.update(level_id=baja, level='Planta baja', position=[0.0, 0.0])
    cambio = escalera_tools.CrearEscalera(escalera)
    sesion.h.execute(cambio)
    return baja, crear.entity


def proyecciones():
    from arquitectura_ingecad import proyecciones
    return proyecciones


def test_vuelo_y_hueco_encima_y_llegada_de_escalera_debajo():
    p = proyecciones()
    with Sesion() as s:
        baja, _forjado = edificio(s)
        calculo = p.calcular(s.d.doc, baja)
        assert {'forjado', 'hueco'} <= {t['papel'] for t in calculo['trazos']}
        assert not any(t['papel'] == 'escalera' for t in calculo['trazos'])
        arriba = p.calcular(s.d.doc, 'alta')
        assert any(t['papel'] == 'escalera' and t['lado'] == 'abajo' for t in arriba['trazos'])
        assert not any(t['papel'] == 'forjado' for t in arriba['trazos'])


def test_actualizar_es_obsoleto_deshacible_y_no_cambia_el_contrato():
    from datetime import datetime
    from arquitectura_ingecad import ifc_directo
    p = proyecciones()
    with Sesion() as s:
        baja, forjado = edificio(s)
        contrato = deepcopy(s.contrato())
        fecha = datetime(2026, 12, 23, 12, 0)
        ifc_antes = ifc_directo.texto(contrato, fecha=fecha)
        p.aplicar(s.ctx, baja)
        ancla, registro = p.conjuntos(s.d.doc)[0]
        identidad = registro['id']
        assert p.estado(s.d.doc, registro) == 'al día'
        assert s.contrato() == contrato
        assert ifc_directo.texto(s.contrato(), fecha=fecha) == ifc_antes
        originales = {e.dxf.handle for e in p.entidades(s.d.doc, identidad)}
        nuevos = slabs.read(forjado)
        nuevos['outer'] = [[x + (1 if x > 0 else 0), y] for x, y in nuevos['outer']]
        s.h.execute(slabs.EditSlab(forjado, nuevos))
        assert p.estado(s.d.doc, registro) == 'obsoleta'
        p.aplicar(s.ctx, baja)
        nuevo = p.conjuntos(s.d.doc)[0][1]
        assert nuevo['id'] == identidad
        assert p.estado(s.d.doc, nuevo) == 'al día'
        finales = {e.dxf.handle for e in p.entidades(s.d.doc, identidad)}
        assert finales.isdisjoint(originales)
        s.h.undo()
        assert {e.dxf.handle for e in p.entidades(s.d.doc, identidad)} == originales
        s.h.redo()
        assert {e.dxf.handle for e in p.entidades(s.d.doc, identidad)} == finales
        assert all(not s.d.doc.layers.get(e.dxf.layer).dxf.plot for e in p.entidades(s.d.doc, identidad))


def test_las_notas_y_la_impresion_elegida_no_se_sobrescriben():
    p = proyecciones()
    with Sesion() as s:
        baja, _forjado = edificio(s)
        p.aplicar(s.ctx, baja, imprimible=True)
        ancla, registro = p.conjuntos(s.d.doc)[0]
        nota = s.d.doc.modelspace().add_text('Nota manual', dxfattribs={'insert': (5, 5)})
        p.aplicar(s.ctx, baja)
        assert nota in s.d.doc.modelspace()
        assert p.conjuntos(s.d.doc)[0][1]['imprimible'] is True
        assert all(s.d.doc.layers.get(e.dxf.layer).dxf.plot for e in p.entidades(s.d.doc, registro['id']))


def test_nivel_inexistente_no_deja_entidades_ni_historial():
    p = proyecciones()
    with Sesion() as s:
        antes = s.foto()
        with pytest.raises(ValueError, match='nivel'):
            p.aplicar(s.ctx, 'inexistente')
        assert s.foto() == antes


def test_un_alero_con_vuelo_procede_de_la_cubierta_resuelta():
    from arquitectura_ingecad import cubiertas, cubiertas_cad
    p = proyecciones()
    with Sesion() as s:
        baja, _forjado = edificio(s)
        fuente = cubiertas.crear_fuente([(0, 0), (6, 0), (6, 4), (0, 4)],
                                       nivel_id=baja, desfase=2.8, vuelo=0.5)
        s.h.execute(cubiertas_cad.crear(fuente))
        aleros = [t for t in p.calcular(s.d.doc, baja)['trazos'] if t['papel'] == 'alero']
        assert aleros
        assert min(pt[0] for t in aleros for pt in t['puntos']) == pytest.approx(-0.5)


def test_forjado_de_la_planta_superior_con_desfase_real():
    p = proyecciones()
    with Sesion() as s:
        baja, forjado = edificio(s)
        registro = slabs.read(forjado)
        registro['base'] -= 0.10
        s.h.execute(slabs.EditSlab(forjado, registro))
        assert any(t['papel'] == 'forjado' for t in p.calcular(s.d.doc, baja)['trazos'])
