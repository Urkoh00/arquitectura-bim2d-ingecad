# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: aceptar el reparto es explícito, transaccional y común a ficha y texto.
from copy import deepcopy

import ezdxf
import pytest

from tests import test_r29b_fichas_perfil as fichas
from tests import test_r35_cad as modelos
from tests.escenarios_r27 import modulo

plugin = modelos.plugin
qapp = fichas.qapp


def pendiente(plugin):
    sesion, fuente = modelos.crear(plugin)
    cad = modulo(plugin, 'cubiertas_cad')
    modelo = cad.leer(fuente)
    modelo['drainage']['intensity'] = 10000.0
    return sesion, fuente, modulo(plugin, 'cubiertas').resolver(modelo)


def test_aceptar_reparte_areas_reales_y_actualizar_no_acepta_otra_propuesta(plugin):
    _sesion, _fuente, modelo = pendiente(plugin)
    reparto = modulo(plugin, 'cubiertas_reparto')
    pluviales = modulo(plugin, 'cubiertas_pluviales')
    original = deepcopy(modelo)
    propuesta = reparto.proponer(modelo)
    assert propuesta['repartos'] and propuesta['huella']
    assert pluviales.medir(modelo)['estado'] == 'pendiente'
    assert modelo == original
    reparto.aceptar(modelo)
    modelo = modulo(plugin, 'cubiertas').resolver(modelo)
    piezas, colectores = pluviales.descriptores(modelo)
    assert pluviales.medir(modelo)['estado'] == 'resuelto'
    assert len([p for p in piezas if p['role'] == 'bajante']) > 4
    assert sum(c['area'] for c in colectores) == pytest.approx(48)
    hs = modulo(plugin, 'pluviales_hs5')
    for colector in colectores:
        areas = [t['area'] for t in colector['segments']]
        assert max(areas) == pytest.approx(min(areas), abs=1e-6)
        for tramo in colector['segments']:
            dn = tramo['downspout_mm']
            assert dn in dict(hs.BAJANTES)
            assert hs.superficie_corregida(tramo['area'], 10000) <= dict(hs.BAJANTES)[dn]
    modelo['drainage']['intensity'] *= 1.01
    assert pluviales.medir(modulo(plugin, 'cubiertas').resolver(modelo))['estado'] == 'pendiente'


def test_ficha_y_texto_aplican_misma_aceptacion_dxf_y_un_deshacer(plugin, qapp, tmp_path):
    sesion, fuente, modelo = pendiente(plugin)
    cad = modulo(plugin, 'cubiertas_cad')
    modulo(plugin, 'transactions').apply_architectural_change(
        sesion.tool('MURO').ctx, cad.editar(fuente, modelo), kind='roof')
    antes = modulo(plugin, 'exchange').build(sesion.document.doc)
    herramientas = modulo(plugin, 'cubiertas_pluviales_tools')
    dialogo, leer = herramientas.formulario(sesion.tool('MURO').ctx, cad.leer(fuente))
    try:
        control = dialogo._arq['accept_distribution']
        assert control.currentData() is False
        control.setCurrentIndex(control.findData(True))
        valores = leer()
        assert valores['accept_distribution'] is True
    finally:
        dialogo.close()
    texto = sesion.tool('-PLUVIALCUBIERTA')
    texto.on_selection([fuente])
    profundidad = sesion.history.depth
    texto._aceptar(valores)
    despues = modulo(plugin, 'exchange').build(sesion.document.doc)
    assert sesion.history.depth == profundidad + 1
    assert modulo(plugin, 'cubiertas_pluviales').medir(cad.leer(fuente))['estado'] == 'resuelto'
    assert despues != antes
    sesion.history.undo()
    assert modulo(plugin, 'exchange').build(sesion.document.doc) == antes
    sesion.history.redo()
    assert modulo(plugin, 'exchange').build(sesion.document.doc) == despues
    ruta = tmp_path / 'reparto.dxf'
    sesion.document.doc.saveas(ruta)
    assert modulo(plugin, 'exchange').build(ezdxf.readfile(ruta))['elements'] == despues['elements']


def test_no_aceptar_conserva_pendiente_y_pendiente_inferior_rechaza(plugin):
    _sesion, _fuente, modelo = pendiente(plugin)
    herramientas = modulo(plugin, 'cubiertas_pluviales_tools')
    _campos, valores = herramientas.campos(modelo)
    assert valores['accept_distribution'] is False
    config = herramientas.configurar(modelo, valores)
    assert not config.get('distribution_approval')
    modelo['drainage'] = config
    assert modulo(plugin, 'cubiertas_pluviales').medir(modelo)['estado'] == 'pendiente'
    valores['slope_pct'] = 0.49
    valores['accept_distribution'] = True
    with pytest.raises(ValueError, match='mínima tabulada 0,5'):
        herramientas.configurar(modelo, valores)


def test_areas_del_reparto_son_las_recortadas_y_no_longitudes_supuestas(plugin):
    _sesion, _fuente, modelo = pendiente(plugin)
    reparto = modulo(plugin, 'cubiertas_reparto')
    pluviales = modulo(plugin, 'cubiertas_pluviales')
    propuesta, planes = reparto.preparar(modelo)
    assert propuesta['aplicable']
    assert propuesta['repartos']
    for fila, tramos in planes:
        for tramo in tramos:
            real = pluviales.superficie_tramo(fila, tramo['desde'], tramo['hasta'])
            assert tramo['area_recortada'] == real
            assert tramo['area'] == pytest.approx(real, abs=1e-8)
        assert sum(t['area'] for t in tramos) == pytest.approx(fila['area'], abs=1e-8)


def test_variante_texto_muestra_propuesta_actual_antes_de_pedir_aceptacion(
    plugin, monkeypatch
):
    from PySide6.QtWidgets import QDialog, QFileDialog

    def no_abrir(*_args, **_kwargs):
        pytest.fail('Una variante de texto no puede abrir ventanas')

    monkeypatch.setattr(QDialog, 'exec', no_abrir)
    monkeypatch.setattr(QFileDialog, 'getSaveFileName', no_abrir)
    sesion, fuente, modelo = pendiente(plugin)
    cad = modulo(plugin, 'cubiertas_cad')
    modulo(plugin, 'transactions').apply_architectural_change(
        sesion.tool('MURO').ctx, cad.editar(fuente, modelo), kind='roof')
    herramienta = sesion.tool('-PLUVIALCUBIERTA')
    herramienta.on_selection([fuente])
    while herramienta._campos_texto[herramienta._indice_texto].clave != 'accept_distribution':
        herramienta.on_enter()
    assert any('bajantes iguales DN' in str(texto) for texto in sesion.out)
    herramienta.on_option('Sí')
    assert modulo(plugin, 'cubiertas_pluviales').medir(cad.leer(fuente))['estado'] == 'resuelto'


def test_reparto_en_capacidad_exacta_de_tabla_no_queda_pendiente_por_error_numerico(plugin):
    _sesion, _fuente, modelo = pendiente(plugin)
    pluviales = modulo(plugin, 'cubiertas_pluviales')
    fila = pluviales.tributarias(modelo)[0]
    modelo['drainage']['intensity'] = 67000 / fila['area']
    modelo = modulo(plugin, 'cubiertas').resolver(modelo)
    reparto = modulo(plugin, 'cubiertas_reparto')
    reparto.aceptar(modelo)
    resuelta = modulo(plugin, 'cubiertas').resolver(modelo)
    assert pluviales.medir(resuelta)['estado'] == 'resuelto'


def test_texto_rechaza_pendiente_no_tabulada_en_su_pregunta(plugin):
    sesion, fuente, _modelo = pendiente(plugin)
    herramienta = sesion.tool('-PLUVIALCUBIERTA')
    herramienta.on_selection([fuente])
    while herramienta._campos_texto[herramienta._indice_texto].clave != 'slope_pct':
        herramienta.on_enter()
    indice = herramienta._indice_texto
    herramienta.on_option('0,49')
    assert herramienta._indice_texto == indice
    assert any('mínima tabulada 0,5' in str(texto) for texto in sesion.out)
