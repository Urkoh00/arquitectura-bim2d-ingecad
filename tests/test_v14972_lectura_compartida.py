# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los tres cálculos de lectura comparten un barrido y liberan el índice incluso si fallan.
import pytest

from arquitectura_ingecad import calculos_orden, indice_orden
from scripts.medir_rendimiento import ContarBarridos, FECHA, foto_entidades
from tests.escenario_grande import crear_edificio


@pytest.mark.parametrize('nombre', ('cumplimiento', 'expediente', 'mediciones'))
@pytest.mark.parametrize('plantas', (1, pytest.param(6, marks=pytest.mark.lenta)))
def test_un_barrido_por_calculo_real_sin_modificar_el_dibujo(nombre, plantas):
    edificio = crear_edificio(plantas=plantas, regenerar=True)
    documento = edificio.documento
    dibujo = documento.doc
    antes = foto_entidades(dibujo)
    with ContarBarridos(dibujo) as contador:
        if nombre == 'cumplimiento':
            calculos_orden.evaluar_cumplimiento(documento)
        elif nombre == 'expediente':
            calculos_orden.construir_expediente(documento, ahora=FECHA)
        else:
            calculos_orden.medir(dibujo)
    assert contador.barridos == 1, contador.resumen()
    assert foto_entidades(dibujo) == antes
    assert indice_orden.actual(dibujo) is None


def test_fallo_del_motor_no_retiene_el_indice(monkeypatch):
    from arquitectura_ingecad import cumplimiento

    edificio = crear_edificio(plantas=1)

    def fallar(documento):
        assert indice_orden.actual(documento.doc) is not None
        raise ValueError('Fallo de cálculo de prueba')

    monkeypatch.setattr(cumplimiento, 'evaluar', fallar)
    with pytest.raises(ValueError, match='Fallo de cálculo de prueba'):
        calculos_orden.evaluar_cumplimiento(edificio.documento)
    assert indice_orden.actual(edificio.documento.doc) is None
