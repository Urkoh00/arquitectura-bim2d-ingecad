# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las fronteras de las herramientas informan de fallos sin repetirlos en cada pulso.
from types import MethodType, SimpleNamespace

import pytest

from tests.test_ingecad_integration import plugin
from tests.test_usabilidad6_interfaz import caso


def test_error_de_cotas_se_informa_una_vez_por_revision(caso, monkeypatch):
    sesion, contexto, muro, puerta, interfaz, controlador = caso
    llamadas = []

    def fallo(*args):
        llamadas.append(True)
        raise RuntimeError('No se puede proyectar')

    monkeypatch.setattr(controlador, 'colocar', fallo)
    contexto.host.viewport.view.world_to_screen = lambda x, y: (300 + 110*x, 600 - 110*y)
    for _ in range(10):
        controlador.refrescar()
    assert len(llamadas) == 1
    assert sum('No se puede proyectar' in aviso for aviso in sesion.out) == 1
    contexto.select([])
    controlador.refrescar()
    contexto.select([puerta])
    controlador.refrescar()
    assert len(llamadas) == 2


def test_clic_de_mueble_con_error_de_archivo_no_abandona_la_orden(plugin):
    from arquitectura_ingecad.muebles_tools import BloqueTool

    avisos = []

    def fallo(*args):
        raise OSError('Archivo no disponible')

    contexto = SimpleNamespace(echo=avisos.append)
    herramienta = SimpleNamespace(terminada=False, elegido=True, pendiente=False,
        valores={}, por_cara=False, guia_pared=None, _colocacion=fallo,
        _pregunta=lambda: avisos.append('reintentar'), ctx=contexto, name='BLOQUE')
    BloqueTool.on_point(herramienta, (0, 0))
    assert avisos == ['Archivo no disponible', 'reintentar']


def test_clic_solar_informa_del_error_del_selector(plugin):
    from arquitectura_ingecad.utilidades_tools import SolarTool

    avisos = []

    def fallo(*args):
        raise RuntimeError('Selector no disponible')

    contexto = SimpleNamespace(echo=avisos.append, services=SimpleNamespace(pick_entity=fallo))
    herramienta = SimpleNamespace(fase='base', ctx=contexto, name='SOLAR',
                                   _prompt=lambda: avisos.append('reintentar'))
    herramienta._punto = MethodType(SolarTool._punto, herramienta)
    SolarTool.on_point(herramienta, (0, 0))
    assert avisos == ['SOLAR: Selector no disponible', 'reintentar']


def test_seleccion_de_cubierta_informa_y_termina_ante_error_del_anfitrion(plugin):
    from arquitectura_ingecad.cubiertas_tools import CubiertaTool

    avisos = []

    def fallo(*args):
        raise RuntimeError('Fuente no disponible')

    contexto = SimpleNamespace(document=SimpleNamespace(doc=None), echo=avisos.append,
                               finish=lambda: avisos.append('fin'))
    herramienta = SimpleNamespace(_preparar_fuente=fallo, ctx=contexto, name='CUBIERTAARQ')
    CubiertaTool.on_selection(herramienta, [])
    assert avisos == ['CUBIERTAARQ: Fuente no disponible', 'fin']
