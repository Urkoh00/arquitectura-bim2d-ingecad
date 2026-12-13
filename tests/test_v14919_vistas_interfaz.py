# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha, paleta y texto editan la misma vista con sus validaciones y sin ventanas indebidas.
from copy import deepcopy

import pytest
from PySide6.QtWidgets import QDialogButtonBox

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin
from tests.test_r29b_fichas_perfil import qapp
from tests.test_v14919_guias import escenario
from tests.test_vistas_arq import _anclas, _detalles
from tests.test_usabilidad4_alzado_cara import caso, propuesta


@pytest.mark.parametrize('perfil', ['planos', 'bim', 'termico'])
def test_ficha_edita_nombre_profundidad_y_rechaza_medida_sin_cerrar(plugin, qapp, monkeypatch, perfil):
    monkeypatch.setenv('ARQ_PERFIL', perfil)
    sesion, contexto, ancla, datos = escenario(plugin)
    ficha = modulo(plugin, 'vistas_ficha')
    cuadro, leer = ficha.formulario(contexto, ancla)
    assert leer() == {'accion': 'conservar'}
    cuadro._arq['profundidad'].setText('-1')
    botones = cuadro.findChild(QDialogButtonBox)
    botones.accepted.emit()
    assert cuadro.result() != 1 and 'positiva' in cuadro._arq['error'].text()
    cuadro._arq['profundidad'].setText('1,6 m')
    cuadro._arq['nombre'].setText('Patio')
    valores = leer()
    assert valores['accion'] == 'editar'
    ficha.aplicar(contexto, ancla, valores)
    assert sesion.meta(ancla)['profundidad'] == pytest.approx(1.6)
    assert sesion.meta(ancla)['nombre'] == 'Patio'
    assert sesion.meta(ancla)['id'] == datos['id']
    cuadro.close()
    cuadro.deleteLater()


def test_por_cara_conserva_vinculos_y_pasar_a_linea_es_expreso(plugin, qapp):
    sesion, muro, spec = caso(plugin)
    contexto = sesion.tool('ALZADOARQ').ctx
    datos = propuesta(sesion, spec)
    datos.update(tipo='alzado', nombre='Interior', insert=[10, 0])
    modulo(plugin, 'vistas_arq').generar(contexto, datos)
    ancla, anteriores = _anclas(sesion)[0]
    ficha = modulo(plugin, 'vistas_ficha')
    cuadro, leer = ficha.formulario(contexto, ancla)
    assert not cuadro._arq['p_x'].isEnabled()
    cuadro._arq['distancia'].setText('1.2')
    ficha.aplicar(contexto, ancla, leer())
    assert sesion.meta(ancla)['guia_cara']['wall_id'] == sesion.meta(muro)['id']
    assert sesion.meta(ancla)['guia_cara']['distancia'] == pytest.approx(1.2)
    cuadro.close()
    cuadro, leer = ficha.formulario(contexto, ancla)
    cuadro._arq['modo'].setCurrentIndex(cuadro._arq['modo'].findData('linea'))
    assert cuadro._arq['p_x'].isEnabled()
    cuadro._arq['profundidad'].setText('Todo')
    ficha.aplicar(contexto, ancla, leer())
    assert 'guia_cara' not in sesion.meta(ancla)
    assert sesion.meta(ancla)['profundidad'] is None
    sesion.history.undo()
    assert sesion.meta(ancla)['guia_cara']['wall_id'] == anteriores['guia_cara']['wall_id']
    cuadro.close()
    cuadro.deleteLater()


def test_paleta_edita_y_comparte_rechazo_con_la_ficha(plugin):
    sesion, contexto, ancla, datos = escenario(plugin)
    guia = _detalles(sesion, datos['id'], 'guia')[0]
    grupos = modulo(plugin, 'paleta_arq').secciones(contexto, [guia])
    filas = {fila.label: fila for _titulo, lista in grupos for fila in lista}
    assert filas['Profundidad visible (m o Todo)'].apply('1.6')
    assert sesion.meta(ancla)['profundidad'] == pytest.approx(1.6)
    antes = deepcopy(sesion.meta(ancla))
    assert not filas['Profundidad visible (m o Todo)'].apply('-1')
    assert sesion.meta(ancla) == antes
    assert filas['Mirada respecto a la línea'].apply(-1)
    assert sesion.meta(ancla)['id'] == datos['id']


def test_texto_edita_profundidad_sin_ventana_y_mantiene_la_pregunta_invalida(plugin, monkeypatch):
    sesion, _contexto, ancla, datos = escenario(plugin)
    guia = _detalles(sesion, datos['id'], 'guia')[0]
    monkeypatch.setattr(sesion.services, 'pick_entity', lambda _p: guia)
    ficha = modulo(plugin, 'vistas_ficha')

    def prohibido(*_args, **_kwargs):
        raise AssertionError('La orden con guion no abre fichas')

    monkeypatch.setattr(ficha, 'formulario', prohibido)
    herramienta = sesion.tool('-PROPIEDADESARQ')
    herramienta.on_point((0, 0))
    herramienta.on_option('Editar vista')
    # Nombre, coordenadas y mirada conservan sus valores actuales.
    while herramienta._campos_texto[herramienta._indice_texto].clave != 'profundidad':
        herramienta.on_enter()
    herramienta.on_option('-1')
    assert herramienta._campos_texto is not None
    assert sesion.meta(ancla)['profundidad'] == 2
    herramienta.on_option('160 cm')
    assert sesion.meta(ancla)['profundidad'] == pytest.approx(1.6)
    assert sesion.meta(ancla)['id'] == datos['id']
