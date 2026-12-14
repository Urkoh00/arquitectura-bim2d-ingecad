# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ARQVALIDAR compara distancias reales y distingue los arcos complementarios.
import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin

def contornos(sesion):
    pares = [(e, sesion.meta(e)) for e in sesion.document.doc.modelspace()]
    return ([p for p in pares if (p[1] or {}).get('kind') == 'wall'],
            [p for p in pares if (p[1] or {}).get('kind') == 'junction_edge'])


@pytest.mark.parametrize('origen,desfase,obsoleto', [
    (0, 2.5e-7, True), (.50000049, 4e-8, False),
    (700000.50000049, 4e-8, False),
])
def test_contorno_tolerancia_en_fronteras_decimales(plugin, origen, desfase, obsoleto):
    sesion = Session(plugin)
    herramienta = sesion.tool('MURO')
    herramienta.on_point((origen, 0))
    herramienta.on_point((origen + 4, 0))
    herramienta.on_enter()
    muros, bordes = contornos(sesion)
    for entidad, _ in bordes:
        entidad.translate(desfase, 0, 0)
    avisos = modulo(plugin, 'quality')._outline_issues(sesion.document.doc, muros, bordes)
    assert bool(avisos) is obsoleto


def test_semicircunferencias_opuestas_no_son_el_mismo_arco(plugin):
    from arquitectura_ingecad.geom.soldadura import Soldador
    calidad = modulo(plugin, 'quality')
    soldador = Soldador()
    inferior = calidad._arc_key(0, 0, 3, 0, 180, soldador)
    superior = calidad._arc_key(0, 0, 3, 180, 360, soldador)
    assert inferior != superior


@pytest.mark.parametrize('invertir', [False, True])
def test_recintos_duplicados_con_otro_inicio_y_sentido(plugin, invertir):
    from tests.test_r16_space_envelope import poly
    sesion = Session(plugin)
    puntos = [(0, 0), (6, 0), (6, 4), (0, 4)]
    poly(sesion, puntos)
    desplazados = puntos[1:] + puntos[:1]
    poly(sesion, desplazados[::-1] if invertir else desplazados)
    avisos = modulo(plugin, 'quality')._space_issues(sesion.document.doc)
    assert any('misma estancia' in aviso for aviso in avisos)
    assert not any('desactualizados' in aviso for aviso in avisos)


@pytest.mark.parametrize('coordenada', [float('nan'), float('inf')])
def test_contorno_danado_se_informa_sin_interrumpir_arqvalidar(plugin, coordenada):
    sesion = Session(plugin)
    herramienta = sesion.tool('MURO')
    herramienta.on_point((0, 0))
    herramienta.on_point((4, 0))
    herramienta.on_enter()
    muros, bordes = contornos(sesion)
    bordes[0][0].dxf.start = (coordenada, 0, 0)
    avisos = modulo(plugin, 'quality')._outline_issues(sesion.document.doc, muros, bordes)
    assert any('no válida' in aviso for aviso in avisos)
