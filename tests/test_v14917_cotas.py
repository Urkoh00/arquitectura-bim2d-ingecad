# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Deshacer conserva los estilos usados y admite geometría sin dimstyle.
import ezdxf
import pytest

from tests.aceptacion_planos2d import modulo


@pytest.mark.parametrize('ubicacion', ['modelo', 'bloque', 'papel'])
def test_estilo_se_consulta_solo_en_entidades_compatibles(ubicacion):
    cotas = modulo('cotas')
    dibujo = ezdxf.new()
    espacios = {'modelo': dibujo.modelspace(), 'bloque': dibujo.blocks.new('PRUEBA'),
                'papel': dibujo.layouts.new('Lámina')}
    espacio = espacios[ubicacion]
    espacio.add_lwpolyline([(0, 0), (1, 0), (1, 1)])
    assert cotas._en_uso(dibujo, 'dimstyle', 'ARQ') is False
    dibujo.dimstyles.new('ARQ')
    espacio.add_linear_dim(base=(0, 2), p1=(0, 0), p2=(1, 0), dimstyle='ARQ')
    assert cotas._en_uso(dibujo, 'dimstyle', 'ARQ') is True


def test_deshacer_estilo_con_polilinea_y_rehacer():
    from core.commands import History
    from core.document import Document
    cotas = modulo('cotas')
    documento = Document(ezdxf.new())
    documento.doc.modelspace().add_lwpolyline([(0, 0), (2, 0), (2, 1)])
    historial = History(documento)
    historial.execute(cotas._StyleCommand(0.2))
    assert cotas.DIM_STYLE in documento.doc.dimstyles
    historial.undo()
    assert cotas.DIM_STYLE not in documento.doc.dimstyles
    historial.redo()
    assert cotas.DIM_STYLE in documento.doc.dimstyles
