# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: catálogo por ficha y texto, vista previa y paridad de la inserción.
import pytest

from tests.aceptacion_planos2d import Sesion, cargar_perfil, comprobar_deshacer, modulo
from tests import test_fichas

SPEC = cargar_perfil()
qt = test_fichas.qt


def test_bloque_ofrece_catalogo_real_y_clic_temprano_no_inserta():
    sesion = Sesion(SPEC)
    herramienta = sesion.herramienta('BLOQUE')
    herramienta.on_point((1, 2))
    assert not list(sesion.document.doc.modelspace())
    assert sesion.history.depth == 0
    herramienta.on_option('tipo inodoro')
    herramienta.on_option('ancho 0.5')
    herramienta.on_option('fondo 0.8')
    herramienta.on_option('giro 37')
    assert herramienta.preview_segments((1, 2))
    assert not list(sesion.document.doc.modelspace())
    comprobar_deshacer(sesion, lambda: herramienta.on_point((1, 2)))
    entidad = next(e for e in sesion.document.doc.modelspace() if e.dxftype() == 'INSERT')
    datos = sesion.datos(entidad)
    assert datos['furniture_type'] == 'inodoro'
    assert datos['width'] == 0.5 and datos['depth'] == 0.8 and datos['rotation'] == 37


def test_guion_nunca_abre_ficha_y_comparte_definicion(monkeypatch):
    sesion = Sesion(SPEC)

    def prohibido(*args):
        pytest.fail('La variante textual abrió una ficha')

    monkeypatch.setattr(modulo('muebles_ficha'), 'formulario', prohibido)
    herramienta = sesion.herramienta('-BLOQUE')
    for respuesta in ('tipo encimera_l', 'ancho 3.2', 'fondo 2.1', 'giro 30', 'ficha'):
        assert herramienta.on_option(respuesta)
    herramienta.on_point((4, 5))
    entidad = next(e for e in sesion.document.doc.modelspace() if e.dxftype() == 'INSERT')
    datos = sesion.datos(entidad)
    assert datos['furniture_type'] == 'encimera_l'
    assert datos['width'] == 3.2 and datos['depth'] == 2.1 and datos['rotation'] == 30
    assert datos['ifc_class'] == 'IfcSystemFurnitureElement'
    assert len(sesion.document.doc.blocks[entidad.dxf.name]) >= 3


def test_ficha_y_texto_producen_los_mismos_datos_geometricos(monkeypatch, qt):
    from types import SimpleNamespace

    biblioteca = modulo('muebles_catalogo')
    ficha = modulo('muebles_ficha')
    datos = {**biblioteca.definicion('cama_doble'), 'width': 1.8, 'depth': 2.2,
             'rotation': 25, 'base': 0.1}
    monkeypatch.setattr(modulo('bim_dialogs'), 'available', lambda ctx: True)
    monkeypatch.setattr(ficha, 'formulario', lambda ctx, valores: (
        SimpleNamespace(exec=lambda: 1), lambda: dict(datos)))
    normal = Sesion(SPEC)
    normal.herramienta('BLOQUE').on_point((3, 4))
    texto = Sesion(SPEC)
    herramienta = texto.herramienta('-BLOQUE')
    for respuesta in ('tipo cama_doble', 'ancho 1.8', 'fondo 2.2', 'giro 25', 'cota 0.1'):
        herramienta.on_option(respuesta)
    herramienta.on_point((3, 4))
    registros = [sesion.datos(next(iter(sesion.document.doc.modelspace())))
                 for sesion in (normal, texto)]
    for clave in ('furniture_type', 'width', 'depth', 'height', 'rotation', 'position',
                  'base', 'ifc_class', 'is_wet_fixture', 'level_id'):
        # Cada dibujo nuevo tiene su propio identificador de nivel por defecto.
        if clave != 'level_id':
            assert registros[0][clave] == registros[1][clave]


def test_formulario_muestra_tipos_y_actualiza_preview_desde_la_definicion(qt):
    sesion = Sesion(SPEC)
    ficha = modulo('muebles_ficha')
    biblioteca = modulo('muebles_catalogo')
    dialogo, leer = ficha.formulario(sesion.ctx, biblioteca.definicion('sofa_2'))
    controles = dialogo._arq
    assert controles['tipo'].count() == len(biblioteca.tipos())
    controles['tipo'].setCurrentIndex(controles['tipo'].findData('banera'))
    assert leer()['furniture_type'] == 'banera'
    controles['width'].setValue(0.85)
    controles['depth'].setValue(1.9)
    assert leer()['width'] == 0.85 and leer()['depth'] == 1.9
    assert controles['escena'].items()
    trazos = [item for item in controles['escena'].items()
              if item.data(0) != 'punto_insercion']
    assert len(trazos) == len(biblioteca.simbolo(leer()))
    dialogo.reject()


def test_ficha_senala_el_punto_de_insercion_con_aspa_roja_sin_dibujarla(qt):
    from PySide6.QtWidgets import QGraphicsItem

    sesion = Sesion(SPEC)
    dialogo, leer = modulo('muebles_ficha').formulario(
        sesion.ctx, modulo('muebles_catalogo').definicion('cama_doble'))
    controles = dialogo._arq
    marcas = [item for item in controles['escena'].items()
              if item.data(0) == 'punto_insercion']
    assert len(marcas) == 1
    marca = marcas[0]
    assert marca.pos().x() == 0 and marca.pos().y() == 0
    assert marca.pen().color().name() == '#ff0000'
    assert marca.flags() & QGraphicsItem.ItemIgnoresTransformations
    assert marca.path().elementCount() == 4
    assert not list(sesion.document.doc.modelspace())
    assert sesion.history.depth == 0
    controles['tipo'].setCurrentIndex(controles['tipo'].findData('inodoro'))
    marcas = [item for item in controles['escena'].items()
              if item.data(0) == 'punto_insercion']
    assert len(marcas) == 1 and marcas[0].pos().isNull()
    dialogo.reject()


def test_preview_se_encaja_al_cambiar_el_tamano_de_la_ficha(qt):
    from PySide6.QtTest import QTest

    sesion = Sesion(SPEC)
    dialogo, leer = modulo('muebles_ficha').formulario(
        sesion.ctx, modulo('muebles_catalogo').definicion('aparcabicis'))
    dialogo.show()
    QTest.qWait(20)
    vista = dialogo._arq['vista']
    trazos = [item for item in dialogo._arq['escena'].items()
              if item.data(0) != 'punto_insercion']
    limite = trazos[0].sceneBoundingRect()
    for trazo in trazos[1:]:
        limite = limite.united(trazo.sceneBoundingRect())
    for ancho, alto in ((650, 600), (1000, 850)):
        dialogo.resize(ancho, alto)
        QTest.qWait(20)
        representado = vista.mapFromScene(limite).boundingRect()
        disponible = vista.viewport().rect()
        proporcion = max(representado.width() / disponible.width(),
                         representado.height() / disponible.height())
        assert 0.7 < proporcion < 1, (representado, disponible)
    dialogo.close()


@pytest.mark.parametrize('respuesta', ('ancho -1', 'fondo nan', 'giro inf', 'tipo desconocido'))
def test_entrada_invalida_no_inserta_ni_pierde_la_seleccion(respuesta):
    sesion = Sesion(SPEC)
    herramienta = sesion.herramienta('-BLOQUE')
    herramienta.on_option('tipo inodoro')
    antes = dict(herramienta.valores)
    herramienta.on_option(respuesta)
    assert herramienta.valores == antes
    assert sesion.history.depth == 0
    assert not list(sesion.document.doc.modelspace())


def test_cancelar_ficha_no_crea_bloques_ni_capas(monkeypatch, qt):
    from types import SimpleNamespace

    sesion = Sesion(SPEC)
    bloques = {b.name for b in sesion.document.doc.blocks}
    monkeypatch.setattr(modulo('bim_dialogs'), 'available', lambda ctx: True)
    monkeypatch.setattr(modulo('muebles_ficha'), 'formulario', lambda *args: (
        SimpleNamespace(exec=lambda: 0), lambda: pytest.fail('Se leyó una ficha cancelada')))
    sesion.herramienta('BLOQUE')
    assert sesion.history.depth == 0
    assert not list(sesion.document.doc.modelspace())
    assert {b.name for b in sesion.document.doc.blocks} == bloques


def test_mobiliario_se_ofrece_en_planos_fuera_de_las_herramientas_antiguas():
    perfiles = modulo('perfiles')
    assert perfiles.PUBLICADOS == perfiles.ORDEN
    assert perfiles.disponible('BLOQUE', 'planos')
    assert perfiles.disponible('-BLOQUE', 'planos')

    def recorrer(entradas, camino=()):
        for entrada in entradas:
            if hasattr(entrada, 'items'):
                yield from recorrer(entrada.items, (*camino, entrada.label))
            elif getattr(entrada, 'command', None) == 'BLOQUE':
                yield camino

    ubicaciones = list(recorrer(SPEC.menu))
    assert ubicaciones and all(not any('antigua' in nombre.casefold() for nombre in camino)
                              for camino in ubicaciones)
