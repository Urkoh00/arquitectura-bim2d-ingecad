# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba el único barrido, la vida por orden y la fidelidad del índice de lectura.
import gc
import weakref

import ezdxf
import pytest

from arquitectura_ingecad import indice_orden as I
from arquitectura_ingecad.architectural import _xdata
from scripts.medir_rendimiento import ContarBarridos


def test_un_barrido_comparte_entidades_tipo_nivel_y_frentes():
    dibujo = ezdxf.new()
    muro = dibujo.modelspace().add_line((0, 0), (1, 0))
    frente = dibujo.modelspace().add_line((0, 1), (1, 1))
    # La consulta histórica de armarios no exige kind=opening.
    _xdata(dibujo.modelspace(), muro, {'kind': 'wall', 'level_id': 'P1'})
    _xdata(dibujo.modelspace(), frente, {'kind': 'auxiliar', 'cabinet_mode': 'tabique'})
    with ContarBarridos(dibujo) as cuenta:
        with I.lectura(dibujo) as indice:
            assert I.entidades(dibujo) == (muro, frente)
            assert indice.por_clase['wall'] == (muro,)
            assert indice.por_nivel['P1'] == (muro,)
            assert indice.frentes == ({'kind': 'auxiliar', 'cabinet_mode': 'tabique'},)
            with I.lectura(dibujo) as anidado:
                assert anidado is indice
    assert cuenta.barridos == 1
    assert I.actual(dibujo) is None


def test_indice_no_sobrevive_ni_oculta_cambios_entre_ordenes():
    dibujo = ezdxf.new()
    with I.lectura(dibujo) as indice:
        referencia = weakref.ref(indice)
        assert I.entidades(dibujo) == ()
    del indice
    gc.collect()
    assert referencia() is None
    linea = dibujo.modelspace().add_line((0, 0), (1, 0))
    with I.lectura(dibujo):
        assert I.entidades(dibujo) == (linea,)


def test_excepcion_y_dibujos_anidados_restauran_el_contexto():
    primero, segundo = ezdxf.new(), ezdxf.new()
    with I.lectura(primero) as indice:
        with pytest.raises(AssertionError):
            with I.lectura(segundo):
                assert I.actual(primero) is None
                raise AssertionError('fallo de programación visible')
        assert I.actual(primero) is indice
    assert I.actual(primero) is None


def test_frentes_no_recorren_el_dibujo_por_cada_recinto():
    from arquitectura_ingecad.cabinets import red_recintos

    dibujo = ezdxf.new()
    resultado = object()
    with ContarBarridos(dibujo) as cuenta:
        with I.lectura(dibujo):
            for _ in range(20):
                assert red_recintos(resultado, dibujo) is resultado
    assert cuenta.barridos == 1


def test_decorador_conserva_el_primer_argumento_por_nombre():
    dibujo = ezdxf.new()

    @I.con_indice
    def calcular(drawing, *, dato):
        assert I.actual(drawing) is not None
        return dato

    assert calcular(drawing=dibujo, dato='sin sustituir el documento') == 'sin sustituir el documento'


def test_frente_real_conserva_el_recorte_geometrico_con_indice():
    from arquitectura_ingecad.cabinets import red_recintos
    from arquitectura_ingecad.geom.bands import solve_records
    from scripts.medir_rendimiento import huella

    dibujo = ezdxf.new()
    muro = {'a': [0, 0], 'b': [8, 0], 'thickness': 0.3,
            'reference': 'eje', 'height': 3.0, 'base': 0.0}
    red = solve_records([('muro', muro)], [])
    frente = {'kind': 'opening', 'wall_id': 'muro', 'offset': 1.0, 'width': 1.0,
              'cabinet_mode': 'tabique', 'niche_depth': 0.3, 'side': 1,
              'height': 2.4, 'sill': 0.0, 'type': 'armario'}
    portador = dibujo.modelspace().add_line((1, 0), (2, 0))
    _xdata(dibujo.modelspace(), portador, frente)
    anterior = red_recintos(red, dibujo)
    assert anterior.walls['muro']['area'] < red.walls['muro']['area']
    with ContarBarridos(dibujo) as cuenta:
        with I.lectura(dibujo):
            for _ in range(3):
                assert huella(red_recintos(red, dibujo).walls) == huella(anterior.walls)
    assert cuenta.barridos == 1
