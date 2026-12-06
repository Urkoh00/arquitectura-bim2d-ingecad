# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: frentes pasantes, maleteros, recintos y regeneración transaccional del armario.
from copy import deepcopy
from types import SimpleNamespace

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.aceptacion_planos2d import cargar_perfil
from tests.aceptacion_planos2d import estado as estado_r40
from tests.escenarios_r27 import modulo
from tests.test_r27_creacion_texto import responder
from tests.test_wall_tools import Session

plugin = anfitrion.plugin
reactor_on = anfitrion.reactor_on


def estado(_plugin, documento):
    cargar_perfil()
    return estado_r40(SimpleNamespace(document=documento))


def muro(sesion, a=(0, 0), b=(2.4, 0)):
    cambio = modulo(sesion.plugin, 'architectural_v10').create_wall(
        a, b, 0.1, height=3.0, wall_category='particion')
    modulo(sesion.plugin, 'transactions').apply_architectural_change(sesion.tool('MURO').ctx, cambio)
    return cambio.entity


def insertar(sesion, punto=(1.2, 0.05), **opciones):
    herramienta = sesion.tool('ARMARIOBIM')
    herramienta.values.update(opciones)
    herramienta.on_point(punto)
    herramienta.on_enter()
    return herramienta


def registros(sesion):
    return [sesion.meta(e) for e in sesion.document.doc.modelspace()
            if (sesion.meta(e) or {}).get('kind') == 'opening']


def comprobar_un_paso(sesion, accion):
    antes = estado(sesion.plugin, sesion.document)
    profundidad = sesion.history.depth
    accion()
    assert sesion.history.depth == profundidad + 1, sesion.out
    despues = estado(sesion.plugin, sesion.document)
    sesion.history.undo()
    assert estado(sesion.plugin, sesion.document) == antes
    sesion.history.redo()
    assert estado(sesion.plugin, sesion.document) == despues


@pytest.mark.parametrize('ancho,par,hojas', [(2.4, False, 6), (2.0, True, 4)])
def test_frente_llena_el_tabique_y_se_reparte_sin_resto(plugin, ancho, par, hojas):
    sesion = Session(plugin)
    anfitrion = muro(sesion, b=(ancho, 0))
    comprobar_un_paso(sesion, lambda: insertar(sesion, (ancho / 2, 0.05), forzar_par=par))
    registro, = registros(sesion)
    assert registro['cabinet_mode'] == 'tabique'
    assert registro['offset'] == pytest.approx(0)
    assert registro['width'] == pytest.approx(ancho)
    assert registro['leaves'] == hojas
    geometria = modulo(plugin, 'geom.junctions').walls_from_records([(sesion.meta(anfitrion)['id'], sesion.meta(anfitrion))])[0]
    C = modulo(plugin, 'cabinets')
    assert all(f['width'] == pytest.approx(ancho / hojas) for f in C.fronts(geometria, registro))
    assert modulo(plugin, 'openings').cut_band(geometria, registro) == (geometria.lo, geometria.hi)


@pytest.mark.parametrize('ancho,par', [(0.3, False), (0.7, True)])
def test_no_cabe_una_hoja_no_cambia_el_dibujo(plugin, ancho, par):
    sesion = Session(plugin)
    muro(sesion, b=(ancho, 0))
    antes = estado(plugin, sesion.document)
    profundidad = sesion.history.depth
    insertar(sesion, (ancho / 2, 0.05), forzar_par=par)
    assert not registros(sesion)
    assert sesion.history.depth == profundidad
    assert estado(plugin, sesion.document) == antes
    assert any('No cabe' in linea for linea in sesion.out)


@pytest.mark.parametrize('clic,offset', [(0.2, 0), (2.2, 1.4)])
def test_longitud_maxima_conserva_mochetas_y_ancla_al_extremo_pulsado(plugin, clic, offset):
    sesion = Session(plugin)
    muro(sesion)
    insertar(sesion, (clic, 0.05), tramo_armario='maxima', longitud_maxima=1.0)
    registro, = registros(sesion)
    assert registro['width'] == pytest.approx(1.0)
    assert registro['offset'] == pytest.approx(offset)
    assert registro['leaves'] == 2


def test_tope_mayor_que_tramo_no_deja_resto_y_se_conserva_entre_inserciones(plugin):
    sesion = Session(plugin)
    muro(sesion)
    insertar(sesion, tramo_armario='maxima', longitud_maxima=4.0, tamano_hoja=0.6)
    assert registros(sesion)[0]['width'] == pytest.approx(2.4)
    siguiente = sesion.tool('ARMARIOBIM')
    assert siguiente.values['longitud_maxima'] == 4.0
    assert siguiente.values['tamano_hoja'] == 0.6


@pytest.mark.parametrize('maletero', [False, True])
def test_maletero_comparte_piezas_alzado_contrato_y_volumen(plugin, maletero):
    sesion = Session(plugin)
    anfitrion = muro(sesion)
    insertar(sesion, maletero=maletero)
    registro, = registros(sesion)
    OP = modulo(plugin, 'openings')
    geometria = modulo(plugin, 'geom.junctions').walls_from_records([(sesion.meta(anfitrion)['id'], sesion.meta(anfitrion))])[0]
    piezas = OP.carpentry_parts(geometria, registro, 0)
    assert len([p for p in piezas if p['role'] == 'leaf']) == (12 if maletero else 6)
    contrato = modulo(plugin, 'exchange').build(sesion.document.doc)
    frentes = [e for e in contrato['elements'] if e['id'] == registro['id']]
    assert len(frentes) == 1
    volumen = sum((b-a)*(d-c)*(z1-z0) for p in piezas for a,b,c,d,z0,z1 in p.get('boxes', [p['box']]))
    assert frentes[0]['volume'] == pytest.approx(volumen)
    assert registro['height'] == pytest.approx(3.0 if maletero else 2.1)
    unidad = next(modulo(plugin, 'memoria_carpinteria').unidades(geometria, registro))
    assert unidad['definicion']['maletero'] == maletero
    hojas = [p for p in unidad['medidas']['plantillas'] if p['role'] == 'leaf']
    assert len(hojas) == (2 if maletero else 1)
    assert any(p['name'].startswith('Maletero') for p in piezas) == maletero
    assert len([e for e in contrato['elements'] if e['id'] == registro['id'] + '-cuerpo']) == 1


@pytest.mark.parametrize('orden', ['ARMARIOBIM', '-ARMARIOBIM'])
def test_ficha_y_linea_comparten_opciones(plugin, orden):
    sesion = Session(plugin)
    muro(sesion)
    herramienta = sesion.tool(orden)
    if orden.startswith('-'):
        responder(herramienta, {'maletero': 'si', 'operation': 'Abatible'})
    else:
        herramienta.values.update(maletero=True, operation='SWINGING')
    herramienta.on_point((1.2, 0.05))
    registro, = registros(sesion)
    assert registro['maletero']
    assert registro['operation'] == 'SWINGING'


def test_alargar_y_mover_recalcula_hojas_y_conserva_identidad(plugin, reactor_on):
    from core import actions

    sesion = Session(plugin)
    anfitrion = muro(sesion)
    insertar(sesion, maletero=True)
    identidad = registros(sesion)[0]['id']

    def alargar():
        herramienta = sesion.tool('ESTIRAMURO')
        herramienta.on_point((2.3, 0.05))
        herramienta.on_point((3.2, 0))
        herramienta.on_enter()
        assert registros(sesion)[0]['leaves'] == 8
        assert registros(sesion)[0]['width'] == pytest.approx(3.2)

    comprobar_un_paso(sesion, alargar)
    comprobar_un_paso(sesion, lambda: sesion.history.execute(actions.move_entities([anfitrion], 0, 1)))
    assert registros(sesion)[0]['id'] == identidad


def test_tabla_y_modificar_seleccion_comparten_edicion_y_un_deshacer(plugin, monkeypatch):
    sesion = Session(plugin)
    muro(sesion)
    insertar(sesion)
    entidad = next(e for e in sesion.document.doc.modelspace() if (sesion.meta(e) or {}).get('cabinet'))
    identidad = sesion.meta(entidad)['id']
    C = modulo(plugin, 'cabinets')
    comprobar_un_paso(sesion, lambda: C.aplicar_tabla(sesion.tool('MURO').ctx, [
        (entidad, {'operation': 'SWINGING', 'maletero': True, 'altura_division': 2.1})]))
    assert sesion.meta(entidad)['maletero']
    assert sesion.meta(entidad)['height'] == 3.0
    assert sesion.meta(entidad)['operation'] == 'SWINGING'
    monkeypatch.setattr(sesion.services, 'selected_entities', lambda: [entidad], raising=False)

    def quitar():
        herramienta = sesion.tool('-ARMARIOBIM')
        responder(herramienta, {'accion_armario': 'modificar', 'maletero': 'no', 'operation': 'Corredera'})

    comprobar_un_paso(sesion, quitar)
    assert not sesion.meta(entidad)['maletero']
    assert sesion.meta(entidad)['height'] == 2.1
    assert sesion.meta(entidad)['id'] == identidad


def test_maletero_invalido_rechaza_la_edicion_completa(plugin):
    sesion = Session(plugin)
    muro(sesion)
    insertar(sesion)
    entidad = next(e for e in sesion.document.doc.modelspace() if (sesion.meta(e) or {}).get('cabinet'))
    antes = estado(plugin, sesion.document)
    profundidad = sesion.history.depth
    with pytest.raises(ValueError, match='división'):
        modulo(plugin, 'cabinets').aplicar_tabla(sesion.tool('MURO').ctx, [
            (entidad, {'maletero': True, 'altura_division': 4.0})])
    assert sesion.history.depth == profundidad
    assert estado(plugin, sesion.document) == antes


def test_tabique_de_ayuda_delimita_el_frente_y_su_borrado_lo_actualiza(plugin, reactor_on):
    from core.actions import EraseCommand

    sesion = Session(plugin)
    muro(sesion, b=(4, 0))
    ayuda = muro(sesion, (2.05, 0), (2.05, 1))
    insertar(sesion, (1, 0.05))
    registro, = registros(sesion)
    assert registro['width'] == pytest.approx(2.0)
    assert registro['leaves'] == 5

    def borrar():
        sesion.history.execute(EraseCommand([ayuda]))
        nuevo, = registros(sesion)
        assert nuevo['id'] == registro['id']
        assert nuevo['width'] == pytest.approx(4.0)
        assert nuevo['leaves'] == 10

    comprobar_un_paso(sesion, borrar)


def test_guardar_abrir_conserva_definicion_del_maletero_y_sus_tipos(plugin, tmp_path):
    from core.document import Document

    sesion = Session(plugin)
    entidad = muro(sesion)
    insertar(sesion, maletero=True)
    antes, = registros(sesion)
    ruta = tmp_path / 'armario_sintetico.dxf'
    sesion.document.save_as(ruta)
    recuperado = Document.load(ruta)
    arquitectura = modulo(plugin, 'architectural')
    despues = next(arquitectura.metadata(e) for e in recuperado.doc.modelspace()
                   if (arquitectura.metadata(e) or {}).get('cabinet'))
    assert despues == antes
    geometria = modulo(plugin, 'geom.junctions').walls_from_records([(sesion.meta(entidad)['id'], sesion.meta(entidad))])[0]
    memoria = modulo(plugin, 'memoria_carpinteria')
    con = next(memoria.unidades(geometria, antes))['definicion']
    sin = next(memoria.unidades(geometria, dict(antes, maletero=False)))['definicion']
    assert con != sin


def test_ficha_previsualiza_maletero_y_tabla_edita_las_mismas_opciones(plugin, monkeypatch):
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    sesion = Session(plugin)
    muro(sesion)
    insertar(sesion, maletero=True)
    entidad = next(e for e in sesion.document.doc.modelspace() if (sesion.meta(e) or {}).get('cabinet'))
    C = modulo(plugin, 'cabinets')
    ficha, leer = C.form(sesion.tool('MURO').ctx, sesion.meta(entidad))
    ficha.show()
    app.processEvents()
    assert not ficha._arq['preview'].error
    assert leer()['maletero']
    assert ficha._arq['tamano_hoja'].isEditable()
    ficha.close()
    tabla, respuestas = C.tabla_armarios(sesion.tool('MURO').ctx, [entidad])
    tabla._arq['filas'][0][2].setChecked(False)
    comprobar_un_paso(sesion, lambda: C.aplicar_tabla(sesion.tool('MURO').ctx, respuestas()))
    assert not sesion.meta(entidad)['maletero']
    tabla.close()


def test_maletero_llega_al_forjado_y_sigue_sus_cambios_en_un_deshacer(plugin):
    sesion = Session(plugin)
    muro(sesion)
    S = modulo(plugin, 'slabs')
    cambio = S.create([(-1,-1), (4,-1), (4,2), (-1,2)], top=2.8, thickness=0.2)
    transacciones = modulo(plugin, 'transactions')
    transacciones.apply_architectural_change(sesion.tool('MURO').ctx, cambio)
    insertar(sesion, maletero=True)
    assert registros(sesion)[0]['height'] == pytest.approx(2.6)

    def elevar():
        datos = S.read(cambio.entity)
        datos['base'] = 2.9
        transacciones.apply_architectural_change(sesion.tool('MURO').ctx, S.EditSlab(cambio.entity, datos))
        assert registros(sesion)[0]['height'] == pytest.approx(2.9)

    comprobar_un_paso(sesion, elevar)


def test_maletero_respeta_el_falso_techo_de_su_recinto_de_acceso(plugin):
    sesion = dormitorio(plugin)
    herramienta = sesion.tool('RECINTO')
    herramienta.height = 2.6
    herramienta.ceiling = True
    herramienta.on_point((4, 3))
    herramienta.on_enter()
    insertar(sesion, (2, 0.75), maletero=True)
    assert registros(sesion)[0]['height'] == pytest.approx(2.6)


def dormitorio(plugin):
    sesion = Session(plugin)
    for a,b in [((0,0),(6,0)),((6,0),(6,5)),((6,5),(0,5)),((0,5),(0,0)),
                ((1,0),(1,0.7)),((3.5,0),(3.5,0.7)),((1,0.7),(3.5,0.7))]:
        muro(sesion, a, b)
    return sesion


@pytest.mark.parametrize('criterio', ['computan', 'descuentan'])
def test_armario_y_dormitorio_son_un_recinto_con_ambos_criterios(plugin, criterio):
    sesion = dormitorio(plugin)
    parametros = modulo(plugin, 'parameters_arq')
    valores = parametros.load_defaults(sesion.document)
    valores['general']['armarios_superficie_util'] = criterio
    sesion.history.execute(parametros.SetArchitecturalDefaults(valores))
    insertar(sesion, (2, 0.75))
    recinto = sesion.tool('RECINTO')
    recinto.on_point((4, 3))
    recinto.on_point((2, 0.3))
    espacios = [sesion.meta(e) for e in sesion.document.doc.modelspace()
                if (sesion.meta(e) or {}).get('kind') == 'space']
    assert len(espacios) == 1, sesion.out
    filas, _totales = modulo(plugin, 'superficies').table(sesion.document.doc)
    assert len(filas) == 1
    area = filas[0]['useful']
    assert area > 26
    copia = deepcopy(valores)
    copia['general']['armarios_superficie_util'] = 'descuentan' if criterio == 'computan' else 'computan'
    sesion.history.execute(parametros.SetArchitecturalDefaults(copia))
    otras, _ = modulo(plugin, 'superficies').table(sesion.document.doc)
    diferencia = area - otras[0]['useful']
    assert diferencia > 0.5 if criterio == 'computan' else diferencia < -0.5
