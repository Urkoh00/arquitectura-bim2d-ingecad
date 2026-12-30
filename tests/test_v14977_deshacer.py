# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el diario conserva la orden completa incluso cuando falla un Rehacer parcial.
from copy import deepcopy

import pytest

from tests.test_ingecad_integration import plugin
from tests.escenarios_r27 import modulo
from tests.test_r28_marcas_dibujo import modelo
from tests.test_vistas_arq import casa
from tests.verificacion_r27 import estado


def preparar(plugin, clase):
    if clase == 'memoria':
        sesion, memoria, _ = modelo(plugin)
        plano = modulo(plugin, 'memoria_plano')
        _, marcas = memoria.preparar(sesion.document.doc)
        marcas.do(sesion.document)
        return sesion, plano, plano.PlanoMemoria(
            plano.configuracion_inicial(sesion.document), (30, 30))
    sesion = casa(plugin)
    vistas = modulo(plugin, 'vistas_arq')
    datos = dict(tipo='seccion', nombre='A', p=(3, -2), q=(3, 6), lado=(4, 0),
                 profundidad=None, insert=(20, 0))
    return sesion, vistas, vistas.VistaArq(datos)


@pytest.mark.parametrize('clase', ['memoria', 'vista'])
@pytest.mark.parametrize('cuando', ['antes', 'durante', 'grupo'])
def test_rehacer_fallido_conserva_todo_el_diario(plugin, monkeypatch, clase, cuando):
    sesion, modulo_plano, orden = preparar(plugin, clase)
    antes = estado(plugin, sesion.document)
    orden.do(sesion.document)
    despues = estado(plugin, sesion.document)
    nuevos = tuple(orden.nuevos)
    bloques = deepcopy(getattr(orden, 'bloques', {}))
    orden.undo(sesion.document)
    assert estado(plugin, sesion.document) == antes
    enlazar = modulo_plano.reenlazar
    llamadas = []

    def fallo_enlace(espacio, entidad):
        llamadas.append(entidad)
        if len(llamadas) == (1 if cuando == 'antes' else 3):
            raise RuntimeError('Rehacer interrumpido')
        return enlazar(espacio, entidad)

    def fallo_grupo(*args):
        raise RuntimeError('Rehacer interrumpido')

    with monkeypatch.context() as parches:
        if cuando == 'grupo':
            parches.setattr(orden, '_grupo', fallo_grupo)
        else:
            parches.setattr(modulo_plano, 'reenlazar', fallo_enlace)
        with pytest.raises(RuntimeError, match='Rehacer interrumpido'):
            orden.do(sesion.document)
    assert estado(plugin, sesion.document) == antes
    assert tuple(orden.nuevos) == nuevos
    assert set(getattr(orden, 'bloques', {})) == set(bloques)
    orden.do(sesion.document)
    assert estado(plugin, sesion.document) == despues
    orden.undo(sesion.document)
    assert estado(plugin, sesion.document) == antes


@pytest.mark.parametrize('clase', ['memoria', 'vista'])
def test_transaccion_segura_do_undo_do(plugin, clase):
    sesion, _, orden = preparar(plugin, clase)
    transacciones = modulo(plugin, 'transactions')
    compuesta = transacciones.SafeArchitecturalCommand('Ensayo', [orden])
    antes = estado(plugin, sesion.document)
    compuesta.do(sesion.document)
    despues = estado(plugin, sesion.document)
    compuesta.undo(sesion.document)
    assert estado(plugin, sesion.document) == antes
    compuesta.do(sesion.document)
    assert estado(plugin, sesion.document) == despues


@pytest.mark.parametrize('rehacer', [False, True])
def test_candados_retirados_todos_aunque_un_undo_falle(plugin, monkeypatch, rehacer):
    from core.commands import Command

    vecinos = modulo(plugin, 'muros_vecinos')
    hechos = []
    retirados = []

    class Cambio(Command):
        def __init__(self, nombre, roto=False):
            self.name = nombre
            self.roto = roto

        def do(self, documento):
            hechos.append(self.name)

        def undo(self, documento):
            retirados.append(self.name)
            if self.roto:
                raise ValueError('Retirada fallida')

    class Fallo(Cambio):
        def do(self, documento):
            raise RuntimeError('Fallo original')

    pasos = [Cambio('primero'), Cambio('segundo', roto=True), Cambio('tercero'), Fallo('fallo')]
    orden = vecinos.SeguirCandados()
    if rehacer:
        orden.hechos = pasos
    else:
        monkeypatch.setattr(vecinos, 'pendientes', lambda dibujo: [(None, None)])
        monkeypatch.setattr(vecinos, 'comandos_traslado', lambda *args: pasos)
    with pytest.raises(RuntimeError) as error:
        orden.do(type('Documento', (), {'doc': None})())
    assert retirados == ['tercero', 'segundo', 'primero']
    assert 'Retirada fallida' in str(error.value)
    assert str(error.value.__cause__) == 'Fallo original'
