# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: respaldos y soportes siguen la orientación real del asiento en planta y en el sólido.
import math
from copy import deepcopy

import ezdxf
import pytest

from tests import test_fichas as fichas
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin
qt = fichas.qt
MESAS = ('mesa_comedor', 'mesa_redonda', 'mesa_ovalada')


def centro(perfil):
    return tuple(math.fsum(p[i] for p in perfil) / len(perfil) for i in range(2))


def comprobar_orientacion(plugin, datos):
    catalogo = modulo(plugin, 'muebles_catalogo')
    geometria = catalogo.geometria(datos)
    piezas = geometria['piezas']
    asientos = [p for p in piezas if p['nombre'] == 'Asiento']
    respaldos = [p for p in piezas if p['nombre'] == 'Respaldo de silla']
    soportes = [p for p in piezas if p['nombre'] == 'Soporte de silla']
    assert len(asientos) == len(respaldos) == len(soportes) == datos['chairs']
    ancla = modulo(plugin, 'muebles_tipos').ANCLAJES[datos['punto_insercion']]
    centro_mesa = ((0.5 - ancla[0]) * datos['width'], (0.5 - ancla[1]) * datos['depth'])
    for asiento, respaldo, soporte in zip(asientos, respaldos, soportes):
        c = centro(asiento['perfil'])
        radial = tuple(c[i] - centro_mesa[i] for i in range(2))
        if datos['furniture_type'] == 'mesa_comedor':
            x = c[0] + ancla[0] * datos['width']
            y = c[1] + ancla[1] * datos['depth']
            if y < 0.21 * datos['depth']:
                direccion = (0, -1)
            elif y > 0.79 * datos['depth']:
                direccion = (0, 1)
            else:
                direccion = (-1, 0) if x < datos['width'] / 2 else (1, 0)
        else:
            longitud = math.hypot(*radial)
            direccion = tuple(v / longitud for v in radial)
        desplazamiento = tuple(centro(respaldo['perfil'])[i] - c[i] for i in range(2))
        assert math.fsum(a * b for a, b in zip(desplazamiento, direccion)) > 1e-8
        assert desplazamiento[0] * direccion[1] - desplazamiento[1] * direccion[0] == pytest.approx(0, abs=1e-9)
        apoyo = tuple(centro(soporte['perfil'])[i] - c[i] for i in range(2))
        assert math.fsum(a * b for a, b in zip(apoyo, direccion)) < -1e-8
        puntos = asiento['perfil']
        u = tuple(puntos[1][i] - puntos[0][i] for i in range(2))
        v = tuple(puntos[3][i] - puntos[0][i] for i in range(2))
        assert math.fsum(a * b for a, b in zip(u, v)) == pytest.approx(0, abs=1e-9)
    assert sum(len(t['points']) for t in geometria['planta']) <= 80
    return geometria


def volumen_analitico(datos):
    ancho, fondo, alto = (datos[c] for c in ('width', 'depth', 'height'))
    junta = min(0.0005, min(ancho, fondo, alto) / 100)
    if datos['furniture_type'] == 'mesa_comedor':
        tablero = 0.68 * ancho * 0.52 * fondo
        patas = 4 * (0.6 * ancho * 0.08) * (0.44 * fondo * 0.08)
        parejas = (datos['chairs'] - 2) // 2
        asientos = 2 * parejas * min(0.24, 0.54 / parejas) * ancho * 0.2 * fondo
        asientos += 2 * 0.13 * ancho * 0.3 * fondo
    else:
        tablero = 8 * (0.32 * ancho) * (0.32 * fondo) * math.sin(math.tau / 16)
        patas = 4 * (0.5 * ancho * 0.08) * (0.5 * fondo * 0.08)
        asientos = datos['chairs'] * (0.12 * min(ancho, fondo)) ** 2
    return tablero * 0.07 * alto + patas * (0.93 * alto - junta) + asientos * (
        0.07 * alto + 0.1 * (0.38 * alto - junta) + 0.12**2 * (0.55 * alto - junta)
    )


@pytest.mark.parametrize('tipo', MESAS)
@pytest.mark.parametrize('cantidad', [4, 6, 10])
def test_respaldo_mira_fuera_y_soporte_sigue_el_marco_con_volumen_analitico(plugin, tipo, cantidad):
    datos = {**modulo(plugin, 'muebles_catalogo').definicion(tipo), 'chairs': cantidad,
             'punto_insercion': 'inferior_izquierda', 'position': (0, 0), 'mirrored': False}
    comprobar_orientacion(plugin, datos)
    caras, volumen, partes = modulo(plugin, 'muebles_modelo').solido(datos)
    esperado = volumen_analitico(datos)
    assert volumen == pytest.approx(esperado, rel=1e-8)
    assert math.fsum(p['volume'] for p in partes) == pytest.approx(esperado, rel=1e-8)
    assert abs(modulo(plugin, 'geom.solids').face_volume(caras)) == pytest.approx(esperado, rel=1e-8)


@pytest.mark.parametrize('tipo', MESAS)
def test_mesa_conserva_orientacion_identidad_planta_y_dxf_al_editar_con_ordenes_nativas(plugin, tmp_path, tipo):
    from core import actions, commands

    sesion = Session(plugin)
    contexto = sesion.tool('MURO').ctx
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    catalogo['levels'].append({'id': 'alta_p6', 'name': 'Primera', 'elevation': 3.0})
    niveles.apply(contexto, catalogo)
    datos = {**modulo(plugin, 'muebles_catalogo').definicion(tipo), 'chairs': 6,
             'level_id': 'alta_p6', 'base': 3.0}
    entidad = modulo(plugin, 'muebles').insertar(contexto, (2, 3), datos).entity
    original = deepcopy(sesion.meta(entidad))
    comprobar_orientacion(plugin, original)
    intercambio = modulo(plugin, 'exchange')
    contrato_original = intercambio.build(sesion.document.doc)
    for reactor in plugin.reactors:
        commands.register_reactor(reactor, 'auditoria3-p6-sillas')
    try:
        for crear in (
            lambda: actions.move_entities([entidad], 4, -1),
            lambda: actions.rotate_entities([entidad], (2, 3), 30),
            lambda: actions.scale_entities([entidad], (2, 3), 1.5),
            lambda: actions.mirror_entities([entidad], (0, 0), (1, 0), keep_source=False),
        ):
            profundidad = sesion.history.depth
            sesion.history.execute(crear())
            nuevos = deepcopy(sesion.meta(entidad))
            assert nuevos['id'] == original['id'] and nuevos['level_id'] == 'alta_p6'
            assert entidad.dxf.insert.z == 3
            assert sesion.history.depth == profundidad + 1
            resultado = intercambio.build(sesion.document.doc)
            assert resultado['elements'][0]['id'] == original['id']
            assert resultado['elements'][0]['volume'] > 0
            sesion.history.undo()
            assert sesion.meta(entidad) == original
            actual = intercambio.build(sesion.document.doc)
            assert actual == contrato_original
            sesion.history.redo()
            assert sesion.meta(entidad) == nuevos
            sesion.history.undo()
    finally:
        commands.unregister_reactors('auditoria3-p6-sillas')
    ruta = tmp_path / (tipo + '.dxf')
    sesion.document.doc.saveas(ruta)
    dibujo = ezdxf.readfile(ruta)
    assert intercambio.build(dibujo) == contrato_original


def test_miniatura_no_reutiliza_la_imagen_anterior_a_corregir_sillas(plugin, qt, tmp_path, monkeypatch):
    from PySide6.QtGui import QColor, QPixmap

    miniaturas = modulo(plugin, 'muebles_miniaturas')
    datos = modulo(plugin, 'muebles_catalogo').definicion('mesa_redonda')
    monkeypatch.setenv('ARQ_MINIATURAS_CACHE', str(tmp_path))
    miniaturas._memoria.clear()
    with monkeypatch.context() as anterior:
        anterior.setattr(miniaturas, 'RENDER_VERSION', '1')
        clave_antigua = miniaturas._clave('mesa_redonda', datos, 72)
    imagen_antigua = QPixmap(72, 72)
    imagen_antigua.fill(QColor('#ff00ff'))
    assert imagen_antigua.save(str(tmp_path / (clave_antigua + '.png')))
    actual = miniaturas.icono_cacheado(datos, 'mesa_redonda', 72).pixmap(72, 72).toImage()
    assert actual.pixelColor(0, 0) != QColor('#ff00ff')
