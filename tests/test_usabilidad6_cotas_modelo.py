# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: medidas reales de carpintería y cambios atómicos con referencias vigentes.
from copy import deepcopy
import math

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_usabilidad1_agarres import escenario

plugin = integracion.plugin


def api(plugin):
    return modulo(plugin, 'cotas_seleccion_modelo')


def medir(plugin, s, ctx, puerta):
    return api(plugin).medir(ctx, puerta)


def test_leer_cotas_no_crea_entidades_capas_ni_historial(plugin):
    s, ctx, muro, puerta = escenario(plugin)
    antes = [(e.dxf.handle, deepcopy(s.meta(e))) for e in s.document.doc.modelspace()]
    capas = [c.dxf.name for c in s.document.doc.layers]
    historial = s.history.depth
    datos = medir(plugin, s, ctx, puerta)
    assert datos['valores']['inicio'] == pytest.approx(2)
    assert datos['valores']['fin'] == pytest.approx(6 - 2 - s.meta(puerta)['width'])
    assert datos['valores']['hueco'] == s.meta(puerta)['width']
    assert datos['valores']['hoja'] == s.meta(puerta)['leaf']
    assert datos['valores']['hueco'] != datos['valores']['hoja']
    assert [(e.dxf.handle, s.meta(e)) for e in s.document.doc.modelspace()] == antes
    assert [c.dxf.name for c in s.document.doc.layers] == capas and s.history.depth == historial


@pytest.mark.parametrize('rol,valor', [('inicio', 1.2), ('fin', 1.4), ('hoja', .95)])
def test_editar_cota_conserva_identidad_y_un_deshacer_rehacer(plugin, rol, valor):
    s, ctx, muro, puerta = escenario(plugin)
    antes = deepcopy(s.meta(puerta))
    datos = medir(plugin, s, ctx, puerta)
    profundidad = s.history.depth
    api(plugin).aplicar(ctx, datos, rol, str(valor).replace('.', ','))
    despues = deepcopy(s.meta(puerta))
    actual = medir(plugin, s, ctx, puerta)
    assert actual['valores'][rol] == pytest.approx(valor)
    assert despues['id'] == antes['id'] and despues['wall_id'] == s.meta(muro)['id']
    assert s.history.depth == profundidad + 1
    if rol == 'hoja':
        assert despues['offset'] == antes['offset']
        assert despues['width'] == pytest.approx(valor + 2 * antes['frame_width'])
    else:
        assert despues['width'] == antes['width']
    s.history.undo()
    assert s.meta(puerta) == antes
    s.history.redo()
    assert s.meta(puerta) == despues


def test_valor_igual_no_redondea_hoja_ni_anade_historial(plugin):
    s, ctx, _muro, puerta = escenario(plugin)
    valores = s.meta(puerta)
    modulo(plugin, 'paleta_arq').aplicar(ctx, [puerta], 'leaf', .885)
    datos = medir(plugin, s, ctx, puerta)
    profundidad = s.history.depth
    api(plugin).aplicar(ctx, datos, 'hoja', '88,5cm')
    assert s.meta(puerta)['leaf'] == .885 and s.history.depth == profundidad
    assert valores['id'] == s.meta(puerta)['id']


def test_ventana_edita_hueco_con_la_validacion_compartida(plugin):
    s, ctx, muro, _puerta = escenario(plugin)
    v = modulo(plugin, 'architectural_v10').create_opening(muro, 4, 1, .9, 1.2, kind='window')
    modulo(plugin, 'transactions').apply_architectural_change(ctx, v)
    datos = medir(plugin, s, ctx, v.entity)
    assert 'hoja' not in datos['editables'] and 'hueco' in datos['editables']
    api(plugin).aplicar(ctx, datos, 'hueco', '120cm')
    assert s.meta(v.entity)['width'] == pytest.approx(1.2)
    assert s.meta(v.entity)['offset'] == 4


def test_referencia_es_jamba_vecina_no_extremo_del_muro(plugin):
    s, ctx, muro, puerta = escenario(plugin)
    a = modulo(plugin, 'architectural_v10')
    cambio = a.create_opening(muro, .4, .8, .9, 1.1, kind='window')
    modulo(plugin, 'transactions').apply_architectural_change(ctx, cambio)
    datos = medir(plugin, s, ctx, puerta)
    assert datos['referencias'][0] == pytest.approx(1.2)
    assert datos['valores']['inicio'] == pytest.approx(.8)
    api(plugin).aplicar(ctx, datos, 'inicio', '.5')
    assert s.meta(puerta)['offset'] == pytest.approx(1.7)


@pytest.mark.parametrize('giro', [0, 30, 90, 180])
def test_distancias_sobre_muro_girado_son_reales(plugin, giro):
    from tests.test_wall_tools import Session
    s = Session(plugin)
    ctx = s.tool('MURO').ctx
    angulo = math.radians(giro)
    a = modulo(plugin, 'architectural_v10')
    comando = a.create_wall((10, 20), (10 + 6 * math.cos(angulo), 20 + 6 * math.sin(angulo)), .2)
    modulo(plugin, 'transactions').apply_architectural_change(ctx, comando)
    hueco = a.create_opening(comando.entity, 2, .9, 0, 2.1, kind='door')
    modulo(plugin, 'transactions').apply_architectural_change(ctx, hueco)
    datos = medir(plugin, s, ctx, hueco.entity)
    assert datos['valores']['inicio'] == pytest.approx(2)
    dibujos = api(plugin).dimensiones(datos, .01, s.document)
    assert math.dist(dibujos['inicio'].a, dibujos['inicio'].b) == pytest.approx(2)
    assert math.dist(dibujos['hueco'].a, dibujos['hueco'].b) == pytest.approx(
        datos['valores']['hueco'])


@pytest.mark.parametrize('rol,texto', [('inicio', '-1'), ('fin', 'nan'), ('hoja', '0'),
                                     ('inicio', '100'), ('hoja', '8'), ('hueco', '1')])
def test_rechazo_no_cambia_nada(plugin, rol, texto):
    s, ctx, _muro, puerta = escenario(plugin)
    datos = medir(plugin, s, ctx, puerta)
    antes = deepcopy(s.meta(puerta))
    profundidad = s.history.depth
    with pytest.raises(ValueError):
        api(plugin).aplicar(ctx, datos, rol, texto)
    assert s.meta(puerta) == antes and s.history.depth == profundidad


@pytest.mark.parametrize('cambio', ['otra_entidad', 'misma_puerta', 'bloqueo', 'otro_dibujo'])
def test_editor_viejo_no_aplica_sobre_contexto_cambiado(plugin, cambio):
    from tests.test_wall_tools import Session
    s, ctx, muro, puerta = escenario(plugin)
    datos = medir(plugin, s, ctx, puerta)
    if cambio == 'otra_entidad':
        v = modulo(plugin, 'architectural_v10').create_wall((20, 0), (23, 0), .2)
        modulo(plugin, 'transactions').apply_architectural_change(ctx, v)
    elif cambio == 'misma_puerta':
        modulo(plugin, 'paleta_arq').aplicar(ctx, [puerta], 'offset', 2.2)
    elif cambio == 'bloqueo':
        s.document.doc.layers.get(muro.dxf.layer).lock()
    else:
        ctx = Session(plugin).tool('MURO').ctx
    antes = deepcopy(s.meta(puerta))
    profundidad = s.history.depth
    with pytest.raises(ValueError):
        api(plugin).aplicar(ctx, datos, 'inicio', '1')
    assert s.meta(puerta) == antes and s.history.depth == profundidad


def test_seleccion_de_varios_trazos_del_mismo_hueco_no_multiplica_cotas(plugin):
    s, ctx, _muro, puerta = escenario(plugin)
    simbolos = [e for e in s.document.doc.modelspace()
                if (s.meta(e) or {}).get('opening_id') == s.meta(puerta)['id']]
    datos = api(plugin).seleccion(ctx, [puerta, *simbolos])
    assert datos['id'] == s.meta(puerta)['id']
    assert api(plugin).seleccion(ctx, []) is None
    assert api(plugin).seleccion(ctx, [puerta, _muro]) is None


def cerrar_rectangulo(plugin, s, ctx):
    a = modulo(plugin, 'architectural_v10')
    t = modulo(plugin, 'transactions')
    for p, q in (((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))):
        t.apply_architectural_change(ctx, a.create_wall(p, q, .2, 3, 0, 'eje'))


def test_encuentro_real_por_la_cara_designada_y_area_interior(plugin):
    s, ctx, _muro, puerta = escenario(plugin)
    cerrar_rectangulo(plugin, s, ctx)
    recinto = s.tool('RECINTO')
    recinto.on_point((3, 2))
    fuente = next(e for e in s.document.doc.modelspace()
                  if (s.meta(e) or {}).get('kind') == 'space')
    area = 5.8 * 3.8
    assert s.meta(fuente)['area'] == pytest.approx(area)
    datos = medir(plugin, s, ctx, puerta)
    assert datos['referencias'] == pytest.approx((.1, 5.9))
    api(plugin).aplicar(ctx, datos, 'hoja', '95cm')
    assert s.meta(fuente)['area'] == pytest.approx(area)
    s.history.undo()
    assert s.meta(fuente)['area'] == pytest.approx(area)
    s.history.redo()
    assert s.meta(fuente)['area'] == pytest.approx(area)


def test_cara_opuesta_limita_el_hueco_sin_inventar_una_esquina(plugin):
    s, ctx, _muro, puerta = escenario(plugin)
    cerrar_rectangulo(plugin, s, ctx)
    modulo(plugin, 'paleta_arq').aplicar(ctx, [puerta], 'side', -1)
    datos = medir(plugin, s, ctx, puerta)
    assert datos['referencias'] == pytest.approx((-.1, 6.1))
    assert datos['util'] == pytest.approx((.1, 5.9))
    profundidad = s.history.depth
    with pytest.raises(ValueError, match='encuentro'):
        api(plugin).aplicar(ctx, datos, 'inicio', '.1')
    assert s.meta(puerta)['offset'] == 2 and s.history.depth == profundidad


def test_dos_hojas_conserva_la_secundaria_y_el_cerco(plugin):
    s, ctx, _muro, puerta = escenario(plugin)
    a = modulo(plugin, 'architectural_v10')
    t = modulo(plugin, 'transactions')
    t.apply_architectural_change(ctx, a.edit_opening(
        puerta, width=1.51, leaves=2, leaf=.8, leaf2=.65, frame_width=.03))
    datos = medir(plugin, s, ctx, puerta)
    api(plugin).aplicar(ctx, datos, 'hoja', '90cm')
    assert s.meta(puerta)['leaf2'] == pytest.approx(.65)
    assert s.meta(puerta)['width'] == pytest.approx(.9 + .65 + .06)


@pytest.mark.parametrize('defecto', ['apagada', 'inutilizada', 'dato_ausente', 'curva'])
def test_no_ofrece_cotas_sobre_geometria_invalida_o_no_disponible(plugin, defecto):
    s, ctx, muro, puerta = escenario(plugin)
    if defecto in ('apagada', 'inutilizada'):
        simbolo = next(e for e in s.document.doc.modelspace()
                       if (s.meta(e) or {}).get('opening_id') == s.meta(puerta)['id'])
        capa = s.document.doc.layers.get(simbolo.dxf.layer)
        capa.off() if defecto == 'apagada' else capa.freeze()
    elif defecto == 'dato_ausente':
        datos = s.meta(puerta)
        datos.pop('leaf')
        modulo(plugin, 'architectural')._xdata(s.document.doc.modelspace(), puerta, datos)
    else:
        a = modulo(plugin, 'architectural_v10')
        t = modulo(plugin, 'transactions')
        w = a.create_wall((10, 0), (16, 0), .2, 3, 0, 'eje', bulge=.3)
        t.apply_architectural_change(ctx, w)
        v = a.create_opening(w.entity, 2, .9, 0, 2.1, kind='door')
        t.apply_architectural_change(ctx, v, kind='opening')
        puerta = v.entity
    profundidad = s.history.depth
    with pytest.raises(ValueError):
        medir(plugin, s, ctx, puerta)
    assert s.history.depth == profundidad
