# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: doble clic edita la fuente; crear similar es explícito y asigna una identidad nueva.
from copy import deepcopy
from types import SimpleNamespace

import pytest
from tests import test_ingecad_integration as integracion
from tests import test_fichas_tipos_usos as fichas_integracion
from tests.escenarios_r27 import modulo
from tests.test_usabilidad1_agarres import escenario
from tests.test_usabilidad2_muebles import caso

plugin = integracion.plugin
qapp = fichas_integracion.qapp


@pytest.mark.parametrize('familia', ['muro', 'puerta', 'ventana', 'mueble', 'pilar'])
def test_doble_clic_llama_a_la_ficha_y_no_arranca_creacion(plugin, monkeypatch, familia):
    sesion, contexto, muro, puerta = escenario(plugin)
    entidad = muro if familia == 'muro' else puerta
    if familia == 'ventana':
        orden = modulo(plugin, 'architectural_v10').create_opening(muro, 4, 1.2, .8, 1.1,
                                                                  kind='window')
        modulo(plugin, 'transactions').apply_architectural_change(contexto, orden)
        entidad = orden.entity
    elif familia == 'mueble':
        sesion, contexto, entidad = caso(plugin)
    elif familia == 'pilar':
        from tests.test_auditoria3_p1_pilares import pilar_de_prueba
        sesion, entidad = pilar_de_prueba(plugin)
    llamadas, creadas = [], []
    monkeypatch.setattr(modulo(plugin, 'arq_properties'), 'editar_propiedades',
                        lambda ctx, e: llamadas.append(e) or True)
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    ctx = SimpleNamespace(document=sesion.document, start_tool=creadas.append)
    assert modulo(plugin, 'double_click').on_double_click(ctx, entidad)
    assert llamadas == [entidad] and not creadas
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes


def test_similar_mueble_no_reutiliza_identidad_ni_punto(plugin):
    sesion, contexto, entidad = caso(plugin)
    antes = deepcopy(sesion.meta(entidad))
    creadas = []
    ctx = SimpleNamespace(document=sesion.document,
                          start_tool=lambda nombre: creadas.append(sesion.tool(nombre)))
    assert modulo(plugin, 'double_click').crear_similar(ctx, entidad)
    assert len(creadas) == 1 and creadas[0].name == 'BLOQUE'
    assert sesion.meta(entidad) == antes
    creadas[0].on_point((6, 2))
    nuevos = [e for e in sesion.document.doc.modelspace()
              if (sesion.meta(e) or {}).get('kind') == 'furniture' and e is not entidad]
    assert len(nuevos) == 1
    assert sesion.meta(nuevos[0])['id'] != antes['id']
    assert sesion.meta(nuevos[0])['position'] == [6, 2]
    for clave in ('width', 'depth', 'height', 'furniture_type', 'level_id', 'level_offset'):
        assert sesion.meta(nuevos[0])[clave] == antes[clave]


def test_similar_puerta_conserva_manillas_y_tapajuntas(plugin):
    sesion, contexto, _, puerta = escenario(plugin)
    arquitectura = modulo(plugin, 'architectural_v10')
    modulo(plugin, 'transactions').apply_architectural_change(contexto,
        arquitectura.edit_opening(puerta, width=1.6, leaves=2, handles_mode='ambas',
                                   handle_height=1.15, tapajuntas_ancho=.06,
                                   tapajuntas_caras='ambas'))
    herramientas = []
    ctx = SimpleNamespace(document=sesion.document,
                          start_tool=lambda nombre: herramientas.append(sesion.tool(nombre)))
    assert modulo(plugin, 'double_click').crear_similar(ctx, puerta)
    antes = sesion.meta(puerta)
    for clave in ('handles_mode', 'handle_height', 'tapajuntas_ancho', 'tapajuntas_caras',
                  'main_leaf', 'hinge', 'side'):
        assert herramientas[0].v[clave] == antes[clave]
    assert not modulo(plugin, 'double_click')._PRESETS


def test_similar_no_deja_preseleccion_si_no_arranca_la_herramienta(plugin):
    sesion, _, muro, _ = escenario(plugin)

    def fallar(_):
        raise ValueError('No se pudo activar')

    ctx = SimpleNamespace(document=sesion.document, start_tool=fallar)
    with pytest.raises(ValueError, match='No se pudo activar'):
        modulo(plugin, 'double_click').crear_similar(ctx, muro)
    assert not modulo(plugin, 'double_click')._PRESETS


def test_accion_independiente_esta_registrada(plugin):
    assert 'CREARSIMILARARQ' in plugin.tools
    assert 'CREARSIMILARARQ' in modulo(plugin, 'ayuda').ordenes()


def test_mueble_ficha_y_texto_editan_sin_insertar_otro(plugin, monkeypatch):
    from tests.test_r27_creacion_texto import responder

    sesion, contexto, entidad = caso(plugin)
    propiedades = modulo(plugin, 'arq_properties')
    muebles = modulo(plugin, 'muebles_ficha')
    identificador = sesion.meta(entidad)['id']
    monkeypatch.setattr(modulo(plugin, 'bim_dialogs'), 'available', lambda ctx: True)
    llamadas = []
    monkeypatch.setattr(modulo(plugin, 'bim_dialogs'), 'space_properties',
                        lambda *_: pytest.fail('Un mueble no usa la ficha de recinto'))

    def ficha(ctx, valores, *, editar=False):
        llamadas.append(editar)
        return SimpleNamespace(exec=lambda: 1), lambda: {**valores, 'width': 1.3}

    monkeypatch.setattr(muebles, 'formulario', ficha)
    assert propiedades.editar_propiedades(contexto, entidad)
    assert llamadas == [True] and sesion.meta(entidad)['width'] == 1.3
    herramienta = sesion.tool('-PROPIEDADESARQ')
    sesion.services.pick_entity = lambda *_: entidad
    herramienta.on_point((2, 2))
    assert herramienta._campos_texto is not None
    responder(herramienta, {'width': '1.4'})
    assert sesion.meta(entidad)['width'] == 1.4
    assert sesion.meta(entidad)['id'] == identificador
    assert len([e for e in sesion.document.doc.modelspace()
                if (sesion.meta(e) or {}).get('kind') == 'furniture']) == 1


def test_crear_similar_consume_un_grupo_de_muro_una_sola_vez(plugin, monkeypatch):
    sesion, contexto, muro, _ = escenario(plugin)
    grupo = next(g for _, g in sesion.document.doc.groups
                 if muro.dxf.handle in {e.dxf.handle for e in g})
    llamadas = []
    monkeypatch.setattr(modulo(plugin, 'crear_similar'), 'crear_similar',
                        lambda ctx, entidad: llamadas.append(entidad))
    herramienta = sesion.tool('CREARSIMILARARQ')
    herramienta.on_selection(list(grupo))
    assert llamadas == [muro]


def test_crear_similar_muro_curvo_repite_definicion_sin_copiar_la_geometria(plugin):
    sesion, contexto, muro, _ = escenario(plugin)
    # Un segundo muro independiente, para no curvar al que ya tiene una puerta.
    arquitectura = modulo(plugin, 'architectural_v10')
    orden = arquitectura.create_wall((0, 5), (6, 5), .3, 3, 0, 'eje', bulge=.3)
    modulo(plugin, 'transactions').apply_architectural_change(contexto, orden)
    herramientas = []
    ctx = SimpleNamespace(document=sesion.document,
                          start_tool=lambda nombre: herramientas.append(sesion.tool(nombre)))
    assert modulo(plugin, 'double_click').crear_similar(ctx, orden.entity)
    assert herramientas[0].name == 'MUROCURVO'
    assert herramientas[0].thickness == .3 and herramientas[0].a is None


def test_similar_mueble_reflejado_conserva_su_mano(plugin):
    from core.actions import mirror_entities

    sesion, contexto, entidad = caso(plugin, 'encimera_l')
    modulo(plugin, 'transactions').apply_architectural_change(
        contexto, mirror_entities([entidad], (0, 0), (1, 0), False))
    assert sesion.meta(entidad)['mirrored']
    herramientas = []
    ctx = SimpleNamespace(document=sesion.document,
                          start_tool=lambda nombre: herramientas.append(sesion.tool(nombre)))
    modulo(plugin, 'double_click').crear_similar(ctx, entidad)
    herramientas[0].on_point((6, 2))
    copia = next(e for e in sesion.document.doc.modelspace()
                 if (sesion.meta(e) or {}).get('kind') == 'furniture' and e is not entidad)
    assert sesion.meta(copia)['mirrored'] and copia.dxf.yscale == -1


def test_activacion_rechazada_sin_excepcion_no_contamina_la_creacion_siguiente(plugin):
    sesion, _, muro, _ = escenario(plugin)
    ctx = SimpleNamespace(document=sesion.document, start_tool=lambda _: None)
    assert modulo(plugin, 'double_click').crear_similar(ctx, muro)
    assert not modulo(plugin, 'double_click')._PRESETS



def test_ficha_edicion_no_carga_miniaturas_y_conserva_parametros(plugin, qapp, monkeypatch):
    sesion, contexto, entidad = caso(plugin)

    def no_renderizar(*_):
        raise AssertionError('Editar una pieza no debe cargar el catálogo de miniaturas')

    monkeypatch.setattr(modulo(plugin, 'muebles_miniaturas'), 'icono_cacheado', no_renderizar)
    ficha, leer = modulo(plugin, 'muebles_ficha').formulario(
        contexto, sesion.meta(entidad), editar=True)
    assert ficha._arq['galeria'].isHidden() and ficha._arq['galeria'].count() == 0
    assert ficha._arq['auto_recinto'].isHidden()
    assert not ficha._arq['tipo'].isEnabled()
    assert leer()['width'] == sesion.meta(entidad)['width']
    ficha.reject()
