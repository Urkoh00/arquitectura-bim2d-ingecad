# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: editar guías conserva el modelo, la identidad de vista, las notas y el historial.
from copy import deepcopy
import math

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin
from tests.test_vistas_arq import _anclas, _detalles, _seccion, casa


def escenario(plugin, tipo='seccion', profundidad=2.0):
    sesion = casa(plugin)
    herramienta = sesion.tool('SECCIONARQ' if tipo == 'seccion' else 'ALZADOARQ')
    herramienta.profundidad = profundidad
    for punto in ((-1, 2), (7, 2), (3, 3), (12, 0)):
        herramienta.on_point(punto)
    ancla, datos = _anclas(sesion)[0]
    return sesion, herramienta.ctx, ancla, datos


def editar(sesion, contexto, ancla, **valores):
    return modulo(sesion.plugin, 'vistas_edicion').aplicar(contexto, ancla, valores)


@pytest.mark.parametrize('tipo', ['seccion', 'alzado'])
def test_guia_persistente_separada_del_dibujo_y_no_imprimible(plugin, tipo):
    sesion, _contexto, ancla, datos = escenario(plugin, tipo)
    guias = _detalles(sesion, datos['id'], 'guia')
    assert len(guias) == 1
    assert list(guias[0].get_points('xy')) == [(-1, 2), (7, 2)]
    assert not sesion.document.doc.layers.get(guias[0].dxf.layer).dxf.plot
    papel = list(sesion.document.doc.groups.get('ARQVISTA_' + datos['id']))
    planta = list(sesion.document.doc.groups.get('ARQGUIA_' + datos['id']))
    assert ancla in papel and guias[0] in planta
    assert not set(papel).intersection(planta)
    assert all(sesion.meta(e)['role'] != 'marca' for e in papel if e is not ancla)


def test_editar_profundidad_y_nombre_conserva_id_notas_modelo_y_un_deshacer(plugin):
    sesion, contexto, ancla, datos = escenario(plugin)
    intercambio = modulo(plugin, 'exchange')
    modelo = intercambio.build(sesion.document.doc)
    antes = deepcopy(sesion.meta(ancla))
    nota = sesion.document.doc.modelspace().add_text('Nota independiente', dxfattribs={'insert': (12, 5)})
    historial = sesion.history.depth
    editar(sesion, contexto, ancla, accion='editar', nombre='Corte patio', profundidad='160 cm')
    actual = sesion.meta(ancla)
    assert actual['id'] == datos['id'] and actual['nombre'] == 'Corte patio'
    assert actual['profundidad'] == pytest.approx(1.6)
    assert sesion.history.depth == historial + 1 and nota.is_alive
    assert intercambio.build(sesion.document.doc) == modelo
    sesion.history.undo()
    assert sesion.meta(ancla) == antes and nota.is_alive
    sesion.history.redo()
    assert sesion.meta(ancla) == actual and nota.is_alive


def test_invertir_mirada_y_mover_extremo_no_mueven_el_dibujo(plugin):
    sesion, contexto, ancla, datos = escenario(plugin)
    estado = modulo(plugin, 'vistas_estado')
    inicial = estado.camara(datos)
    editar(sesion, contexto, ancla, accion='invertir')
    actual = sesion.meta(ancla)
    invertida = estado.camara(actual)
    assert invertida.d == tuple(-v for v in inicial.d)
    assert actual['insert'] == datos['insert']
    editar(sesion, contexto, ancla, accion='editar', p=[0, 0], q=[4, 4])
    nueva = estado.camara(sesion.meta(ancla))
    assert nueva.d[0] > 0 and nueva.d[1] < 0
    assert sesion.meta(ancla)['insert'] == datos['insert']


def test_profundidad_oblicua_se_mide_normal_y_agarres_no_cambian_metadatos(plugin):
    sesion, contexto, ancla, datos = escenario(plugin)
    angulo = math.radians(30)
    editar(sesion, contexto, ancla, accion='editar', p=[0, 0], q=[5 * math.cos(angulo), 5 * math.sin(angulo)])
    guia = _detalles(sesion, datos['id'], 'guia')[0]
    manejador = sesion.plugin.grip_handlers['LWPOLYLINE']
    agarres = manejador.grips(guia)
    profundidad = next((i, g) for i, g in enumerate(agarres) if g[2] == 'arq_vista_profundidad')
    camara = modulo(plugin, 'vistas_estado').camara(sesion.meta(ancla))
    medio = tuple(camara.p[i] + camara.u[i] * camara.largo / 2 for i in (0, 1))
    destino = tuple(medio[i] + camara.d[i] * 1.6 + camara.u[i] * 2 for i in (0, 1))
    original = deepcopy(sesion.meta(ancla))
    from core.actions import SnapshotCommand
    instantanea = SnapshotCommand([guia])
    assert manejador.move(guia, profundidad[0], profundidad[1][2], destino)
    assert sesion.meta(ancla) == original
    instantanea.undo(sesion.document)
    sesion.history.execute(manejador.drop(contexto, guia, profundidad[0], profundidad[1][2], destino))
    assert sesion.meta(ancla)['profundidad'] == pytest.approx(1.6)
    sesion.history.undo()
    assert sesion.meta(ancla) == original


@pytest.mark.parametrize('profundidad', [-1, 0, 'nan', 'inf', 'texto'])
def test_rechazo_no_cambia_historial_ni_geometria(plugin, profundidad):
    sesion, contexto, ancla, _datos = escenario(plugin)
    antes = deepcopy(sesion.meta(ancla))
    historial = sesion.history.depth
    with pytest.raises(ValueError):
        editar(sesion, contexto, ancla, accion='editar', profundidad=profundidad)
    assert sesion.meta(ancla) == antes and sesion.history.depth == historial


def test_grupos_deshacer_creacion_y_todo_sin_limite_ficticio(plugin):
    sesion, contexto, ancla, datos = escenario(plugin)
    editar(sesion, contexto, ancla, accion='editar', profundidad='Todo')
    assert sesion.meta(ancla)['profundidad'] is None
    assert not _detalles(sesion, datos['id'], 'guia_limite')
    sesion.history.undo()
    assert sesion.meta(ancla)['profundidad'] == 2
    sesion.history.undo()
    assert not _anclas(sesion)
    assert 'ARQVISTA_' + datos['id'] not in sesion.document.doc.groups
    assert 'ARQGUIA_' + datos['id'] not in sesion.document.doc.groups


def test_capa_bloqueada_o_identidad_duplicada_impiden_edicion(plugin):
    sesion, contexto, ancla, datos = escenario(plugin)
    guia = _detalles(sesion, datos['id'], 'guia')[0]
    sesion.document.doc.layers.get(guia.dxf.layer).lock()
    with pytest.raises(ValueError, match='bloquead'):
        editar(sesion, contexto, ancla, accion='editar', profundidad=1)
    assert sesion.plugin.grip_handlers['LWPOLYLINE'].grips(guia) == []
    sesion.document.doc.layers.get(guia.dxf.layer).unlock()
    copia = ancla.copy()
    sesion.document.doc.modelspace().add_entity(copia)
    with pytest.raises(ValueError, match='identidad'):
        editar(sesion, contexto, ancla, accion='invertir')


def test_mover_guia_nativamente_actualiza_la_vista_en_el_mismo_deshacer(plugin):
    from core.actions import TransformCommand
    from core.commands import register_reactor, unregister_reactors
    from ezdxf.math import Matrix44

    sesion, _contexto, ancla, datos = escenario(plugin)
    reactor = modulo(plugin, 'vistas_reactor').GuiasReactor()
    antes = deepcopy(sesion.meta(ancla))
    grupo = list(sesion.document.doc.groups.get('ARQGUIA_' + datos['id']))
    historial = sesion.history.depth
    register_reactor(reactor, 'prueba_guias')
    try:
        sesion.history.execute(TransformCommand('MOVE', grupo, Matrix44.translate(2, 1, 0)))
        despues = deepcopy(sesion.meta(ancla))
        assert despues['p'] == [1, 3] and despues['q'] == [9, 3]
        assert despues['insert'] == antes['insert']
        assert sesion.history.depth == historial + 1
        sesion.history.undo()
        assert sesion.meta(ancla) == antes
        sesion.history.redo()
        assert sesion.meta(ancla) == despues
    finally:
        unregister_reactors('prueba_guias')


def test_mover_dibujo_no_mueve_guia_y_borrar_vista_no_deja_marcas_huerfanas(plugin):
    from core.actions import EraseCommand, TransformCommand
    from core.commands import register_reactor, unregister_reactors
    from ezdxf.math import Matrix44

    sesion, contexto, ancla, datos = escenario(plugin)
    reactor = modulo(plugin, 'vistas_reactor').GuiasReactor()
    register_reactor(reactor, 'prueba_guias')
    try:
        papel = list(sesion.document.doc.groups.get('ARQVISTA_' + datos['id']))
        sesion.history.execute(TransformCommand('MOVE', papel, Matrix44.translate(4, 0, 0)))
        assert list(_detalles(sesion, datos['id'], 'guia')[0].get_points('xy')) == [(-1, 2), (7, 2)]
        modulo(plugin, 'vistas_arq').actualizar(contexto)
        assert sesion.meta(ancla)['insert'] == [16, 0]
        papel = list(sesion.document.doc.groups.get('ARQVISTA_' + datos['id']))
        sesion.history.execute(EraseCommand(papel))
        assert not _detalles(sesion, datos['id'])
        assert 'ARQGUIA_' + datos['id'] not in sesion.document.doc.groups
        sesion.history.undo()
        assert _anclas(sesion) and _detalles(sesion, datos['id'], 'guia')
        sesion.history.redo()
        assert not _anclas(sesion) and not _detalles(sesion, datos['id'])
    finally:
        unregister_reactors('prueba_guias')


@pytest.mark.parametrize('matriz', ['giro', 'espejo', 'escala'])
def test_transformar_guia_conserva_mirada_recorte_e_historial(plugin, matriz):
    from core.actions import TransformCommand
    from core.commands import register_reactor, unregister_reactors
    from ezdxf.math import Matrix44

    sesion, _contexto, ancla, datos = escenario(plugin)
    transformaciones = {'giro': Matrix44.z_rotate(math.pi / 6),
                       'espejo': Matrix44.scale(-1, 1, 1), 'escala': Matrix44.scale(2)}
    transformacion = transformaciones[matriz]
    grupo = list(sesion.document.doc.groups.get('ARQGUIA_' + datos['id']))
    anterior = deepcopy(sesion.meta(ancla))
    register_reactor(modulo(plugin, 'vistas_reactor').GuiasReactor(), 'prueba_guias')
    try:
        sesion.history.execute(TransformCommand('transformar', grupo, transformacion))
        posterior = deepcopy(sesion.meta(ancla))
        assert posterior['p'] == pytest.approx(tuple(transformacion.transform((*datos['p'], 0)))[:2])
        assert posterior['q'] == pytest.approx(tuple(transformacion.transform((*datos['q'], 0)))[:2])
        assert posterior['profundidad'] == pytest.approx(4 if matriz == 'escala' else 2)
        assert posterior['insert'] == anterior['insert'] and posterior['id'] == anterior['id']
        sesion.history.undo()
        assert sesion.meta(ancla) == anterior
        sesion.history.redo()
        assert sesion.meta(ancla) == posterior
    finally:
        unregister_reactors('prueba_guias')


def test_guia_por_cara_rechaza_move_nativo_sin_perder_vinculo(plugin):
    from core.actions import TransformCommand
    from core.commands import register_reactor, unregister_reactors
    from ezdxf.math import Matrix44
    from tests.test_usabilidad4_alzado_cara import caso, crear

    sesion, _muro, spec = caso(plugin)
    ancla = crear(sesion, spec)
    anterior = deepcopy(sesion.meta(ancla))
    grupo = list(sesion.document.doc.groups.get('ARQGUIA_' + anterior['id']))
    geometria = list(_detalles(sesion, anterior['id'], 'guia')[0].get_points('xy'))
    register_reactor(modulo(plugin, 'vistas_reactor').GuiasReactor(), 'prueba_guias')
    try:
        sesion.history.execute(TransformCommand('MOVE', grupo, Matrix44.translate(2, 1, 0)))
        assert sesion.meta(ancla) == anterior
        assert list(_detalles(sesion, anterior['id'], 'guia')[0].get_points('xy')) == geometria
        assert 'cara de muro' in sesion.document._arq_aviso_guias
        sesion.history.undo()
        assert sesion.meta(ancla) == anterior
        sesion.history.redo()
        assert list(_detalles(sesion, anterior['id'], 'guia')[0].get_points('xy')) == geometria
    finally:
        unregister_reactors('prueba_guias')


def test_previsualizar_linea_y_colocacion_no_reconstruye_modelo_por_movimiento(plugin, monkeypatch):
    sesion = casa(plugin)
    herramienta = sesion.tool('SECCIONARQ')
    herramienta.profundidad = 2
    herramienta.on_point((-1, 2))
    herramienta.on_point((7, 2))
    assert herramienta.overlay((3, 3))['chosen']
    herramienta.on_point((3, 3))
    assert herramienta.preview_segments((12, 0))
    modulo_vistas = modulo(plugin, 'vistas_arq')

    def prohibido(*_args, **_kwargs):
        raise AssertionError('La previsualización no debe reconstruir el modelo')

    monkeypatch.setattr(modulo_vistas, 'calcular', prohibido)
    for i in range(50):
        assert herramienta.overlay((12 + i, 0))['chosen']
        assert herramienta.preview_segments((12 + i, 0))
    assert not _anclas(sesion)


@pytest.mark.parametrize('valor', [1.5, True, 0, 'nan'])
def test_mirada_invalida_no_se_redondea_ni_se_adivina(plugin, valor):
    sesion, contexto, ancla, _datos = escenario(plugin)
    anterior = deepcopy(sesion.meta(ancla))
    with pytest.raises(ValueError):
        editar(sesion, contexto, ancla, accion='editar', mirada=valor)
    assert sesion.meta(ancla) == anterior


def test_guardar_reabrir_conserva_guia_y_recorte(plugin, tmp_path):
    import ezdxf

    sesion, contexto, ancla, datos = escenario(plugin)
    editar(sesion, contexto, ancla, accion='editar', profundidad=1.6)
    archivo = tmp_path / 'guia.dxf'
    sesion.document.doc.saveas(archivo)
    dibujo = ezdxf.readfile(archivo)
    nueva, = modulo(plugin, 'vistas_arq').vistas(dibujo)
    assert nueva[1]['id'] == datos['id'] and nueva[1]['profundidad'] == 1.6
    assert len(dibujo.groups.get('ARQGUIA_' + datos['id'])) > 1
    assert not dibujo.layers.get('ARQ-VISTA-GUIAS').dxf.plot


def test_fallo_al_regenerar_restaura_grupos_notas_y_metadatos(plugin, monkeypatch):
    sesion, contexto, ancla, datos = escenario(plugin)
    dibujo = sesion.document.doc
    anterior = deepcopy(sesion.meta(ancla))
    grupos = {nombre: list(dibujo.groups.get(nombre)) for nombre in
              ('ARQVISTA_' + datos['id'], 'ARQGUIA_' + datos['id'])}
    nota = dibujo.modelspace().add_text('Nota independiente')
    historial = sesion.history.depth

    def fallo(*_args):
        raise RuntimeError('Fallo de dibujo simulado')

    monkeypatch.setattr(modulo(plugin, 'vistas_arq').VistaArq, '_guia', fallo)
    with pytest.raises(RuntimeError, match='simulado'):
        editar(sesion, contexto, ancla, accion='editar', profundidad=1)
    assert sesion.meta(ancla) == anterior and nota.is_alive
    assert sesion.history.depth == historial
    assert {nombre: list(dibujo.groups.get(nombre)) for nombre in grupos} == grupos


def test_marcas_se_escalan_en_papel_sin_modificar_modelo(plugin):
    sesion, contexto, ancla, datos = escenario(plugin)
    parametros = modulo(plugin, 'parameters_arq')
    textos = lambda: [e.dxf.height for e in _detalles(sesion, datos['id'], 'marca')
                      if e.dxftype() == 'TEXT']
    altura_inicial = textos()
    catalogo = parametros.load_defaults(sesion.document)
    catalogo['general']['escala'] = 25
    sesion.history.execute(parametros.SetArchitecturalDefaults(catalogo))
    anterior = modulo(plugin, 'exchange').build(sesion.document.doc)
    modulo(plugin, 'vistas_arq').actualizar(contexto)
    assert textos() == pytest.approx([.5 * alto for alto in altura_inicial])
    assert modulo(plugin, 'exchange').build(sesion.document.doc) == anterior


def test_borrar_solo_guia_no_deja_vista_sin_control(plugin):
    from core.actions import EraseCommand
    from core.commands import register_reactor, unregister_reactors

    sesion, _contexto, ancla, datos = escenario(plugin)
    guia, = _detalles(sesion, datos['id'], 'guia')
    register_reactor(modulo(plugin, 'vistas_reactor').GuiasReactor(), 'prueba_guias')
    try:
        sesion.history.execute(EraseCommand([guia]))
        assert _anclas(sesion) and _detalles(sesion, datos['id'], 'guia') == [guia]
        assert 'para borrar la vista' in sesion.document._arq_aviso_guias
        sesion.history.undo()
        assert _detalles(sesion, datos['id'], 'guia') == [guia]
        sesion.history.redo()
        assert _detalles(sesion, datos['id'], 'guia') == [guia]
    finally:
        unregister_reactors('prueba_guias')


def test_representacion_pendiente_se_diagnostica_sin_cambiar_la_huella(plugin):
    sesion, contexto, ancla, datos = escenario(plugin)
    anteriores = deepcopy(datos)
    anteriores['version'] -= 1
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), ancla, anteriores)
    estado = modulo(plugin, 'vistas_estado').estado(sesion.document.doc, anteriores)
    assert estado['estado'] == 'obsoleta'
    assert estado['input_fingerprint'] == anteriores['input_fingerprint']
    modulo(plugin, 'vistas_arq').actualizar(contexto, solo_obsoletas=True)
    assert modulo(plugin, 'vistas_estado').estado(sesion.document.doc, sesion.meta(ancla))['estado'] == 'al día'
    assert sesion.meta(ancla)['id'] == anteriores['id']


def test_seleccionar_grupo_no_duplica_agarres_de_flechas_y_rotulos(plugin):
    sesion, _contexto, _ancla, datos = escenario(plugin)
    grupo = list(sesion.document.doc.groups.get('ARQGUIA_' + datos['id']))
    agarres = []
    for entidad in grupo:
        assert entidad.dxftype() in sesion.plugin.grip_handlers
        propios = sesion.plugin.grip_handlers[entidad.dxftype()].grips(entidad)
        assert propios is not None
        agarres.extend(propios)
    assert len(agarres) == 5
    texto = sesion.document.doc.modelspace().add_text('Texto CAD independiente')
    assert sesion.plugin.grip_handlers['TEXT'].grips(texto) is None
