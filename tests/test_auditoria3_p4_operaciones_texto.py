# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los errores operativos terminan la orden y los campos inválidos se corrigen solos.
from copy import deepcopy

import pytest
from tools.base import Tool

from tests import test_r37_ordenes as casos
from tests.escenarios_r27 import modulo
from tests.test_r34_estructura_fichas import responder
from tests.test_wall_tools import Session

plugin = casos.plugin


@pytest.mark.parametrize('clase_error', [OSError, RuntimeError, ValueError])
def test_error_operativo_no_reabre_la_ficha(plugin, clase_error):
    sesion = Session(plugin)
    campos = modulo(plugin, 'linea_campos')

    class Orden(campos.PreguntasTexto, Tool):
        name = '-ENSAYO'

    herramienta = Orden(sesion.tool('MURO').ctx)

    def fallar(_valores):
        raise clase_error('fallo operativo de ensayo')

    herramienta.preguntar([campos.Campo('nombre', 'Nombre')], {'nombre': 'Ejemplo'}, fallar)
    herramienta.on_enter()
    assert herramienta._campos_texto is None
    assert sesion.out[-1] == '<fin>'
    assert sum('fallo operativo' in texto for texto in sesion.out) == 1
    assert sesion.history.depth == 0


def test_csv_no_escribible_se_informa_una_vez_y_finaliza(plugin, monkeypatch, tmp_path):
    sesion, techo = casos.preparado(plugin)
    escritor = modulo(plugin, 'cubiertas_estructura_cad')

    def fallar(*_args, **_kwargs):
        raise PermissionError('CSV no escribible')

    monkeypatch.setattr(escritor, 'escribir_csv', fallar)
    antes = deepcopy(sesion.meta(techo))
    profundidad = sesion.history.depth
    herramienta = sesion.tool('-ESTRUCTURAVERIFICAR')
    herramienta.on_selection([techo])
    responder(herramienta, {'action': 'CSV', 'path': str(tmp_path / 'salida.csv')})
    assert herramienta._campos_texto is None
    assert sesion.out[-1] == '<fin>'
    assert sum('CSV no escribible' in texto for texto in sesion.out) == 1
    assert sesion.meta(techo) == antes
    assert sesion.history.depth == profundidad


def test_cubierta_modificada_invalida_preguntas_y_no_repite_el_bucle(plugin):
    sesion, techo = casos.preparado(plugin)
    cad = modulo(plugin, 'cubiertas_cad')
    herramienta = sesion.tool('-ESTRUCTURAVERIFICAR')
    herramienta.on_selection([techo])
    modelo = cad.leer(techo)
    modelo['structure']['verification']['snow'] = 1.5
    modulo(plugin, 'transactions').apply_architectural_change(
        sesion.tool('MURO').ctx, cad.editar(techo, modelo), kind='roof'
    )
    profundidad = sesion.history.depth
    modelo = cad.leer(techo)
    responder(herramienta)
    assert herramienta._campos_texto is None
    assert sesion.out[-1] == '<fin>'
    assert sum('invalidada' in texto for texto in sesion.out) == 1
    assert cad.leer(techo) == modelo
    assert sesion.history.depth == profundidad


def test_csv_extension_erronea_solo_repite_ruta(plugin, tmp_path):
    sesion, techo = casos.preparado(plugin)
    herramienta = sesion.tool('-ESTRUCTURAVERIFICAR')
    herramienta.on_selection([techo])
    herramienta.on_option('CSV')
    assert herramienta._campos_texto[herramienta._indice_texto].clave == 'path'
    herramienta.on_option(str(tmp_path / 'salida.txt'))
    assert herramienta._campos_texto[herramienta._indice_texto].clave == 'path'
    herramienta.on_option(str(tmp_path / 'salida.csv'))
    assert herramienta._campos_texto is None
    assert (tmp_path / 'salida.csv').is_file()


def test_validacion_de_campo_no_conserva_mutaciones_del_intento_rechazado(plugin):
    sesion = Session(plugin)
    campos = modulo(plugin, 'linea_campos')

    class Orden(campos.PreguntasTexto, Tool):
        name = '-ENSAYO'

    herramienta = Orden(sesion.tool('MURO').ctx)
    aceptados = []

    def cambiar(_clave, valor, valores):
        valores['derivado'] = valor * 2
        if valor > 5:
            raise campos.ErrorValidacionCampo('Máximo de ensayo: 5')

    herramienta.preguntar(
        [campos.Campo('ancho', 'Ancho', 'numero')],
        {'ancho': 1.0, 'derivado': 2.0}, aceptados.append, cambiar,
    )
    herramienta.on_option('8')
    assert herramienta._valores_texto == {'ancho': 1.0, 'derivado': 2.0}
    herramienta.on_option('3')
    assert aceptados == [{'ancho': 3.0, 'derivado': 6.0}]


@pytest.mark.parametrize('clase_error', [OSError, RuntimeError])
def test_error_al_preparar_opciones_no_escapa_ni_repite_pregunta(plugin, clase_error):
    sesion = Session(plugin)
    campos = modulo(plugin, 'linea_campos')

    class Orden(campos.PreguntasTexto, Tool):
        name = '-ENSAYO'

    def fallar(_valores):
        raise clase_error('No se puede consultar el catálogo')

    herramienta = Orden(sesion.tool('MURO').ctx)
    herramienta.preguntar(
        [campos.Campo('tipo', 'Tipo', 'opcion', opciones=fallar)],
        {'tipo': 'ejemplo'}, lambda _valores: pytest.fail('No debe aceptar'),
    )
    assert herramienta._campos_texto is None
    assert sesion.out[-1] == '<fin>'
    assert sum('No se puede consultar' in texto for texto in sesion.out) == 1


def test_operacion_fallida_revierte_solo_sus_cambios_y_conserva_historial_previo(plugin):
    from core.commands import Command

    sesion = Session(plugin)
    contexto = sesion.tool('MURO').ctx
    campos = modulo(plugin, 'linea_campos')
    arquitectura = modulo(plugin, 'architectural_v10')
    transacciones = modulo(plugin, 'transactions')
    transacciones.apply_architectural_change(
        contexto, arquitectura.create_wall((0, 0), (4, 0), 0.3, 2.7)
    )
    huella = modulo(plugin, 'conversion_plan').fingerprint
    antes = huella(sesion.document.doc)
    profundidad = sesion.history.depth

    class Fallo(Command):
        def do(self, _documento):
            raise RuntimeError('Fallo al regenerar ensayo')

    class Orden(campos.PreguntasTexto, Tool):
        name = '-ENSAYO'

    def ejecutar(_valores):
        cambio = arquitectura.create_wall((0, 3), (4, 3), 0.3, 2.7)
        contexto.execute(transacciones.SafeArchitecturalCommand('Ensayo', [cambio, Fallo()]))

    herramienta = Orden(contexto)
    herramienta.preguntar([campos.Campo('nombre', 'Nombre')], {'nombre': 'Ejemplo'}, ejecutar)
    herramienta.on_enter()
    assert herramienta._campos_texto is None
    assert sesion.out[-1] == '<fin>'
    assert huella(sesion.document.doc) == antes
    assert sesion.history.depth == profundidad
    sesion.history.undo()
    assert not sesion.walls()


def test_validacion_final_con_ultimo_campo_oculto_no_entra_en_bucle(plugin):
    sesion = Session(plugin)
    campos = modulo(plugin, 'linea_campos')

    class Orden(campos.PreguntasTexto, Tool):
        name = '-ENSAYO'

    aceptados = []

    def aceptar(valores):
        if valores['ancho'] > 5:
            raise campos.ErrorValidacionCampo('Corrija el ancho')
        aceptados.append(valores)

    herramienta = Orden(sesion.tool('MURO').ctx)
    herramienta.preguntar(
        [campos.Campo('ancho', 'Ancho', 'numero'),
         campos.Campo('oculto', 'No se ofrece', cuando=lambda _valores: False)],
        {'ancho': 1.0}, aceptar,
    )
    herramienta.on_option('8')
    assert herramienta._campos_texto is not None
    assert herramienta._campos_texto[herramienta._indice_texto].clave == 'ancho'
    assert sum('Corrija el ancho' in texto for texto in sesion.out) == 1
    herramienta.on_option('3')
    assert aceptados == [{'ancho': 3.0}]

def test_validacion_sin_campos_visibles_finaliza_una_sola_vez(plugin):
    sesion = Session(plugin)
    campos = modulo(plugin, 'linea_campos')

    class Orden(campos.PreguntasTexto, Tool):
        name = '-ENSAYO'

    llamadas = []

    def aceptar(_valores):
        llamadas.append(True)
        raise campos.ErrorValidacionCampo('No hay campos que corregir')

    herramienta = Orden(sesion.tool('MURO').ctx)
    herramienta.preguntar(
        [campos.Campo('oculto', 'Oculto', cuando=lambda _valores: False)], {}, aceptar,
    )
    assert llamadas == [True]
    assert herramienta._campos_texto is None
    assert sesion.out.count('<fin>') == 1
    assert sum('No hay campos que corregir' in texto for texto in sesion.out) == 1
