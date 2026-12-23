# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las notas del usuario sobreviven a Actualizar y la ayuda ejecuta solo órdenes del perfil.
from types import SimpleNamespace

import pytest

from arquitectura_ingecad import ayuda, vistas_arq
from tests.escenario_auditoria4 import Sesion


def test_actualizar_conserva_linea_texto_bloque_y_dimension_manuales():
    with Sesion() as s:
        muro = s.muro((0, 0), (5, 0))
        vista = {'tipo': 'alzado', 'nombre': 'Prueba', 'p': [-1, -2], 'q': [6, -2],
                 'lado': [2, 0], 'profundidad': None, 'insert': [20, 0]}
        vistas_arq.generar(s.ctx, vista)
        espacio = s.d.doc.modelspace()
        bloque = s.d.doc.blocks.new('NOTA_SINTETICA')
        bloque.add_line((0, 0), (1, 0))
        cota = espacio.add_aligned_dim(p1=(20, 0), p2=(25, 0), distance=1)
        cota.render()
        notas = [espacio.add_line((20, 1), (21, 1)),
                 espacio.add_text('Nota del proyectista', dxfattribs={'insert': (21, 1)}),
                 espacio.add_blockref(bloque.name, (22, 1)), cota.dimension]
        antes = [e.dxfattribs() for e in notas]
        from arquitectura_ingecad.architectural_v10 import edit_wall
        s.aplicar(edit_wall(muro, height=3.5))
        vistas_arq.actualizar(s.ctx)
        assert all(e in espacio and e.is_alive for e in notas)
        assert [e.dxfattribs() for e in notas] == antes
        s.h.undo()
        assert [e.dxfattribs() for e in notas] == antes
        s.h.redo()
        assert [e.dxfattribs() for e in notas] == antes


def test_ejecutar_desde_ayuda_utiliza_el_despachador_publico(monkeypatch):
    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    llamadas = []
    avisos = []
    ctx = SimpleNamespace(run_command=llamadas.append, echo=avisos.append)
    assert ayuda.ejecutar(ctx, 'muro')
    assert llamadas == ['MURO']
    assert not ayuda.ejecutar(ctx, 'HEGLOBAL')
    assert llamadas == ['MURO']
    assert any('perfil' in a for a in avisos)
    assert not ayuda.ejecutar(ctx, 'MURO; BORRA')


def test_variante_de_ayuda_es_textual_y_no_abre_ventanas(monkeypatch):
    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    monkeypatch.setattr(ayuda, 'dialogo', lambda *_: pytest.fail('La variante textual abrió un cuadro'))
    llamadas = []
    ctx = SimpleNamespace(run_command=llamadas.append, echo=lambda _: None)
    ayuda.textual(ctx, 'ejecutar', 'MURO')
    assert llamadas == ['MURO']


def test_boton_y_doble_clic_aceptan_una_orden_sin_ejecutarla_dentro_del_cuadro(monkeypatch):
    from PySide6.QtWidgets import QApplication
    from arquitectura_ingecad.incidencias_ejecucion import primero
    app = QApplication.instance() or QApplication([])
    llamadas = []
    dlg = ayuda.dialogo(SimpleNamespace(run_command=llamadas.append, echo=lambda _: None), 'prueba')
    item = primero(h for i in range(dlg.arbol.topLevelItemCount())
                for h in [dlg.arbol.topLevelItem(i).child(j)
                          for j in range(dlg.arbol.topLevelItem(i).childCount())]
                if h.text(0) == 'MURO')
    dlg.arbol.setCurrentItem(item)
    dlg.boton_ejecutar.click()
    assert dlg.result() == 1 and dlg.orden_a_ejecutar == 'MURO'
    assert llamadas == []
    dlg.arbol.itemDoubleClicked.emit(item, 0)
    assert dlg.orden_a_ejecutar == 'MURO'
    dlg.deleteLater()
    app.processEvents()
