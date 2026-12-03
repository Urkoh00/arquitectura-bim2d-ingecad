# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: definición, ficha y ayuda comparten las cuatro esquinas de suelo y el anclaje posterior.
from types import SimpleNamespace

from tests import test_fichas as fichas
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin
qt = fichas.qt


def test_catalogo_sin_anclaje_explicito_conserva_el_predeterminado_de_la_definicion(plugin):
    catalogo = modulo(plugin, 'muebles_catalogo')
    for tipo in catalogo.tipos():
        datos = catalogo.definicion(tipo)
        datos.pop('punto_insercion')
        assert catalogo.validar(datos)['punto_insercion'] == 'superior_izquierda', tipo


def test_ficha_sin_anclaje_explicito_coincide_con_el_validador(plugin, qt, monkeypatch):
    from PySide6.QtGui import QIcon

    monkeypatch.setattr(modulo(plugin, 'muebles_miniaturas'), 'icono_cacheado', lambda *_args: QIcon())
    catalogo = modulo(plugin, 'muebles_catalogo')
    datos = catalogo.definicion('sofa_2')
    datos.pop('punto_insercion')
    sesion = Session(plugin)
    dialogo, leer = modulo(plugin, 'muebles_ficha').formulario(sesion.tool('MURO').ctx, datos)
    try:
        assert dialogo._arq['anclaje'].count() == 4
        assert leer()['punto_insercion'] == catalogo.validar(datos)['punto_insercion']
    finally:
        dialogo.reject()


def test_ayuda_anuncia_el_catalogo_y_las_cuatro_esquinas_reales(plugin):
    lineas = []
    contexto = SimpleNamespace(sin_dialogos=True, services=None, echo=lineas.append)
    modulo(plugin, 'ayuda').mostrar_ayuda(contexto, plugin.version)
    texto = ' '.join(lineas).casefold()
    assert 'cuatro esquinas' in texto or '4 esquinas' in texto
    assert 'posterior izquierda' in texto
    assert 'nueve anclajes' not in texto
    cantidad = len(modulo(plugin, 'muebles_catalogo').tipos())
    assert f'{cantidad} piezas' in texto
