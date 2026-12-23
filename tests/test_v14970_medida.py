# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la medida distingue obtener modelspace de recorrerlo y no cuantiza las huellas.
import math

import ezdxf


def test_contar_un_recorrido_no_equivale_a_contar_las_llamadas_a_modelspace():
    from scripts.medir_rendimiento import ContarBarridos
    dibujo = ezdxf.new()
    dibujo.modelspace().add_line((0, 0), (1, 0))
    dibujo.modelspace().add_line((0, 1), (1, 1))
    with ContarBarridos(dibujo) as contador:
        espacio = dibujo.modelspace()
        assert len(list(espacio)) == 2
        dibujo.modelspace().add_point((2, 2))
        assert len(list(espacio)) == 3
    assert contador.llamadas == 2
    assert contador.barridos == 2
    assert contador.entidades_visitadas == 5
    assert contador.completos == 2
    assert len(list(dibujo.modelspace())) == 3
    assert contador.barridos == 2


def test_un_barrido_interrumpido_tambien_se_cuenta():
    from scripts.medir_rendimiento import ContarBarridos
    dibujo = ezdxf.new()
    for indice in range(3):
        dibujo.modelspace().add_point((indice, 0))
    with ContarBarridos(dibujo) as contador:
        assert any(e.dxftype() == 'POINT' for e in dibujo.modelspace())
    assert contador.barridos == 1
    assert contador.completos == 0
    assert contador.entidades_visitadas == 1


def test_la_huella_distingue_floats_adyacentes_sin_round():
    from scripts.medir_rendimiento import huella
    assert huella([1.0]) != huella([math.nextafter(1.0, math.inf)])
