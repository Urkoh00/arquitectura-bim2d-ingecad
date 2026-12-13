# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: editar desde un alzado cambia la fuente y esa vista, con un único Deshacer y sin perder notas.
from copy import deepcopy

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin
from tests.test_v14921_origenes import escenario
from tests.test_vistas_arq import _detalles


def pieza(sesion, ancla, fuente):
    identidad = sesion.meta(fuente)['id']
    return next(e for e in _detalles(sesion, sesion.meta(ancla)['id'], 'visto')
                if sesion.meta(e).get('source_ids') == [identidad])


def test_paleta_edita_puerta_y_actualiza_solo_vista_editada_en_un_deshacer(plugin):
    sesion, contexto, ancla, puerta = escenario(plugin)
    vistas = modulo(plugin, 'vistas_arq')
    otros_datos = dict(sesion.meta(ancla), id='otra-vista', nombre='Otra', insert=[25, 0])
    otra = vistas.generar(contexto, otros_datos).ancla
    nota = sesion.document.doc.modelspace().add_text('Nota independiente')
    anterior = deepcopy(sesion.meta(puerta))
    vista_anterior = deepcopy(sesion.meta(ancla))
    grupos = modulo(plugin, 'paleta_arq').secciones(contexto, [pieza(sesion, ancla, puerta)])
    filas = {fila.label: fila for _titulo, lista in grupos for fila in lista}
    historial = sesion.history.depth
    assert filas['Altura (m)'].apply(2.2)
    assert sesion.meta(puerta)['height'] == 2.2 and sesion.meta(puerta)['id'] == anterior['id']
    assert sesion.history.depth == historial + 1 and nota.is_alive
    estado = modulo(plugin, 'vistas_estado').estado
    assert estado(sesion.document.doc, sesion.meta(ancla))['estado'] == 'al día'
    assert estado(sesion.document.doc, sesion.meta(otra))['estado'] == 'obsoleta'
    posterior = deepcopy(sesion.meta(puerta))
    sesion.history.undo()
    assert sesion.meta(puerta) == anterior and sesion.meta(ancla) == vista_anterior
    assert estado(sesion.document.doc, sesion.meta(otra))['estado'] == 'al día'
    assert nota.is_alive
    sesion.history.redo()
    assert sesion.meta(puerta) == posterior and nota.is_alive
    assert pieza(sesion, ancla, puerta)


def test_doble_clic_reutiliza_ficha_de_la_fuente_con_contexto_transaccional(plugin, monkeypatch):
    sesion, contexto, ancla, puerta = escenario(plugin)
    detalle = pieza(sesion, ancla, puerta)
    propiedades = modulo(plugin, 'arq_properties')
    llamadas = []

    def editar(ctx, entidad):
        llamadas.append(entidad)
        filas = modulo(plugin, 'paleta_arq').secciones(ctx, [entidad])
        altura = next(f for _titulo, grupo in filas for f in grupo if f.label == 'Altura (m)')
        assert altura.apply(2.3)
        return True

    monkeypatch.setattr(propiedades, 'editar_propiedades', editar)
    historial = sesion.history.depth
    assert modulo(plugin, 'double_click').on_double_click(contexto, detalle)
    assert llamadas == [puerta]
    assert sesion.history.depth == historial + 1 and sesion.meta(puerta)['height'] == 2.3
    assert modulo(plugin, 'vistas_estado').estado(sesion.document.doc, sesion.meta(ancla))['estado'] == 'al día'


def test_vista_obsoleta_capa_bloqueada_o_fuente_ausente_rechazan_sin_cambios(plugin):
    sesion, contexto, ancla, puerta = escenario(plugin)
    detalle = pieza(sesion, ancla, puerta)
    origen = modulo(plugin, 'vistas_origen')
    capa = sesion.document.doc.layers.get(detalle.dxf.layer)
    capa.lock()
    with pytest.raises(ValueError, match='bloqueada'):
        origen.candidatas(contexto, detalle)
    capa.unlock()
    datos = sesion.meta(detalle)
    datos['source_ids'] = ['ausente']
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), detalle, datos)
    historial = sesion.history.depth
    with pytest.raises(ValueError, match='inexistente'):
        origen.candidatas(contexto, detalle)
    assert sesion.history.depth == historial
    datos['source_ids'] = [sesion.meta(puerta)['id']]
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), detalle, datos)
    cambio = modulo(plugin, 'architectural_v10').edit_opening(puerta, height=2.2)
    modulo(plugin, 'transactions').apply_architectural_change(contexto, cambio, kind='opening')
    with pytest.raises(ValueError, match='Actualice'):
        origen.candidatas(contexto, detalle)


def test_fallo_de_proyeccion_revierte_tambien_la_fuente_y_los_grupos(plugin, monkeypatch):
    sesion, contexto, ancla, puerta = escenario(plugin)
    detalle = pieza(sesion, ancla, puerta)
    anterior = deepcopy(sesion.meta(puerta))
    vista = deepcopy(sesion.meta(ancla))
    historial = sesion.history.depth
    filas = modulo(plugin, 'paleta_arq').secciones(contexto, [detalle])
    altura = next(f for _titulo, grupo in filas for f in grupo if f.label == 'Altura (m)')

    def fallar(*_args):
        raise RuntimeError('Fallo simulado de proyección')

    monkeypatch.setattr(modulo(plugin, 'vistas_arq').VistaArq, '_dibujar', fallar)
    with pytest.raises(RuntimeError, match='simulado'):
        altura.apply(2.2)
    assert sesion.meta(puerta) == anterior and sesion.meta(ancla) == vista
    assert sesion.history.depth == historial
    assert pieza(sesion, ancla, puerta) is detalle


def test_editar_espesor_desde_alzado_mide_recinto_por_caras_interiores(plugin):
    sesion, contexto, ancla, _puerta = escenario(plugin)
    recinto = sesion.tool('RECINTO')
    recinto.on_point((3, 2))
    intercambio = modulo(plugin, 'exchange')

    def area():
        espacio = next(e for e in intercambio.build(sesion.document.doc)['elements']
                       if e['ifc_class'] == 'IfcSpace')
        return espacio['quantities']['NetFloorArea']

    muro = next(e for e in sesion.walls().values()
                if sesion.meta(e)['a'] == [0, 0] and sesion.meta(e)['b'] == [6, 0])
    modulo(plugin, 'vistas_arq').actualizar(contexto)
    detalle = pieza(sesion, ancla, muro)
    assert area() == pytest.approx(5.7 * 3.7)
    filas = modulo(plugin, 'paleta_arq').secciones(contexto, [detalle])
    espesor = next(f for _titulo, grupo in filas for f in grupo if f.label == 'Espesor (m)')
    historial = sesion.history.depth
    assert espesor.apply(.4)
    assert sesion.history.depth == historial + 1
    assert area() == pytest.approx(5.7 * 3.65)
    sesion.history.undo()
    assert area() == pytest.approx(5.7 * 3.7)


def test_contexto_rechaza_ficha_antigua_si_la_fuente_cambia_y_la_vista_se_actualiza(plugin):
    sesion, contexto, ancla, puerta = escenario(plugin)
    filas = modulo(plugin, 'paleta_arq').secciones(contexto, [pieza(sesion, ancla, puerta)])
    altura = next(f for _titulo, grupo in filas for f in grupo if f.label == 'Altura (m)')
    cambio = modulo(plugin, 'architectural_v10').edit_opening(puerta, height=2.15)
    modulo(plugin, 'transactions').apply_architectural_change(contexto, cambio, kind='opening')
    modulo(plugin, 'vistas_arq').actualizar(contexto)
    historial = sesion.history.depth
    assert not altura.apply(2.2)
    assert sesion.meta(puerta)['height'] == 2.15 and sesion.history.depth == historial


def test_misma_paleta_permite_dos_ediciones_propias_sucesivas(plugin):
    sesion, contexto, ancla, puerta = escenario(plugin)
    filas = modulo(plugin, 'paleta_arq').secciones(contexto, [pieza(sesion, ancla, puerta)])
    altura = next(f for _titulo, grupo in filas for f in grupo if f.label == 'Altura (m)')
    assert altura.apply(2.2)
    assert altura.apply(2.3)
    assert sesion.meta(puerta)['height'] == 2.3
    sesion.history.undo()
    assert sesion.meta(puerta)['height'] == 2.2


def test_referencias_guardadas_resuelven_la_fuente_al_reabrir_dxf(plugin, tmp_path):
    from types import SimpleNamespace
    from core.document import Document

    sesion, _contexto, ancla, puerta = escenario(plugin)
    identidad = sesion.meta(puerta)['id']
    archivo = tmp_path / 'fuentes_de_alzado.dxf'
    sesion.document.save_as(archivo)
    documento = Document.load(archivo)
    detalle = next(e for e in documento.doc.modelspace()
                   if (m := sesion.meta(e) or {}).get('source_ids') == [identidad])
    _ancla, fuentes = modulo(plugin, 'vistas_origen').candidatas(SimpleNamespace(document=documento), detalle)
    assert [sesion.meta(e)['id'] for e in fuentes] == [identidad]


def test_ordenes_de_puntos_no_interpretan_un_alzado_como_planta(plugin, monkeypatch):
    sesion, _contexto, ancla, puerta = escenario(plugin)
    detalle = pieza(sesion, ancla, puerta)
    # El resolver general sirve también a órdenes que pedirían puntos de planta.
    # Solo propiedades, paleta y doble clic optan por editar la fuente del modelo.
    original, _motivo = modulo(plugin, 'arq_properties').resolve_arch_entity(sesion.document, detalle)
    assert original is ancla
