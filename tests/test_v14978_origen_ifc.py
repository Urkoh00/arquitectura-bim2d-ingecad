# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el IFC directo identifica el mismo modelo que el expediente, sin cambiar sus identidades.
import datetime
import json

import ifcopenshell
import ifcopenshell.util.element
import ifcopenshell.validate
import pytest
from core.document import Document

from arquitectura_ingecad import (
    architectural,
    architectural_v10,
    exchange,
    expediente,
    ifc_directo,
    version_actual,
)
from tests import (
    test_ingecad_integration,
    test_v14973_ejemplos,
    test_v14974_persistencia,
)
from tests.test_v14974_ifc_por_orden import _exportar

plugin = test_ingecad_integration.plugin
ejemplos = test_v14973_ejemplos.ejemplos
edificio_seis_plantas = test_v14974_persistencia.edificio_seis_plantas


def origen(modelo):
    proyecto, = modelo.by_type('IfcProject')
    datos = ifcopenshell.util.element.get_psets(proyecto)['ARQ_Origen']
    return {clave: valor for clave, valor in datos.items() if clave != 'id'}


@pytest.mark.parametrize('nombre', [
    'vivienda_sencilla', 'edificio_dbhr',
    pytest.param('edificio_seis_plantas', marks=pytest.mark.lenta),
])
@pytest.mark.parametrize('via', ['api', 'orden'])
def test_ifc_y_expediente_identifican_el_mismo_modelo(
        plugin, ejemplos, request, tmp_path, nombre, via):
    fuente = (request.getfixturevalue('edificio_seis_plantas')
              if nombre == 'edificio_seis_plantas' else ejemplos[0] / (nombre + '.dxf'))
    documento = Document.load(fuente)
    esperado = expediente.construir(documento)['huella_modelo']
    ruta = tmp_path / 'modelo.ifc'
    if via == 'orden':
        _contrato, modelo = _exportar(plugin, documento, ruta)
    else:
        exchange.write(documento.doc, None, ifc=ruta)
        modelo = ifcopenshell.open(str(ruta))
    assert origen(modelo) == {
        'HuellaModelo': esperado,
        'Generador': 'ARQBIM-CTEX ' + version_actual(),
        'EsquemaExpediente': expediente.ESQUEMA,
    }
    errores = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(modelo, errores, express_rules=True)
    assert errores.statements == []
    assert expediente.huella(documento.doc) == esperado


def test_repetir_exportacion_no_cambia_huella_ni_globalid_y_editar_si(
        ejemplos, tmp_path):
    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    modelos = []
    for numero in (1, 2):
        ruta = tmp_path / f'modelo_{numero}.ifc'
        exchange.write(documento.doc, None, ifc=ruta)
        modelos.append(ifcopenshell.open(str(ruta)))
    assert origen(modelos[0]) == origen(modelos[1])
    identidades = [{e.GlobalId for e in modelo.by_type('IfcRoot')} for modelo in modelos]
    assert identidades[0] == identidades[1]
    muro = next(e for e in documento.doc.modelspace()
                if (architectural.metadata(e) or {}).get('kind') == 'wall')
    architectural_v10.edit_wall(muro, name='Edición sintética de la fachada').do(documento)
    ruta = tmp_path / 'editado.ifc'
    exchange.write(documento.doc, None, ifc=ruta)
    editado = ifcopenshell.open(str(ruta))
    assert origen(editado)['HuellaModelo'] != origen(modelos[0])['HuellaModelo']
    assert origen(editado)['HuellaModelo'] == expediente.construir(documento)['huella_modelo']
    assert {e.GlobalId for e in editado.by_type('IfcRoot')} == identidades[0]


def test_escritor_de_contrato_recibe_la_huella_sin_inventar_otra_formula(ejemplos):
    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    contrato = exchange.build(documento.doc)
    huella = expediente.huella(documento.doc)
    fecha = datetime.datetime(2027, 1, 1, tzinfo=datetime.UTC)
    primero, _ = ifc_directo.texto(contrato, huella_modelo=huella, fecha=fecha)
    segundo, _ = ifc_directo.texto(contrato, huella_modelo=huella, fecha=fecha)
    anterior, _ = ifc_directo.texto(contrato, fecha=fecha)
    assert primero == segundo
    # La procedencia se añade tras las entidades existentes; no se renumeran
    # ni cambian sus atributos para introducir el nuevo conjunto.
    assert primero.startswith(anterior.rsplit('ENDSEC;', 1)[0])
    assert origen(ifcopenshell.file.from_string(primero))['HuellaModelo'] == huella


def test_origen_no_añade_claves_al_contrato_arqbim(ejemplos, tmp_path):
    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    solo = tmp_path / 'solo.arqbim'
    ambos = tmp_path / 'ambos.arqbim'
    exchange.write(documento.doc, solo)
    exchange.write(documento.doc, ambos, ifc=tmp_path / 'modelo.ifc')
    assert json.loads(solo.read_text()) == json.loads(ambos.read_text())
