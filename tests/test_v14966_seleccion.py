# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: selección por atributos con espesor tolerante y fases heredadas, sin modificar el dibujo.
from copy import deepcopy
from types import SimpleNamespace

import pytest

from arquitectura_ingecad import architectural_v10 as A
from tests.escenario_auditoria4 import Sesion


def modulo():
    from arquitectura_ingecad import seleccionar_arq
    return seleccionar_arq


def test_fachadas_por_tipo_espesor_nivel_y_fase_con_tolerancia():
    elegir = modulo()
    with Sesion() as s:
        muro = s.muro((0, 0), (5, 0), espesor=0.3, type_name='Fachada ensayo', fase='existente')
        s.muro((0, 3), (5, 3), espesor=0.1, wall_category='tabique')
        antes = s.foto()
        nivel = s.datos('wall')[0]['level_id']
        encontrados = elegir.buscar(s.d.doc, {'clase': 'wall', 'tipo': 'Fachada ensayo',
                                             'nivel': nivel, 'espesor': 0.3 + 0.5e-7,
                                             'categoria': 'fachada', 'fase': 'existente'})
        assert encontrados == [muro]
        assert elegir.buscar(s.d.doc, {'espesor': 0.301}) == []
        assert s.foto() == antes


def test_carpinteria_por_tipo_y_fase_efectiva_del_muro():
    elegir = modulo()
    with Sesion() as s:
        muro = s.muro((0, 0), (5, 0), fase='demoler')
        cambio = A.create_opening(muro, 1, 1.2, 0.9, 1.2, kind='window', type_name='Ventana ensayo')
        s.aplicar(cambio, kind='opening')
        assert elegir.buscar(s.d.doc, {'clase': 'ventana', 'tipo': 'Ventana ensayo', 'fase': 'demoler'}) == [cambio.entity]
        assert elegir.buscar(s.d.doc, {'clase': 'puerta'}) == []


def test_orden_utiliza_la_seleccion_publica_y_no_el_historial():
    elegir = modulo()
    with Sesion() as s:
        muro = s.muro((0, 0), (5, 0))
        seleccion = []
        ctx = SimpleNamespace(document=s.d, select=lambda entidades: seleccion.extend(entidades) or len(entidades),
                              echo=s.avisos.append, execute=lambda _: pytest.fail('Seleccionar no debe editar'))
        antes = deepcopy(s.foto())
        elegir.texto(ctx, 'clase=muro', 'espesor=0,30')
        assert seleccion == [muro]
        assert s.foto() == antes


@pytest.mark.parametrize('filtro', ({'inventado': 1}, {'espesor': float('nan')}, {'clase': 'inexistente'}))
def test_filtros_invalidos_se_rechazan(filtro):
    elegir = modulo()
    with Sesion() as s:
        with pytest.raises(ValueError):
            elegir.buscar(s.d.doc, filtro)
