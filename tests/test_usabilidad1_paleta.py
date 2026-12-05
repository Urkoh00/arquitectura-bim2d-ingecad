# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: paleta pública de muros y huecos, sin duplicar grupos ni permitir cambios parciales.
import copy

from tests.test_r12_conversion import module
from tests.test_usabilidad1_agarres import escenario

pytest_plugins = ['tests.test_ingecad_integration']


def filas(plugin, contexto, seleccion):
    secciones = plugin.properties_sections(contexto, seleccion)
    assert len(secciones) == 1
    return {fila.label: fila for fila in secciones[0][1]}


def test_grupo_completo_se_edita_una_vez_y_un_deshacer(plugin):
    sesion, contexto, muro, _vano = escenario(plugin)
    grupo = next(g for _nombre, g in sesion.document.doc.groups
                 if muro.dxf.handle in {e.dxf.handle for e in g})
    fuentes = module(sesion, 'paleta_arq').fuentes(contexto, list(grupo))
    assert fuentes == [muro]
    tabla = filas(plugin, contexto, list(grupo))
    assert tabla['Longitud (m)'].get(muro) == 6
    tabla['Longitud (m)'].apply(8)
    assert sesion.meta(muro)['b'] == [8, 0]
    sesion.history.undo()
    assert sesion.meta(muro)['b'] == [6, 0]


def test_centro_y_de_paleta_traslada_tambien_la_puerta(plugin):
    sesion, contexto, muro, vano = escenario(plugin)
    tabla = filas(plugin, contexto, [muro])
    tabla['Centro Y (m)'].apply(2)
    assert sesion.meta(muro)['a'] == [0, 2]
    assert min(p[1] for p in vano.get_points('xy')) > 1
    sesion.history.undo()
    assert sesion.meta(muro)['a'] == [0, 0]


def test_largo_invalido_de_paleta_no_toca_modelo(plugin):
    sesion, contexto, muro, vano = escenario(plugin)
    antes = copy.deepcopy(sesion.meta(muro)), copy.deepcopy(sesion.meta(vano))
    tabla = filas(plugin, contexto, [muro])
    for valor in (-1, 0, 1, float('inf')):
        assert tabla['Longitud (m)'].apply(valor) is False
        assert (sesion.meta(muro), sesion.meta(vano)) == antes


def test_paleta_no_aparece_sobre_entidades_ajenas_o_mezcladas(plugin):
    sesion, contexto, muro, _vano = escenario(plugin)
    linea = sesion.document.doc.modelspace().add_line((10, 0), (11, 0))
    assert plugin.properties_sections(contexto, [linea]) == []
    assert plugin.properties_sections(contexto, [linea, muro]) == []


def test_puerta_conserva_modelo_y_cerco_al_cambiar_posicion(plugin):
    sesion, contexto, _muro, vano = escenario(plugin)
    antes = copy.deepcopy(sesion.meta(vano))
    tabla = filas(plugin, contexto, [vano])
    assert tabla['Posición en muro (m)'].apply(3)
    despues = sesion.meta(vano)
    assert despues['offset'] == 3
    for clave in ('id', 'wall_id', 'frame_depth', 'trim_width', 'width', 'side', 'hinge'):
        assert despues.get(clave) == antes.get(clave)
    sesion.history.undo()
    assert sesion.meta(vano) == antes


def test_propiedades_comunes_se_aplican_atomicas(plugin):
    sesion, contexto, muro, _vano = escenario(plugin)
    arquitectura = module(sesion, 'architectural_v10')
    segundo = arquitectura.create_wall((0, 5), (1, 5), .2, 3, 0, 'eje')
    module(sesion, 'transactions').apply_architectural_change(contexto, segundo)
    tabla = filas(plugin, contexto, [muro, segundo.entity])
    assert tabla['Nombre'].apply('Partición revisada')
    assert sesion.meta(muro)['name'] == sesion.meta(segundo.entity)['name']
    sesion.history.undo()
    assert sesion.meta(muro).get('name') != 'Partición revisada'


def test_altura_derivada_y_espesor_de_tipo_no_se_sobrescriben(plugin):
    sesion, contexto, muro, _vano = escenario(plugin)
    datos = sesion.meta(muro)
    datos.update(height_constraint='between_levels', layers=[[.2, 'Fábrica']])
    module(sesion, 'architectural')._xdata(sesion.document.doc.modelspace(), muro, datos)
    tabla = filas(plugin, contexto, [muro])
    assert tabla['Altura (m)'].kind == 'ro'
    assert tabla['Altura (m)'].apply is None
    assert tabla['Espesor (m)'].apply is None


def test_un_elemento_invalido_impide_cambiar_toda_la_seleccion(plugin):
    sesion, contexto, muro, _vano = escenario(plugin)
    arquitectura = module(sesion, 'architectural_v10')
    segundo = arquitectura.create_wall((0, 5), (1, 5), .2, 3, 0, 'eje')
    module(sesion, 'transactions').apply_architectural_change(contexto, segundo)
    antes = copy.deepcopy(sesion.meta(segundo.entity)), copy.deepcopy(sesion.meta(muro))
    tabla = filas(plugin, contexto, [segundo.entity, muro])
    assert tabla['Longitud (m)'].apply(1.5) is False
    assert (sesion.meta(segundo.entity), sesion.meta(muro)) == antes


def test_planos_no_ofrece_datos_termicos_ni_cambia_el_modelo(plugin, monkeypatch):
    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    sesion, contexto, muro, vano = escenario(plugin)
    antes = copy.deepcopy(sesion.meta(muro)), copy.deepcopy(sesion.meta(vano))
    muros = filas(plugin, contexto, [muro])
    puertas = filas(plugin, contexto, [vano])
    assert {'Longitud (m)', 'Espesor (m)', 'Altura (m)'} <= set(muros)
    assert {'Posición en muro (m)', 'Antepecho (m)'} <= set(puertas)
    assert not any('he_' in nombre.lower() or 'térmic' in nombre.lower()
                   for nombre in [*muros, *puertas])
    assert (sesion.meta(muro), sesion.meta(vano)) == antes


def test_carpinteria_huerfana_se_informa_sin_romper_la_paleta(plugin):
    sesion, contexto, muro, vano = escenario(plugin)
    sesion.document.doc.modelspace().unlink_entity(muro)
    tabla = filas(plugin, contexto, [vano])
    assert tabla['Aviso'].kind == 'ro'
    assert 'anfitrión' in tabla['Aviso'].get(vano)
    assert tabla['Aviso'].apply is None
