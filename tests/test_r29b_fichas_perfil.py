# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las fichas ocultan la identificación en Planos 2D sin filtrar sus valores ni el modelo.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as anfitrion
from tests import test_fichas_tipos_usos as fichas_existentes
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo

plugin = anfitrion.plugin
qapp = fichas_existentes.qapp
CASOS = ('muro', 'pilar', 'puerta', 'ventana')


def abrir(plugin, caso, sesion=None, registro=None):
    sesion = sesion or Session(plugin)
    contexto = sesion.tool('MURO').ctx
    fichas = modulo(plugin, 'bim_dialogs')
    valores = modulo(plugin, 'parameters_arq').load_defaults(sesion.document)
    if caso == 'muro':
        return sesion, fichas.wall_form(contexto, registro or valores['wall'])
    if caso == 'pilar':
        return sesion, fichas.column_form(contexto, registro or valores['column'])
    huecos = modulo(plugin, 'openings')
    tipo = 'door' if caso == 'puerta' else 'window'
    datos = {**huecos.DEFAULTS[tipo], 'type': tipo, 'width': 0.885 if tipo == 'door' else 1.2}
    datos.update(registro or {})
    return sesion, fichas.carpentry_form(contexto, datos)


def campos_identificacion(cuadro):
    from PySide6.QtWidgets import QFormLayout, QGroupBox

    grupo = next(grupo for grupo in cuadro.findChildren(QGroupBox)
                 if grupo.title() == 'Identificación BIM')
    formulario = grupo.layout()
    campos = {}
    for fila in range(formulario.rowCount()):
        etiqueta = formulario.itemAt(fila, QFormLayout.ItemRole.LabelRole)
        campo = formulario.itemAt(fila, QFormLayout.ItemRole.FieldRole)
        if etiqueta is not None and campo is not None:
            campos[etiqueta.widget().text().removesuffix(':')] = (etiqueta.widget(), campo.widget())
    return campos


@pytest.mark.parametrize('perfil', ['planos', 'bim', 'termico'])
@pytest.mark.parametrize('caso', CASOS)
def test_identificacion_se_ofrece_segun_perfil_y_nivel_sigue_visible(plugin, qapp, monkeypatch, caso, perfil):
    monkeypatch.setenv('ARQ_PERFIL', perfil)
    _, (cuadro, leer) = abrir(plugin, caso)
    try:
        campos = campos_identificacion(cuadro)
        for nombre in ('Nombre', 'Material' if caso in ('puerta', 'ventana') else 'Material principal', 'Clase IFC'):
            etiqueta, control = campos[nombre]
            assert control.isHidden() == (perfil == 'planos'), (caso, nombre)
            assert etiqueta.isHidden() == (perfil == 'planos'), (caso, nombre)
        etiqueta, nivel = campos['Nivel']
        assert not nivel.isHidden() and not etiqueta.isHidden()
        assert nivel.text() == 'Planta baja'
        assert 'name' in leer() and 'material' in leer()
    finally:
        cuadro.close()
        cuadro.deleteLater()


@pytest.mark.parametrize('caso', CASOS)
def test_ocultar_no_cambia_los_valores_leidos_ni_borra_identificacion(plugin, qapp, monkeypatch, caso):
    registro = {'name': 'Elemento de ensayo', 'material': 'Material de ensayo',
                'level': 'Planta baja'}
    leidos = []
    for perfil in ('planos', 'bim', 'termico'):
        monkeypatch.setenv('ARQ_PERFIL', perfil)
        _, (cuadro, leer) = abrir(plugin, caso, registro=registro if caso in ('puerta', 'ventana') else None)
        try:
            campos = campos_identificacion(cuadro)
            campos['Nombre'][1].setText(registro['name'])
            campos['Material' if caso in ('puerta', 'ventana') else 'Material principal'][1].setText(registro['material'])
            leidos.append(deepcopy(leer()))
        finally:
            cuadro.close()
            cuadro.deleteLater()
    assert leidos[0] == leidos[1] == leidos[2]
    assert leidos[0]['name'] == registro['name'] and leidos[0]['material'] == registro['material']


def crear_modelo(plugin):
    sesion = Session(plugin)
    niveles = modulo(plugin, 'levels')
    sesion.history.execute(niveles.StoreCatalog(niveles.load(sesion.document)))
    contexto = sesion.tool('MURO').ctx
    fabricas = modulo(plugin, 'architectural_v10')
    transacciones = modulo(plugin, 'transactions')
    creados = {}
    lecturas = {}
    for caso in CASOS:
        _, (cuadro, leer) = abrir(plugin, caso, sesion)
        try:
            valores = leer()
        finally:
            cuadro.close()
            cuadro.deleteLater()
        lecturas[caso] = deepcopy(valores)
        if caso == 'muro':
            orden = fabricas.create_wall((0, 0), (8, 0), **valores)
        elif caso == 'pilar':
            orden = modulo(plugin, 'columns').column_command((6, 3), valores)
        else:
            extras = {k: v for k, v in valores.items() if k not in ('type', 'width', 'sill', 'height')}
            orden = fabricas.create_opening(creados['muro'], 1 if caso == 'puerta' else 4,
                                             valores['width'], valores['sill'], valores['height'],
                                             kind=valores['type'], **extras)
        tipo = 'column' if caso == 'pilar' else 'opening' if caso in ('puerta', 'ventana') else 'wall'
        transacciones.apply_architectural_change(contexto, orden, kind=tipo)
        creados[caso] = orden.entity
    return sesion, creados, lecturas


def test_crear_en_planos_y_abrir_en_bim_conserva_identidad_y_contrato(plugin, qapp, monkeypatch, tmp_path):
    from core.document import Document
    from core.commands import History
    from tests.test_r29_h_diagnostico import estado_lectura

    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    sesion, creados, lecturas = crear_modelo(plugin)
    intercambio = modulo(plugin, 'exchange')
    contrato = intercambio.build(sesion.document.doc)
    clases = {'muro': 'IfcWall', 'pilar': 'IfcColumn', 'puerta': 'IfcDoor', 'ventana': 'IfcWindow'}
    ids = {}
    for caso, entidad in creados.items():
        datos = sesion.meta(entidad)
        ids[caso] = datos['id']
        assert datos['ifc_class'] == clases[caso]
        assert datos['name'] == lecturas[caso]['name']
        assert datos['material'] == lecturas[caso]['material']
        elemento = next(e for e in contrato['elements'] if e['id'] == datos['id'])
        assert elemento['level'] == 'Planta baja'
        assert all(clave in elemento for clave in ('ifc_class', 'name', 'material', 'level'))
    ruta = tmp_path / 'fichas_planos.dxf'
    sesion.document.save_as(ruta)
    sesion.document = Document.load(ruta)
    sesion.history = History(sesion.document)
    sesion.services.window.document = sesion.document
    antes = estado_lectura(plugin, sesion.document)
    profundidad = sesion.history.depth
    sucio = sesion.document.dirty
    monkeypatch.setenv('ARQ_PERFIL', 'bim')
    for caso, identificador in ids.items():
        entidad = next(e for e in sesion.document.doc.modelspace()
                       if (sesion.meta(e) or {}).get('id') == identificador)
        registro = sesion.meta(entidad)
        _, (cuadro, leer) = abrir(plugin, caso, sesion, registro)
        try:
            campos = campos_identificacion(cuadro)
            assert not campos['Nombre'][1].isHidden()
            assert not campos['Nombre'][1].isReadOnly()
            valores = leer()
            assert valores['name'] == registro['name']
            assert valores['material'] == registro['material']
            assert campos['Nivel'][1].text() == 'Planta baja'
        finally:
            cuadro.close()
            cuadro.deleteLater()
    assert estado_lectura(plugin, sesion.document) == antes
    assert sesion.history.depth == profundidad and sesion.document.dirty == sucio
    assert intercambio.build(sesion.document.doc) == contrato


def test_nivel_de_carpinteria_sigue_su_muro_y_la_cota_del_hueco(plugin, qapp, monkeypatch):
    import uuid

    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    sesion = Session(plugin)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    catalogo['levels'].append({'id': uuid.uuid4().hex, 'name': 'Primera', 'elevation': 3})
    sesion.history.execute(niveles.StoreCatalog(catalogo))
    contexto = sesion.tool('MURO').ctx
    fabrica = modulo(plugin, 'architectural_v10')
    aplicar = modulo(plugin, 'transactions').apply_architectural_change
    muro = fabrica.create_wall((0, 0), (8, 0), height=7)
    aplicar(contexto, muro)
    ventana = fabrica.create_opening(muro.entity, 1, 1.2, 3.2, 1.2, kind='window')
    aplicar(contexto, ventana, kind='opening')
    antes = deepcopy(sesion.meta(ventana.entity))
    _, (cuadro, leer) = abrir(plugin, 'ventana', sesion, antes)
    try:
        assert campos_identificacion(cuadro)['Nivel'][1].text() == 'Primera'
        leer()
    finally:
        cuadro.close()
        cuadro.deleteLater()
    assert sesion.meta(ventana.entity) == antes


def test_recorrido_de_fichas_y_transicion_en_ventana(plugin, tmp_path):
    import json
    import os
    from pathlib import Path
    import subprocess
    import sys
    from tests.conftest import INGECAD

    modelo = tmp_path / 'modelo' / 'planos.dxf'
    resultados = []
    for perfil in ('planos', 'bim'):
        destino = tmp_path / perfil
        entorno = dict(os.environ)
        entorno.update(INGECAD_SRC=str(INGECAD), ARQ_PERFIL=perfil,
                        XDG_CONFIG_HOME=str(destino / 'config'), XDG_DATA_HOME=str(destino / 'datos'),
                        QT_QPA_PLATFORM=os.environ.get('QT_QPA_PLATFORM', 'offscreen'))
        proceso = subprocess.run([sys.executable, "-X", "utf8", '-I', str(Path(__file__).with_name('ventana_r29b.py')),
                                  str(destino), str(modelo)], env=entorno,
                                 capture_output=True, text=True, encoding="utf-8", timeout=90)
        assert proceso.returncode == 0, proceso.stdout[-1500:] + proceso.stderr[-3500:]
        datos = json.loads((destino / 'RESULTADO.json').read_text())
        assert len(datos['recorrido']) == 4 and not datos['excepciones']
        assert datos['modelo_igual'] and datos['contrato_igual'] and datos['historial_igual']
        assert datos['marca_modificado_igual']
        resultados.append(datos)
    assert resultados[0]['ids'] == resultados[1]['ids']
