# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las miniaturas incompletas muestran un aviso y la leyenda tiene acceso visual real.
import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo

SPEC = cargar_perfil()


@pytest.fixture
def qt():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.mark.parametrize('puntos', [[], [(0, 0)], [(1, 1), (1, 1)], [(float('nan'), 0)], [(0, float('inf'))]])
def test_miniatura_sin_geometria_valida_informa_sin_fallar(qt, monkeypatch, puntos):
    miniaturas = modulo('muebles_miniaturas')
    vistas = modulo('muebles_vistas')
    monkeypatch.setattr(vistas, 'proyectar', lambda *_: [{'points': puntos, 'closed': False}])
    datos = modulo('muebles_catalogo').definicion('sofa_2')
    imagen = miniaturas._pixmap(datos)
    assert not imagen.isNull()
    assert imagen.width() == imagen.height() == 112
    assert imagen._arq_aviso == 'Geometría no disponible'


def test_miniatura_sin_trazos_informa(qt, monkeypatch):
    monkeypatch.setattr(modulo('muebles_vistas'), 'proyectar', lambda *_: [])
    imagen = modulo('muebles_miniaturas')._pixmap(modulo('muebles_catalogo').definicion('sofa_2'))
    assert imagen._arq_aviso == 'Geometría no disponible'


@pytest.mark.parametrize('lado', [0, 24])
def test_lado_de_miniatura_insuficiente_se_rechaza(qt, lado):
    with pytest.raises(ValueError, match='24'):
        modulo('muebles_miniaturas')._pixmap(modulo('muebles_catalogo').definicion('sofa_2'), lado)
