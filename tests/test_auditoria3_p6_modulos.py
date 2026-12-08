# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la ficha y la línea usan las capacidades y límites del mismo catálogo.
import pytest

from arquitectura_ingecad.muebles_frentes import TIPOS
from tests import test_fichas as fichas
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin
qt = fichas.qt


@pytest.fixture
def ficha(plugin, qt, monkeypatch):
    from PySide6.QtGui import QIcon

    monkeypatch.setattr(modulo(plugin, 'muebles_miniaturas'), 'icono_cacheado', lambda *_args: QIcon())
    sesion = Session(plugin)
    dialogos = []

    def abrir(tipo):
        datos = modulo(plugin, 'muebles_catalogo').definicion(tipo)
        dialogo, leer = modulo(plugin, 'muebles_ficha').formulario(sesion.tool('MURO').ctx, datos)
        dialogos.append(dialogo)
        return dialogo, leer, sesion

    yield abrir
    for dialogo in dialogos:
        dialogo.reject()
        dialogo.deleteLater()
    qt.processEvents()


@pytest.mark.parametrize('tipo', sorted(TIPOS))
def test_todos_los_frentes_ofrecen_modulos_y_el_control_no_admite_mas_de_doce(plugin, ficha, tipo):
    dialogo, leer, _sesion = ficha(tipo)
    control = dialogo._arq['modulos']
    assert control.isEnabled(), tipo
    assert (control.minimum(), control.maximum()) == (1, 12)
    control.setValue(13)
    assert control.value() == 12
    assert leer()['modules'] == 12
    with pytest.raises(ValueError):
        modulo(plugin, 'muebles_catalogo').validar({**leer(), 'modules': 13})


@pytest.mark.parametrize('tipo,maximo', [('libreria', 24), ('estanteria', 24), ('mesa_ordenadores', 4), ('rack_bobinas', 4)])
def test_otros_muebles_conservan_su_capacidad_real(plugin, ficha, tipo, maximo):
    dialogo, leer, _sesion = ficha(tipo)
    control = dialogo._arq['modulos']
    assert control.isEnabled()
    assert control.maximum() == maximo
    control.setValue(maximo)
    assert leer()['modules'] == maximo
    with pytest.raises(ValueError):
        modulo(plugin, 'muebles_catalogo').validar({**leer(), 'modules': maximo + 1})


def test_cambiar_tipo_actualiza_capacidad_y_cantidad_predeterminada(plugin, ficha):
    dialogo, leer, _sesion = ficha('mesa_ordenadores')
    catalogo = modulo(plugin, 'muebles_catalogo')
    for tipo in ('armario_exento', 'aparador', 'estanteria', 'sofa_2', 'lavadora'):
        selector = dialogo._arq['tipo']
        selector.setCurrentIndex(selector.findData(tipo))
        control = dialogo._arq['modulos']
        datos = catalogo.definicion(tipo)
        assert control.isEnabled() == (tipo != 'sofa_2')
        if control.isEnabled():
            assert leer()['modules'] == catalogo.validar(datos).get('modules', catalogo.modulos_encimera(datos))
            assert control.maximum() == (24 if tipo == 'estanteria' else 12)


def test_ficha_y_linea_comparten_el_limite_y_las_piezas_del_armario(plugin, ficha):
    dialogo, leer, sesion = ficha('armario_exento')
    control = dialogo._arq['modulos']
    assert control.isEnabled()
    control.setValue(12)
    herramienta = sesion.tool('-BLOQUE')
    herramienta.on_option('tipo armario_exento')
    herramienta.on_option('modulos 12')
    catalogo = modulo(plugin, 'muebles_catalogo')
    assert catalogo.geometria(leer()) == catalogo.geometria(herramienta.valores)
    anteriores = dict(herramienta.valores)
    herramienta.on_option('modulos 13')
    assert herramienta.valores == anteriores


def test_linea_informa_cuando_la_pieza_no_tiene_modulos_editables(plugin):
    sesion = Session(plugin)
    herramienta = sesion.tool('-BLOQUE')
    herramienta.on_option('tipo sofa_2')
    anteriores = dict(herramienta.valores)
    herramienta.on_option('modulos 2')
    assert herramienta.valores == anteriores
    assert any('no admite módulos' in texto for texto in sesion.out)
