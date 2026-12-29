# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las partidas del IFC conservan función y cantidades de MEDICIONESARQ y del BC3 real.
import copy
from decimal import Decimal
from types import SimpleNamespace

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.shape
import pytest
from core.document import Document

from arquitectura_ingecad import expediente, mediciones, parameters_arq
from tests import (
    test_ingecad_integration,
    test_v14973_ejemplos,
    test_v14974_persistencia,
)
from tests.lector_bc3_independiente import Precision, comparar_cantidad, leer

plugin = test_ingecad_integration.plugin
ejemplos = test_v14973_ejemplos.ejemplos
edificio_seis_plantas = test_v14974_persistencia.edificio_seis_plantas


def _cantidades_ifc(elemento):
    grupos = ifcopenshell.util.element.get_psets(elemento, qtos_only=True)
    return {nombre: valor for grupo in grupos.values() for nombre, valor in grupo.items()
            if nombre != 'id'}


def _dimensiones_hueco(elemento):
    if not elemento.is_a('IfcOpeningElement'):
        cantidades = _cantidades_ifc(elemento)
        return cantidades['Width'], None, cantidades['Height']
    forma = ifcopenshell.geom.create_shape(ifcopenshell.geom.settings(), elemento)
    vertices = ifcopenshell.util.shape.get_vertices(forma.geometry)
    # Los cortantes rectangulares de estos modelos están en su marco local de muro.
    return (float(vertices[:, 0].max() - vertices[:, 0].min()), None,
            float(vertices[:, 2].max() - vertices[:, 2].min()))


def _dimensiones_geometricas(modelo, funcion, linea):
    elemento = modelo.by_guid(linea['guid'])
    if linea['uds'] < 0:
        return _dimensiones_hueco(elemento)
    cantidades = _cantidades_ifc(elemento)
    if funcion == 'muro':
        largo = cantidades['GrossFootprintArea'] / cantidades['Width']
        return largo, None, cantidades['GrossSideArea'] / largo
    if funcion == 'suelo':
        datos = ifcopenshell.util.element.get_psets(elemento)['ARQ_Recinto']
        # La geometría del IfcSpace ocupa el aire; una escalera no es suelo de acabado.
        area = cantidades['NetFloorArea'] - datos['SuperficieEscalera']
        if datos['ArmariosEnSuperficieUtil'] == 'descuentan':
            area -= datos['SuperficieArmarios']
        return area, None, None
    assert funcion == 'pared'
    # El contorno útil rodea también las deducciones de escaleras; no son paredes nuevas.
    return cantidades['GrossPerimeter'], None, cantidades['Height']


def asignar_partidas(documento):
    grupos, _avisos = mediciones.medir(documento.doc)
    valores = parameters_arq.load_defaults(documento)
    esperadas = {}
    for grupo in grupos:
        funcion = grupo.clave.split('|')[0]
        if funcion not in ('muro', 'suelo', 'pared'):
            continue
        codigo = 'PRUEBA-' + funcion.upper()
        partida = {
            'codigo': codigo, 'unidad': 'm2', 'resumen': 'Acabado de ' + funcion,
            'capitulo': 'REV', 'titulo': 'Revestimientos de prueba',
            'factor': 1.15, 'huecos': 0.0,
        }
        valores = mediciones.asignar(valores, grupo, partida)
        esperadas[codigo] = esperadas.get(codigo, Decimal('0.00')) + grupo.cantidad(
            'm2', factor=1.15, descuento=0.0,
        )
    assert esperadas
    parameters_arq.SetArchitecturalDefaults(valores).do(documento)
    return esperadas


@pytest.mark.parametrize('modelo', [
    'vivienda_sencilla', 'edificio_dbhr',
    pytest.param('edificio_seis_plantas', marks=pytest.mark.lenta),
])
def test_partidas_ifc_y_bc3_tienen_funcion_y_misma_cantidad(
        plugin, ejemplos, request, tmp_path, monkeypatch, modelo):
    fuente = (request.getfixturevalue('edificio_seis_plantas')
              if modelo == 'edificio_seis_plantas' else ejemplos[0] / (modelo + '.dxf'))
    documento = Document.load(fuente)
    esperadas = asignar_partidas(documento)
    huella = expediente.huella(documento.doc)
    mensajes = []
    contexto = SimpleNamespace(document=documento, echo=mensajes.append, host=None, services=None)
    ruta = tmp_path / 'partidas.ifc'
    contrato = plugin.commands['EXPORTARBIM'](contexto, 'ifc', str(ruta))
    assert contrato is not None, mensajes
    modelo_ifc = ifcopenshell.open(str(ruta))
    funciones = set()
    por_codigo = {}
    factores = {}
    for elemento in modelo_ifc.by_type('IfcObject'):
        datos = ifcopenshell.util.element.get_psets(elemento).get('ARQ_Partidas', {})
        for clave, codigo in datos.items():
            if not clave.endswith('_Codigo'):
                continue
            prefijo = clave.removesuffix('_Codigo')
            funcion = datos[prefijo + '_Funcion']
            assert funcion and codigo == 'PRUEBA-' + funcion.upper()
            assert datos[prefijo + '_Unidad'] == 'm2'
            assert datos[prefijo + '_Factor'] == 1.15
            assert datos[prefijo + '_LimiteHuecos'] == 0.0
            assert prefijo + '_Cantidad' not in datos
            funciones.add(funcion)
            assert codigo not in por_codigo or por_codigo[codigo] == funcion
            por_codigo[codigo] = funcion
            assert codigo not in factores or factores[codigo] == datos[prefijo + '_Factor']
            factores[codigo] = datos[prefijo + '_Factor']
    assert {'suelo', 'pared'} <= funciones
    assert set(por_codigo) == set(esperadas)
    # La base es sintética: comprueba también el texto, sin depender de un catálogo privado.
    textos = {codigo: 'Texto de prueba para ' + codigo for codigo in esperadas}
    monkeypatch.setattr(mediciones, 'abrir_base', lambda: SimpleNamespace(textos=textos))
    bc3 = tmp_path / 'partidas.bc3'
    mediciones.exportar(documento, bc3)
    conceptos, leidos, cantidades_bc3, precision, por_linea = leer(bc3)
    assert {codigo: cantidades_bc3[codigo] for codigo in esperadas} == esperadas
    assert {codigo: leidos[codigo] for codigo in esperadas} == textos
    for codigo in esperadas:
        assert conceptos[codigo]['unidad'] == 'm2'
        assert conceptos[codigo]['resumen'] == 'Acabado de ' + codigo.removeprefix('PRUEBA-').lower()
        for linea in por_linea[codigo]:
            dimensiones = _dimensiones_geometricas(modelo_ifc, por_codigo[codigo], linea)
            partes = factores[codigo] * (-1 if linea['uds'] < 0 else 1)
            comparar_cantidad(dimensiones, partes, linea['cantidad'], precision,
                              conceptos[codigo]['unidad'])
    assert expediente.huella(documento.doc) == huella


def test_ifc_sin_asignaciones_no_inventa_partidas(plugin, ejemplos, tmp_path):
    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    antes = copy.deepcopy(parameters_arq.load_defaults(documento))
    ctx = SimpleNamespace(document=documento, echo=lambda _m: None, host=None, services=None)
    contrato = plugin.commands['EXPORTARBIM'](ctx, 'ifc', str(tmp_path / 'sin_partidas.ifc'))
    assert contrato is not None
    assert all('ARQ_Partidas' not in e['psets'] for e in contrato['elements'])
    assert parameters_arq.load_defaults(documento) == antes


@pytest.mark.parametrize('unidad', ['m', 'm2', 'm3', 'ud', 'kg'])
@pytest.mark.parametrize('registro', [None, ['K', ''], ['K', '2\\3\\']])
def test_sin_decimales_de_cantidad_se_rechaza_con_mensaje(unidad, registro):
    with pytest.raises(ValueError, match=r'~K no declara decimales.*' + unidad):
        comparar_cantidad((1.0,), 1, Decimal(1), Precision(registro), unidad)


def test_el_contraste_usa_la_precision_declarada_y_no_un_valor_fijo():
    precision = Precision(['K', '2\\4\\3\\'])
    comparar_cantidad((1.23456789,), 1, Decimal('1.235'), precision, 'm2')
    with pytest.raises(AssertionError, match='~K declara 3 decimales'):
        comparar_cantidad((1.23456789,), 1, Decimal('1.23'), precision, 'm2')


def test_media_exacta_del_edificio_de_seis_plantas():
    dimensiones = (Decimal('3.9625'), None, Decimal('2.7'))
    partes = Decimal('1.15')
    precision = Precision(['K', '2\\3\\2\\'])
    comparar_cantidad(dimensiones, partes, Decimal('12.31'), precision, 'm2')
    assert dimensiones == (Decimal('3.9625'), None, Decimal('2.7'))
    assert partes == Decimal('1.15')


@pytest.mark.parametrize('campos,nombre', [
    ('\\3\\2\\', 'partes iguales'), ('2\\\\2\\', 'dimensiones'),
])
def test_sin_precision_de_un_factor_no_se_inventa_otro_valor(campos, nombre):
    with pytest.raises(ValueError, match='~K no declara decimales de ' + nombre):
        comparar_cantidad((3.9625, None, 2.7), 1.15, Decimal('12.31'),
                          Precision(['K', campos]), 'm2')
