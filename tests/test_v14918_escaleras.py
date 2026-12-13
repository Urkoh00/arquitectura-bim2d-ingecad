# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha, validación e identidad de escaleras comparten el mismo modelo.
import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def test_edicion_conserva_identidad_y_marco_con_deshacer(plugin):
    sesion = Session(plugin)
    herramientas = modulo(plugin, 'escalera_tools')
    orden = herramientas.insertar(sesion.tool('MURO').ctx, (3, 5), 30, {'stair_type': 'u'})
    entidad = orden.entity
    ident = sesion.meta(entidad)['id']
    antes = dict(entidad.dxf.all_existing_dxf_attribs())
    edicion = modulo(plugin, 'escaleras_edicion').EditarEscalera(entidad, {'width': 1.2, 'going': .3})
    sesion.history.execute(edicion)
    assert sesion.meta(entidad)['id'] == ident
    assert sesion.meta(entidad)['width'] == 1.2
    assert entidad.dxf.handle == antes['handle']
    sesion.history.undo()
    assert dict(entidad.dxf.all_existing_dxf_attribs()) == antes
    sesion.history.redo()
    assert sesion.meta(entidad)['id'] == ident
    assert sesion.meta(entidad)['width'] == 1.2


def test_ficha_lee_tres_formas_y_no_modifica_entrada(plugin, monkeypatch):
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    sesion = Session(plugin)
    modulo(plugin, 'escalera_tools')
    ficha_modulo = modulo(plugin, 'escaleras_ficha')
    modelo = modulo(plugin, 'escaleras')
    original = modelo.normalizar({'stair_type': 'recta'})
    ficha, leer = ficha_modulo.formulario(sesion.tool('MURO').ctx, original)
    for tipo in ['recta', 'l', 'u']:
        control = ficha._arq['stair_type']
        control.setCurrentIndex(control.findData(tipo))
        ficha._arq['width'].setValue(1.2)
        assert leer()['stair_type'] == tipo
        assert leer()['width'] == 1.2
    assert original['width'] == 1.0 and original['stair_type'] == 'recta'
    ficha.reject()
    ficha.close()
    app.processEvents()


def test_variante_guion_no_abre_ficha(plugin, monkeypatch):
    sesion = Session(plugin)
    ficha = modulo(plugin, 'escaleras_ficha')
    monkeypatch.setattr(ficha, 'formulario', lambda *_: pytest.fail('Abrió una ficha'))
    herramienta = sesion.tool('-ESCALERAARQ')
    herramienta.ctx.ask_text = lambda *_a, **_k: pytest.fail('Abrió entrada modal')
    herramienta.ctx.ask_choice = lambda *_a, **_k: pytest.fail('Abrió selector modal')
    assert herramienta.on_option('Anchura')
    assert herramienta.on_option('1,2')
    assert herramienta.on_option('Tipo')
    assert herramienta.on_option('u')
    assert herramienta.values['width'] == 1.2
    assert herramienta.values['stair_type'] == 'u'
    herramienta.on_point((0, 0))
    herramienta.on_point((5, 0))
    assert any(sesion.meta(e).get('kind') == 'stair' for e in sesion.document.doc.modelspace()
               if sesion.meta(e))


def test_edicion_tras_transformacion_conserva_geometria(plugin):
    from ezdxf.math import Matrix44
    sesion = Session(plugin)
    modelo = modulo(plugin, 'escaleras')
    orden = modulo(plugin, 'escalera_tools').insertar(sesion.tool('MURO').ctx, (1, 2), 0,
                                                    {'stair_type': 'l'})
    entidad = orden.entity
    entidad.transform(Matrix44.chain(Matrix44.scale(-1, 1, 1), Matrix44.translate(7, 3, 0)))
    antes = modelo.elementos(sesion.document.doc)[0]
    cambio = modulo(plugin, 'escaleras_edicion').EditarEscalera(entidad, {'name': 'Escalera revisada'})
    sesion.history.execute(cambio)
    despues = modelo.elementos(sesion.document.doc)[0]
    assert despues['id'] == antes['id']
    assert despues['volume'] == pytest.approx(antes['volume'])
    puntos_antes = sorted(tuple(p) for c in antes['faces'] for p in c['outer'])
    puntos_despues = sorted(tuple(p) for c in despues['faces'] for p in c['outer'])
    for a, b in zip(puntos_antes, puntos_despues):
        assert a == pytest.approx(b, abs=1e-8)
    assert len(puntos_antes) == len(puntos_despues)
    sesion.history.undo()
    assert modelo.elementos(sesion.document.doc)[0]['name'] == antes['name']
    sesion.history.redo()
    assert modelo.elementos(sesion.document.doc)[0]['name'] == 'Escalera revisada'


def test_edicion_rechaza_un_marco_inclinado_sin_modificarlo(plugin):
    sesion = Session(plugin)
    orden = modulo(plugin, 'escalera_tools').insertar(sesion.tool('MURO').ctx, (0, 0), 0, {})
    entidad = orden.entity
    entidad.dxf.extrusion = (0, 1, 1)
    antes = dict(entidad.dxf.all_existing_dxf_attribs())
    with pytest.raises(ValueError, match='horizontal'):
        modulo(plugin, 'escaleras_edicion').EditarEscalera(entidad, {'width': 1.2})
    assert dict(entidad.dxf.all_existing_dxf_attribs()) == antes
