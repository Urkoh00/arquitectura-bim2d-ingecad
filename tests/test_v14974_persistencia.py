# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los datos BIM completos sobreviven al escritor real de DXF y DWG de IngeCAD.
import copy
import json
import os
from pathlib import Path

import pytest
from core import native
from core.document import Document
from core.version import __version__ as version_anfitrion
from formats.dwg_bridge import load_dwg

from arquitectura_ingecad import architectural as datos_bim
from arquitectura_ingecad import (
    expediente,
    frame,
    levels,
    parameters_arq,
    parcelario_tools,
)
from arquitectura_ingecad.geom.soldadura import TOLERANCIA
from tests import test_ingecad_integration, test_v14973_ejemplos
from tests.escenario_grande import crear_edificio

plugin = test_ingecad_integration.plugin
ejemplos = test_v14973_ejemplos.ejemplos

NOTA_LARGA = 'Comprobación sintética de conservación: ñ, á, ü. ' * 1000


def test_anfitrion_y_biblioteca_son_los_solicitados():
    import core.document

    origen = Path(os.environ['INGECAD_SRC']).resolve()
    assert Path(core.document.__file__).resolve().is_relative_to(origen)
    assert version_anfitrion == '0.8.3'
    assert os.environ['INGECAD_NATIVE'] in ('0', '1')
    assert (native.library() is not None) == (os.environ['INGECAD_NATIVE'] == '1')


@pytest.fixture(scope='module')
def edificio_seis_plantas(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp('persistencia_seis_plantas')
    edificio = crear_edificio(6)
    ruta = carpeta / 'edificio_seis_plantas.dxf'
    edificio.documento.save_as(ruta)
    return ruta


def _ampliar_para_comprobar_todos_los_registros(documento):
    dibujo = documento.doc
    # Se ensaya el desborde usando el escritor propietario, sin fabricar XDATA a mano.
    entidad = next(e for e in dibujo.modelspace() if (datos_bim.metadata(e) or {}).get('kind') == 'wall')
    registro = copy.deepcopy(datos_bim.metadata(entidad))
    registro['nota_prueba_persistencia'] = NOTA_LARGA
    datos_bim.guardar_datos_bim(dibujo.modelspace(), entidad, registro)
    assert entidad.has_extension_dict
    assert datos_bim.APPID in entidad.get_extension_dict()
    assert datos_bim.metadata(entidad)['nota_prueba_persistencia'] == NOTA_LARGA
    assert entidad.has_xdata(frame.FRAME_APPID)
    datos_parcela = {
        'referencia': 'PARCELA-SINTETICA',
        'sistema': 25830,
        'superficie_catastral': 1600.0,
        'nota_prueba': 'Texto con eñe y acentos: ñáé. ' * 30,
    }
    parcelario_tools.AsegurarCapa(parcelario_tools.CAPA_PARCELA).do(documento)
    parcela = parcelario_tools.GuardarParcela(
        None, [(-5, -5), (35, -5), (35, 35), (-5, 35)], datos_parcela,
    )
    parcela.do(documento)
    assert len(parcela.entidad.get_xdata(parcelario_tools.APPID)) > 1
    # La prueba exige catálogos explícitos, incluidos los dibujos de una sola planta.
    levels.StoreCatalog(levels.load(documento)).do(documento)
    parameters_arq.SetArchitecturalDefaults(parameters_arq.load_defaults(documento)).do(documento)
    assert levels.KEY in dibujo.rootdict
    assert parameters_arq.KEY in dibujo.rootdict


def _etiquetas(entidad, appid):
    if not entidad.has_xdata(appid):
        return []
    return [(t.code, list(t.value) if t.code in (1011, 1012) else t.value)
            for t in entidad.get_xdata(appid)]


def capturar(documento):
    elementos = []
    parcelas = []
    for entidad in documento.doc.modelspace():
        registro = datos_bim.metadata(entidad)
        if registro is not None:
            elementos.append({
                'tipo_dxf': entidad.dxftype(),
                'datos': registro,
                'marco': _etiquetas(entidad, frame.FRAME_APPID),
            })
        if entidad.has_xdata(parcelario_tools.APPID):
            parcelas.append({
                'anillo': parcelario_tools.anillo_de(entidad),
                'datos': parcelario_tools.datos_de(entidad),
            })
    assert elementos and parcelas
    assert any(e['datos'].get('nota_prueba_persistencia') == NOTA_LARGA for e in elementos)
    return {
        'elementos': sorted(elementos, key=lambda e: json.dumps(e, sort_keys=True)),
        'parcelas': parcelas,
        'niveles': levels.load(documento),
        'parametros': parameters_arq.load_defaults(documento),
        'huella_modelo': expediente.huella(documento.doc),
    }


def comprobar_igualdad(antes, despues):
    elementos_antes = antes.pop('elementos')
    elementos_despues = despues.pop('elementos')
    assert despues == antes
    assert len(elementos_despues) == len(elementos_antes)
    for anterior, actual in zip(elementos_antes, elementos_despues, strict=True):
        marco_antes = anterior.pop('marco')
        marco_despues = actual.pop('marco')
        assert actual == anterior
        assert len(marco_despues) == len(marco_antes)
        for (codigo_antes, valor_antes), (codigo_despues, valor_despues) in zip(
                marco_antes, marco_despues, strict=True):
            assert codigo_despues == codigo_antes
            if codigo_antes in (1011, 1012, 1040):
                # DWG vuelve a expresar coordenadas binarias en decimal; no son JSON BIM.
                assert valor_despues == pytest.approx(valor_antes, abs=TOLERANCIA, rel=0)
            else:
                assert valor_despues == valor_antes


@pytest.mark.parametrize('formato', ['dxf', 'dwg'])
@pytest.mark.parametrize('modelo', [
    'vivienda_sencilla',
    'edificio_dbhr',
    pytest.param('edificio_seis_plantas', marks=pytest.mark.lenta),
])
def test_guardar_y_abrir_conserva_datos_marcos_y_catalogos(
        plugin, ejemplos, request, tmp_path, modelo, formato):
    if modelo == 'edificio_seis_plantas':
        fuente = request.getfixturevalue('edificio_seis_plantas')
    else:
        fuente = ejemplos[0] / (modelo + '.dxf')
    documento = Document.load(fuente)
    _ampliar_para_comprobar_todos_los_registros(documento)
    antes = capturar(documento)
    destino = tmp_path / f'{modelo} con eñe ñ.{formato}'
    assert documento.solids_lost_in(destino) == 0
    assert documento.civil_objects_lost_in(destino) == 0
    motor, avisos = documento.save_as(destino)
    assert motor == ('libredwg' if formato == 'dwg' else 'dxf')
    assert not avisos, avisos
    # La ventana abre DWG mediante el puente; Document.load solo admite DXF.
    recuperado = load_dwg(destino) if formato == 'dwg' else Document.load(destino)
    comprobar_igualdad(antes, capturar(recuperado))
