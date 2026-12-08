# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: esquemas de las 25 órdenes de ayuda, con geometría real y sin tocar el dibujo.
from types import SimpleNamespace

import pytest

from tests import test_ingecad_integration as anfitrion

plugin = anfitrion.plugin


OBLIGATORIAS = (
    'MURO', 'MUROCURVO', 'MUROPARALELO', 'ESTIRAMURO', 'PIVOTAMURO', 'DIVIDEMURO',
    'BORRATRAMO', 'PARTEMURO', 'UNIRMURO', 'CURVAMURO', 'PILAR', 'PILARESENEJES',
    'EJES', 'CARPINTERIA', 'MOVERCARP', 'ARMARIOBIM', 'RECINTO', 'FORJADO',
    'HUECOFORJADO', 'DEFENSA', 'PARTICIONVIRTUAL', 'COTAMUROS', 'LINEASAMURO',
    'MEMORIACARP', 'SUPERFICIES',
)


def test_toda_la_primera_tanda_tiene_geometria_y_pasos(plugin):
    from arquitectura_ingecad.ayuda_esquemas import ORDENES, generar

    assert set(OBLIGATORIAS) <= set(ORDENES)
    for orden in OBLIGATORIAS:
        esquema = generar(orden)
        assert esquema.orden == orden
        assert len(esquema.trazos) > 0, orden
        assert esquema.clics and esquema.opciones and esquema.resultado, orden
        assert esquema.registros, orden


def test_el_arbol_separa_ordenes_con_distintos_resultados(plugin):
    from PySide6.QtWidgets import QApplication
    from arquitectura_ingecad.ayuda import dialogo

    app = QApplication.instance() or QApplication([])
    cuadro = dialogo(SimpleNamespace(echo=lambda texto: None), 'prueba')
    nombres = [cuadro.arbol.topLevelItem(i).child(j).text(0)
               for i in range(cuadro.arbol.topLevelItemCount())
               for j in range(cuadro.arbol.topLevelItem(i).childCount())]
    assert set(OBLIGATORIAS) <= set(nombres)
    cuadro.arbol.setCurrentItem(cuadro.arbol.topLevelItem(0).child(0))
    assert cuadro.esquema.datos.orden == 'MURO'
    assert cuadro.esquema.datos.trazos
    cuadro.close()
    cuadro.deleteLater()
    app.processEvents()


@pytest.mark.parametrize('orden', OBLIGATORIAS)
def test_el_resultado_corresponde_a_la_operacion_real(plugin, orden):
    from arquitectura_ingecad.ayuda_esquemas import generar

    ejemplo = generar(orden)
    registros = ejemplo.registros
    muros = [r for r in registros if r.get('kind') == 'wall']
    pilares = [r for r in registros if r.get('kind') == 'column']
    huecos = [r for r in registros if r.get('kind') == 'opening']
    if orden in ('MURO', 'DEFENSA'):
        assert len(muros) == 1 and muros[0]['b'] == [4, 0]
        assert muros[0]['thickness'] == pytest.approx(0.2)
        assert ejemplo.textos                         # cota nativa, sin texto dibujado a mano
        if orden == 'DEFENSA':
            assert muros[0]['wall_category'] == 'defensa'
            assert muros[0]['height'] == pytest.approx(1.1)
    elif orden in ('MUROCURVO', 'CURVAMURO'):
        assert abs(muros[0]['bulge']) > 0.3
        assert max(len(trazo) for trazo in ejemplo.trazos) > 10
    elif orden == 'MUROPARALELO':
        assert len(muros) == 2 and muros[1]['reference'] == 'izquierda'
        assert muros[1]['a'][1] - 0.1 == pytest.approx(1.2)
    elif orden == 'DIVIDEMURO':
        assert len(muros) == 3
        assert muros[1]['a'][0] - 0.1 == pytest.approx(1.2)
        assert muros[2]['a'][0] - muros[1]['a'][0] - 0.2 == pytest.approx(1.2)
    elif orden in ('ESTIRAMURO', 'PIVOTAMURO'):
        assert muros[0]['b'] == ([5, 0] if orden == 'ESTIRAMURO' else [4, 2])
        assert ejemplo.anteriores
    elif orden in ('BORRATRAMO', 'PARTEMURO'):
        horizontales = [r for r in muros if r['a'][1] == r['b'][1] == 0]
        assert len(horizontales) == 2
        assert horizontales[0]['b'][0] < horizontales[1]['a'][0]
    elif orden == 'UNIRMURO':
        assert len(muros) == 1 and muros[0]['a'] == [0, 0] and muros[0]['b'] == [7, 0]
    elif orden == 'PILAR':
        assert len(pilares) == 1 and pilares[0]['width'] == pytest.approx(0.3)
    elif orden in ('EJES', 'PILARESENEJES'):
        assert sum(r.get('kind') == 'grid_axis' for r in registros) == 5
        assert len(pilares) == (6 if orden == 'PILARESENEJES' else 0)
        assert all(r.get('grid_link') for r in pilares)
    elif orden in ('CARPINTERIA', 'MOVERCARP', 'ARMARIOBIM', 'MEMORIACARP'):
        assert len(huecos) == 1
        if orden == 'MOVERCARP':
            assert huecos[0]['offset'] == pytest.approx(2.2)
            assert ejemplo.anteriores
        elif orden == 'ARMARIOBIM':
            assert huecos[0]['cabinet'] and huecos[0]['cabinet_mode'] == 'adosado'
            assert huecos[0]['niche_depth'] == pytest.approx(0.6)
        elif orden == 'MEMORIACARP':
            assert any(r.get('kind') == 'carpentry_schedule' for r in registros)
            assert any('P1' in texto.texto for texto in ejemplo.textos)
        else:
            assert huecos[0]['width'] == pytest.approx(0.9) and ejemplo.textos
    elif orden in ('FORJADO', 'HUECOFORJADO'):
        forjado = next(r for r in registros if r.get('kind') == 'slab')
        assert len(forjado['holes']) == (1 if orden == 'HUECOFORJADO' else 0)
        assert forjado['thickness'] == pytest.approx(0.2)
    elif orden == 'LINEASAMURO':
        assert len(muros) == 1 and muros[0]['thickness'] == pytest.approx(0.2)
    elif orden == 'PARTICIONVIRTUAL':
        assert any(r.get('kind') == 'virtual_partition' for r in registros)
    else:
        recinto = next(r for r in registros if r.get('kind') == 'space')
        assert recinto['area'] == pytest.approx(3.8 * 2.8)
        if orden == 'SUPERFICIES':
            assert any(r.get('kind') == 'area_table' for r in registros)
            assert any('10,64' in texto.texto for texto in ejemplo.textos)
        elif orden == 'COTAMUROS':
            assert len(ejemplo.textos) >= 4
            assert any('3,80' in texto.texto or '3.80' in texto.texto for texto in ejemplo.textos)


def test_la_ayuda_no_consume_los_valores_ni_el_dibujo_abierto(plugin, monkeypatch):
    from copy import deepcopy
    from PySide6.QtWidgets import QApplication
    from arquitectura_ingecad import ayuda, double_click, wall_tools
    from tests.test_r29_h_diagnostico import modelo, estado_lectura

    app = QApplication.instance() or QApplication([])
    sesion = modelo(plugin)
    antes = estado_lectura(plugin, sesion.document)
    historial = sesion.history.depth
    sucio = sesion.document.dirty
    preselecciones = {'MURO': {'thickness': 0.37}, 'CARPINTERIA': {'width': 1.07},
                     'DEFENSA': {'height': 0.93}}
    monkeypatch.setattr(double_click, '_PRESETS', deepcopy(preselecciones))
    monkeypatch.setattr(wall_tools.MuroParaleloTool, '_last_distance', 2.73)
    cuadro = ayuda.dialogo(SimpleNamespace(document=sesion.document), 'prueba')
    for orden in OBLIGATORIAS:
        cuadro.esquema.mostrar(orden)
        assert cuadro.esquema.datos and cuadro.esquema.error is None, orden
    assert double_click._PRESETS == preselecciones
    assert wall_tools.MuroParaleloTool._last_distance == 2.73
    assert estado_lectura(plugin, sesion.document) == antes
    assert sesion.history.depth == historial and sesion.document.dirty == sucio
    cuadro.deleteLater()
    app.processEvents()


@pytest.mark.parametrize('perfil', ['planos', 'bim', 'termico'])
def test_la_ayuda_ofrece_solo_las_ordenes_del_perfil(plugin, monkeypatch, perfil):
    from arquitectura_ingecad.ayuda import texto, secciones_visibles
    from arquitectura_ingecad.perfiles import disponible

    monkeypatch.setenv('ARQ_PERFIL', perfil)
    for _, entradas in secciones_visibles():
        assert all(disponible(n) for nombres, _, _ in entradas for n in nombres)
    contenido = '\n'.join(texto('prueba'))
    assert ('EXPORTARBIM' in contenido) == (perfil != 'planos')
    assert ('BIBLIOTECAHE' in contenido) == (perfil == 'termico')
    assert all(orden in contenido for orden in OBLIGATORIAS)


def test_el_panel_usa_el_generador_y_explica_un_fallo_sin_ocultarlo(plugin, monkeypatch):
    from PySide6.QtWidgets import QApplication
    from arquitectura_ingecad import ayuda_panel

    app = QApplication.instance() or QApplication([])
    panel = ayuda_panel.PanelEsquema()

    def ejemplo_roto(orden):
        raise ValueError('Contorno sintético no válido')

    monkeypatch.setattr(ayuda_panel, 'generar', ejemplo_roto)
    panel.mostrar('MURO')
    assert panel.datos is None
    assert 'ValueError: Contorno sintético no válido' in panel.leyenda.text()
    panel.deleteLater()
    app.processEvents()


def test_orden_sin_esquema_no_muestra_un_resultado_de_otra(plugin):
    from PySide6.QtWidgets import QApplication
    from arquitectura_ingecad.ayuda_panel import PanelEsquema

    app = QApplication.instance() or QApplication([])
    panel = PanelEsquema()
    panel.mostrar('MURO')
    assert panel.datos is not None
    panel.mostrar('ARQVALIDAR')
    assert panel.datos is None and panel.lienzo.datos is None
    assert 'no tiene esquema' in panel.leyenda.text()
    panel.deleteLater()
    app.processEvents()


def test_el_esquema_se_puede_ampliar_y_encajar_sin_regenerar(plugin):
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from arquitectura_ingecad.ayuda_panel import PanelEsquema

    app = QApplication.instance() or QApplication([])
    panel = PanelEsquema()
    panel.resize(700, 500)
    panel.mostrar('MEMORIACARP')
    panel.show()
    app.processEvents()
    datos = panel.datos
    rueda = QWheelEvent(QPointF(200, 100), QPointF(200, 100), QPoint(), QPoint(0, 120),
                        Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
    app.sendEvent(panel.lienzo, rueda)
    assert panel.lienzo.aumento == pytest.approx(1.2)
    assert not panel.lienzo.grab().isNull()
    QTest.mouseDClick(panel.lienzo, Qt.LeftButton)
    assert panel.lienzo.aumento == 1 and panel.datos is datos
    assert panel.lienzo.desplazamiento == QPointF()
    panel.close()
    panel.deleteLater()
    app.processEvents()
