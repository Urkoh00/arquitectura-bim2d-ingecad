# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: GML rechaza identificadores inválidos y declaraciones de entidades, también en UTF-16.
import xml.etree.ElementTree as ET

import pytest

from arquitectura_ingecad import parcelario

CONTORNO = [(0, 0), (4, 0), (4, 3), (0, 3)]


@pytest.mark.parametrize('identificador', ['', 'A B', 'A&B', 'A"/>', 'A<B', 'A:B'])
def test_identificador_invalido_no_genera_xml_corrupto(identificador):
    with pytest.raises(ValueError, match='identificador'):
        parcelario.escribir_gml(CONTORNO, identificador=identificador)


@pytest.mark.parametrize('identificador', ['1', 'A_21-2.3', 'parcela_Á2'])
def test_identificador_y_referencia_se_conservan(identificador):
    referencia = 'Referencia & <prueba> "literal"'
    texto = parcelario.escribir_gml(CONTORNO, identificador=identificador, referencia=referencia)
    raiz = ET.fromstring(texto)
    assert raiz.find('.//{*}localId').text == identificador
    assert parcelario.leer_gml(texto)[0]['referencia'] == referencia
    assert parcelario.leer_gml(texto)[0]['superficie'] == pytest.approx(12)


@pytest.mark.parametrize('codificacion', ['texto', 'utf-8', 'utf-16'])
@pytest.mark.parametrize('declaracion', ['<!DOCTYPE FeatureCollection>',
    '<!DOCTYPE FeatureCollection [<!ENTITY nombre "texto sustituido">]>'])
def test_gml_no_admite_dtd_ni_entidades(codificacion, declaracion):
    texto = parcelario.escribir_gml(CONTORNO)
    texto = texto[texto.index('<FeatureCollection'):]
    texto = declaracion + texto
    if codificacion != 'texto':
        texto = texto.encode(codificacion)
    with pytest.raises(ValueError, match='DTD'):
        parcelario.leer_gml(texto)
