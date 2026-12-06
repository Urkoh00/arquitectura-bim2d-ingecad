# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cotas del muro completo con caras reales, encuentros protegidos e historia única.
from copy import deepcopy
import math

import pytest
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_usabilidad1_agarres import escenario

plugin = integracion.plugin


def cotas(plugin):
    return modulo(plugin, 'cotas_seleccion_modelo')


def crear(plugin, s, ctx, a, b, **otros):
    comando = modulo(plugin, 'architectural_v10').create_wall(a, b, **otros)
    modulo(plugin, 'transactions').apply_architectural_change(ctx, comando)
    return comando.entity


def datos(plugin, s, ctx, muro):
    seleccion = cotas(plugin).representantes(ctx, muro)
    resultado = cotas(plugin).seleccion(ctx, seleccion)
    assert resultado is not None, 'El muro seleccionado necesita sus cotas de referencia'
    return resultado


@pytest.mark.parametrize('referencia', ['eje', 'izquierda', 'derecha'])
def test_lectura_sin_cambios_y_espesor_entre_caras_reales(plugin, referencia):
    s, ctx, muro, _puerta = escenario(plugin, referencia)
    anterior = modulo(plugin, 'conversion_plan').fingerprint(s.document.doc)
    profundidad = s.history.depth
    d = datos(plugin, s, ctx, muro)
    assert d['valores'] == pytest.approx({'longitud': 6, 'espesor': .2})
    dibujos = cotas(plugin).dimensiones(d, .01, s.document)
    assert dibujos['longitud'].a == (0, 0) and dibujos['longitud'].b == (6, 0)
    assert math.dist(dibujos['espesor'].a, dibujos['espesor'].b) == pytest.approx(.2)
    assert d['seccion'] < 2 or d['seccion'] > 2 + s.meta(_puerta)['width']
    assert modulo(plugin, 'conversion_plan').fingerprint(s.document.doc) == anterior
    assert s.history.depth == profundidad


@pytest.mark.parametrize('grados', [0, 30, 90, 180])
def test_longitud_y_espesor_no_son_cajas_de_ejes_xy(plugin, grados):
    from tests.test_wall_tools import Session
    s = Session(plugin)
    ctx = s.tool('MURO').ctx
    t = math.radians(grados)
    muro = crear(plugin, s, ctx, (10, 20), (10 + 5*math.cos(t), 20 + 5*math.sin(t)),
                 thickness=.25)
    d = datos(plugin, s, ctx, muro)
    dibujos = cotas(plugin).dimensiones(d, .01, s.document)
    assert math.dist(dibujos['longitud'].a, dibujos['longitud'].b) == pytest.approx(5)
    assert math.dist(dibujos['espesor'].a, dibujos['espesor'].b) == pytest.approx(.25)
    cotas(plugin).aplicar(ctx, d, 'longitud', '550cm')
    assert s.meta(muro)['a'] == [10, 20]
    assert math.dist(s.meta(muro)['a'], s.meta(muro)['b']) == pytest.approx(5.5)


def test_esquina_y_carpinterias_de_ambos_muros_con_un_deshacer(plugin):
    s, ctx, muro, puerta = escenario(plugin)
    vecino = crear(plugin, s, ctx, (6, 0), (6, 4), thickness=.2)
    v = modulo(plugin, 'architectural_v10').create_opening(
        vecino, 1, 1, .9, 1.2, kind='window')
    modulo(plugin, 'transactions').apply_architectural_change(ctx, v, kind='opening')
    fuentes = [muro, vecino, puerta, v.entity]
    antes = [deepcopy(s.meta(e)) for e in fuentes]
    profundidad = s.history.depth
    cotas(plugin).aplicar(ctx, datos(plugin, s, ctx, muro), 'longitud', '7')
    despues = [deepcopy(s.meta(e)) for e in fuentes]
    assert s.history.depth == profundidad + 1
    assert s.meta(muro)['a'] == [0, 0] and s.meta(muro)['b'] == [7, 0]
    assert s.meta(vecino)['a'] == [7, 0] and s.meta(vecino)['b'] == [6, 4]
    assert s.meta(puerta)['offset'] == 2
    assert s.meta(v.entity)['offset'] == pytest.approx(1 + math.sqrt(17) - 4)
    assert [m['id'] for m in despues] == [m['id'] for m in antes]
    assert s.meta(puerta)['wall_id'] == s.meta(muro)['id']
    assert s.meta(v.entity)['wall_id'] == s.meta(vecino)['id']
    s.history.undo()
    assert [s.meta(e) for e in fuentes] == antes
    s.history.redo()
    assert [s.meta(e) for e in fuentes] == despues


@pytest.mark.parametrize('referencia', ['eje', 'izquierda', 'derecha'])
def test_espesor_conserva_referencia_eje_carpinteria_y_deshacer(plugin, referencia):
    s, ctx, muro, puerta = escenario(plugin, referencia)
    antes = deepcopy(s.meta(muro))
    identidad = s.meta(puerta)['id']
    cotas(plugin).aplicar(ctx, datos(plugin, s, ctx, muro), 'espesor', '30cm')
    despues = deepcopy(s.meta(muro))
    assert despues['thickness'] == pytest.approx(.3)
    assert (despues['a'], despues['b'], despues['reference']) == (
        antes['a'], antes['b'], referencia)
    assert s.meta(puerta)['id'] == identidad and s.meta(puerta)['offset'] == 2
    s.history.undo()
    assert s.meta(muro) == antes
    s.history.redo()
    assert s.meta(muro) == despues


def test_tipo_con_capas_solo_informa_espesor_y_conserva_tipo(plugin):
    s, ctx, muro, _ = escenario(plugin)
    a = modulo(plugin, 'architectural_v10')
    modulo(plugin, 'transactions').apply_architectural_change(ctx, a.edit_wall(
        muro, layers=[[.08, 'hoja'], [.12, 'hoja']], type_name='Tipo de ensayo'))
    antes = deepcopy(s.meta(muro))
    d = datos(plugin, s, ctx, muro)
    assert 'espesor' in d['valores'] and 'espesor' not in d['editables']
    profundidad = s.history.depth
    with pytest.raises(ValueError, match='capas'):
        cotas(plugin).aplicar(ctx, d, 'espesor', '.3')
    assert s.meta(muro) == antes and s.history.depth == profundidad
    cotas(plugin).aplicar(ctx, d, 'longitud', '7')
    assert s.meta(muro)['layers'] == antes['layers']
    assert s.meta(muro)['type_name'] == antes['type_name']


@pytest.mark.parametrize('tipo', ['T_eje', 'T_cara', 'cruce'])
def test_rechaza_acortar_si_desconecta_ramal_o_cruce(plugin, tipo):
    s, ctx, muro, _ = escenario(plugin)
    a = (4.5, -2) if tipo == 'cruce' else (4.5, .1 if tipo == 'T_cara' else 0)
    crear(plugin, s, ctx, a, (4.5, 2), thickness=.1)
    d = datos(plugin, s, ctx, muro)
    antes = modulo(plugin, 'conversion_plan').fingerprint(s.document.doc)
    profundidad = s.history.depth
    with pytest.raises(ValueError, match='encuentro'):
        cotas(plugin).aplicar(ctx, d, 'longitud', '4')
    assert modulo(plugin, 'conversion_plan').fingerprint(s.document.doc) == antes
    assert s.history.depth == profundidad
    cotas(plugin).aplicar(ctx, d, 'longitud', '7')
    assert s.meta(muro)['b'] == [7, 0]


def test_estrechar_no_deja_desconectada_una_t_designada_a_cara(plugin):
    s, ctx, muro, _ = escenario(plugin)
    crear(plugin, s, ctx, (4.5, .1), (4.5, 2), thickness=.1)
    d = datos(plugin, s, ctx, muro)
    profundidad = s.history.depth
    with pytest.raises(ValueError, match='encuentro'):
        cotas(plugin).aplicar(ctx, d, 'espesor', '.1')
    assert s.meta(muro)['thickness'] == .2 and s.history.depth == profundidad


@pytest.mark.parametrize('rol,texto', [('longitud','0'), ('longitud','nan'),
                                     ('longitud','2.1'), ('espesor','-1'),
                                     ('espesor','0'), ('hueco','1')])
def test_rechazo_no_modifica_historial_ni_modelo(plugin, rol, texto):
    s, ctx, muro, _ = escenario(plugin)
    d = datos(plugin, s, ctx, muro)
    antes = modulo(plugin, 'conversion_plan').fingerprint(s.document.doc)
    profundidad = s.history.depth
    with pytest.raises(ValueError):
        cotas(plugin).aplicar(ctx, d, rol, texto)
    assert modulo(plugin, 'conversion_plan').fingerprint(s.document.doc) == antes
    assert s.history.depth == profundidad


def test_valor_igual_no_crea_historia_ni_redondea(plugin):
    s, ctx, muro, _ = escenario(plugin)
    cotas(plugin).aplicar(ctx, datos(plugin, s, ctx, muro), 'espesor', '22,5cm')
    profundidad = s.history.depth
    assert not cotas(plugin).aplicar(ctx, datos(plugin, s, ctx, muro), 'espesor', '.225')
    assert s.history.depth == profundidad and s.meta(muro)['thickness'] == .225


@pytest.mark.parametrize('cambio', ['revision', 'bloqueo', 'fuente_ajena'])
def test_cota_vieja_no_modifica_otra_revision_o_dibujo(plugin, cambio):
    from tests.test_wall_tools import Session
    s, ctx, muro, _ = escenario(plugin)
    d = datos(plugin, s, ctx, muro)
    if cambio == 'revision':
        crear(plugin, s, ctx, (20, 0), (22, 0), thickness=.2)
    elif cambio == 'bloqueo':
        s.document.doc.layers.get(muro.dxf.layer).lock()
    else:
        ctx = Session(plugin).tool('MURO').ctx
    profundidad = s.history.depth
    with pytest.raises(ValueError):
        cotas(plugin).aplicar(ctx, d, 'longitud', '7')
    assert s.history.depth == profundidad and s.meta(muro)['b'] == [6, 0]


def test_recinto_se_recalcula_por_caras_interiores_al_cambiar_espesor(plugin):
    s, ctx, muro, _ = escenario(plugin)
    for p, q in (((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))):
        crear(plugin, s, ctx, p, q, thickness=.2)
    s.tool('RECINTO').on_point((3, 2))
    recinto = next(e for e in s.document.doc.modelspace()
                   if (s.meta(e) or {}).get('kind') == 'space')
    identificador = s.meta(recinto)['id']
    assert s.meta(recinto)['area'] == pytest.approx(5.8 * 3.8)
    cotas(plugin).aplicar(ctx, datos(plugin, s, ctx, muro), 'espesor', '.4')
    assert s.meta(recinto)['area'] == pytest.approx(5.8 * 3.7)
    assert s.meta(recinto)['id'] == identificador
    s.history.undo()
    assert s.meta(recinto)['area'] == pytest.approx(5.8 * 3.8)
    s.history.redo()
    assert s.meta(recinto)['area'] == pytest.approx(5.8 * 3.7)


@pytest.mark.parametrize('defecto', ['base_nula', 'id_duplicado', 'curva'])
def test_fuente_invalida_se_informa_sin_fallo_qt_ni_modificacion(plugin, defecto):
    s, ctx, muro, _ = escenario(plugin)
    vecino = crear(plugin, s, ctx, (6, 0), (6, 3), thickness=.2,
                   bulge=.3 if defecto == 'curva' else 0)
    if defecto != 'curva':
        registro = s.meta(vecino)
        if defecto == 'base_nula':
            registro['base'] = None
        else:
            registro['id'] = s.meta(muro)['id']
        modulo(plugin, 'architectural')._xdata(s.document.doc.modelspace(), vecino, registro)
    profundidad = s.history.depth
    with pytest.raises(ValueError):
        if defecto == 'curva':
            cotas(plugin).medir(ctx, vecino)
        else:
            datos(plugin, s, ctx, muro)
    assert s.history.depth == profundidad


def test_otro_nivel_no_impone_un_encuentro_falso(plugin):
    s, ctx, muro, _ = escenario(plugin)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(s.document)
    catalogo['levels'].append({'id': 'alta', 'name': 'Alta', 'elevation': 3})
    s.history.execute(niveles.StoreCatalog(catalogo))
    crear(plugin, s, ctx, (4.5, 0), (4.5, 2), thickness=.1,
          base=3, level_id='alta', level='Alta')
    cotas(plugin).aplicar(ctx, datos(plugin, s, ctx, muro), 'longitud', '4')
    assert s.meta(muro)['b'] == [4, 0]


def test_una_t_en_planta_alta_esta_unida_al_muro_pasante(plugin):
    s, ctx, muro, _ = escenario(plugin)
    t = modulo(plugin, 'transactions')
    a = modulo(plugin, 'architectural_v10')
    t.apply_architectural_change(ctx, a.edit_wall(muro, height=6))
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(s.document)
    catalogo['levels'].append({'id': 'alta', 'name': 'Alta', 'elevation': 3})
    s.history.execute(niveles.StoreCatalog(catalogo))
    crear(plugin, s, ctx, (4.5, 0), (4.5, 2), thickness=.1,
          base=3, level_id='alta', level='Alta')
    d = datos(plugin, s, ctx, muro)
    profundidad = s.history.depth
    with pytest.raises(ValueError, match='encuentro'):
        cotas(plugin).aplicar(ctx, d, 'longitud', '4')
    assert s.history.depth == profundidad and s.meta(muro)['b'] == [6, 0]
    cotas(plugin).aplicar(ctx, d, 'longitud', '7')
    assert s.meta(muro)['b'] == [7, 0]


def test_muros_superpuestos_sin_solape_vertical_no_crean_enlaces(plugin):
    api = modulo(plugin, 'cotas_muro_modelo')
    registros = [
        {'id': 'bajo', 'a': [0, 0], 'b': [6, 0], 'thickness': .2,
         'base': 0, 'height': 3, 'reference': 'eje'},
        {'id': 'alto', 'a': [3, 0], 'b': [3, 2], 'thickness': .2,
         'base': 3, 'height': 3, 'reference': 'eje'},
    ]
    assert not api._enlaces(registros)
    registros[0]['height'] = 6
    assert frozenset(('bajo', 'alto')) in api._enlaces(registros)


def test_vecino_pasante_no_pierde_contactos_al_girar_su_esquina(plugin):
    s, ctx, muro, _ = escenario(plugin)
    crear(plugin, s, ctx, (6, 0), (6, 4), thickness=.2, height=6)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(s.document)
    catalogo['levels'].append({'id': 'alta', 'name': 'Alta', 'elevation': 3})
    s.history.execute(niveles.StoreCatalog(catalogo))
    crear(plugin, s, ctx, (6, 2), (4, 2), thickness=.1,
          base=3, level_id='alta', level='Alta')
    d = datos(plugin, s, ctx, muro)
    profundidad = s.history.depth
    with pytest.raises(ValueError, match='encuentro'):
        cotas(plugin).aplicar(ctx, d, 'longitud', '7')
    assert s.history.depth == profundidad and s.meta(muro)['b'] == [6, 0]
