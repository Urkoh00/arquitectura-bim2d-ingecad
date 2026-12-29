# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: valida el contrato publicado y la estabilidad del expediente por el camino de escritura.
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import jsonschema
import pytest
from core.document import Document

from arquitectura_ingecad import expediente
from tests import (
    test_ingecad_integration,
    test_v14973_ejemplos,
    test_v14974_persistencia,
)

plugin = test_ingecad_integration.plugin
ejemplos = test_v14973_ejemplos.ejemplos
edificio_seis_plantas = test_v14974_persistencia.edificio_seis_plantas


@pytest.fixture(scope='module')
def esquema():
    ruta = Path(__file__).resolve().parents[1] / 'docs/arqexp_v1.schema.json'
    datos = json.loads(ruta.read_text(encoding='utf-8'))
    jsonschema.Draft202012Validator.check_schema(datos)
    return jsonschema.Draft202012Validator(datos)


@pytest.mark.parametrize('nombre', ['ejemplo_v1.arqexp', 'ejemplo_v1_DBHR.arqexp'])
def test_ejemplos_generados_cumplen_el_esquema_publicado(ejemplos, esquema, nombre):
    esquema.validate(ejemplos[1][nombre])


@pytest.mark.parametrize('modelo', [
    'vivienda_sencilla', 'edificio_dbhr',
    pytest.param('edificio_seis_plantas', marks=pytest.mark.lenta),
])
def test_dos_exportaciones_consecutivas_conservan_huellas(
        plugin, ejemplos, request, tmp_path, esquema, modelo):
    fuente = (request.getfixturevalue('edificio_seis_plantas')
              if modelo == 'edificio_seis_plantas' else ejemplos[0] / (modelo + '.dxf'))
    documento = Document.load(fuente)
    antes = expediente.huella(documento.doc)
    mensajes = []
    contexto = SimpleNamespace(document=documento, echo=mensajes.append, host=None, services=None)
    exportados = []
    for nombre in ('primero.arqexp', 'segundo.arqexp'):
        ruta = plugin.commands['-EXPEDIENTEARQ'](contexto, str(tmp_path / nombre))
        assert ruta is not None, mensajes
        exportados.append(json.loads(ruta.read_text(encoding='utf-8')))
    primero, segundo = exportados
    for datos in (primero, segundo):
        esquema.validate(datos)
        assert datos['huella_modelo'] == antes
        assert expediente.validar(datos) == []
    assert primero['huella_contenido'] == segundo['huella_contenido']
    assert expediente.huella(documento.doc) == antes


@pytest.mark.parametrize('campo,valor', [
    ('esquema', 'inventado/1'), ('huella_modelo', 'no es una huella'),
    ('comprobaciones', None), ('generador', []),
])
def test_esquema_rechaza_contratos_mal_formados(ejemplos, esquema, campo, valor):
    datos = copy.deepcopy(ejemplos[1]['ejemplo_v1.arqexp'])
    datos[campo] = valor
    assert list(esquema.iter_errors(datos))


def test_dato_energetico_desconocido_sigue_nulo_con_motivo(ejemplos, esquema):
    datos = ejemplos[1]['ejemplo_v1_DBHR.arqexp']
    esquema.validate(datos)
    demanda = datos['datos_calculo']['demanda_acs']
    assert demanda['energia_mensual_kWh'] is None
    assert demanda['motivo_energia']
    assert demanda['perdidas_mensual_kWh'] is None
    assert demanda['motivo_perdidas']
    sin_dato = [fila for fila in datos['envolvente'] if fila['U_W_m2K'] is None]
    assert sin_dato and all(fila['motivo_U'] for fila in sin_dato)
