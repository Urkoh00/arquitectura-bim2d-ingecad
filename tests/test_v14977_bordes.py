# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: datos mal formados y errores recuperables conservan la orden y sus valores.
from copy import deepcopy
from types import SimpleNamespace

import pytest

from tests.test_ingecad_integration import plugin


@pytest.mark.parametrize('texto,esperado', [(' sí ', True), (' no ', False), (' TRUE\n', True)])
def test_logicos_admiten_espacios(plugin, texto, esperado):
    from arquitectura_ingecad.linea_campos import Campo

    assert Campo('dato', 'Dato', 'logico').leer(texto) is esperado


def test_enter_valida_sin_redondear_el_valor_original(plugin):
    from arquitectura_ingecad.linea_campos import Campo, PreguntasTexto

    class Pregunta(PreguntasTexto):
        def _avanzar_texto(self):
            pass

    pregunta = Pregunta()
    pregunta._campos_texto = [Campo('largo', 'Longitud', 'numero', minimo=0)]
    pregunta._indice_texto = 0
    pregunta._valores_texto = {'largo': 0.123456789012345}
    pregunta._cambiar_texto = None
    pregunta.on_enter()
    assert pregunta._valores_texto['largo'] == 0.123456789012345


@pytest.mark.parametrize('cambio', [None, [], 'cambio', {}, {'id': []},
    {'id': 'uno', 'before': None}, {'id': 'uno', 'before': []},
    {'id': [], 'before': {'id': [], 'kind': 'wall'}, 'fields': {'height': {}}},
    {'id': 'uno', 'before': {'id': 'uno', 'kind': 'wall'}, 'fields': []},
    {'id': 'uno', 'before': {'id': 'uno', 'kind': 'wall'}, 'fields': {'height': None}},
    {'id': 'uno', 'before': {'id': 'uno', 'kind': 'wall'}, 'fields': {'height': []}},
])
def test_cambios_mal_formados_se_rechazan_con_valueerror(plugin, cambio):
    from arquitectura_ingecad.roundtrip_model import validate_changes

    datos = dict(format='arqcambios', version=1, changes=[cambio], source_id='origen',
                 fingerprint='a' * 64, catalog={})
    with pytest.raises(ValueError):
        validate_changes(datos)


@pytest.mark.parametrize('respuesta', [None, {'elements': []}, OSError('Sin permiso')])
def test_exportar_solo_recuerda_la_preferencia_si_termina_bien(plugin, monkeypatch, respuesta):
    from arquitectura_ingecad import bim_export, linea_archivos

    eventos = []

    def exportar(*args, **kwargs):
        eventos.append('exportar')
        if isinstance(respuesta, OSError):
            raise respuesta
        return respuesta

    monkeypatch.setattr(bim_export, 'exportar_bim', exportar)
    monkeypatch.setattr(bim_export, 'recordar_salida', lambda salida: eventos.append(salida))
    contexto = SimpleNamespace(echo=lambda mensaje: None, finish=lambda: None)
    herramienta = SimpleNamespace(ctx=contexto, _problemas=[])
    linea_archivos.ArchivoTexto._exportar(herramienta, dict(ruta='salida.ifc', salida='ifc'))
    assert eventos == (['exportar', 'ifc'] if isinstance(respuesta, dict) else ['exportar'])


@pytest.mark.parametrize('clase', [OSError, UnicodeError])
def test_sincronizar_error_de_ruta_repite_el_campo(plugin, monkeypatch, clase):
    from arquitectura_ingecad import linea_archivos, roundtrip
    from arquitectura_ingecad.linea_campos import ErrorValidacionCampo

    def fallo(*args):
        raise clase('No se puede leer')

    monkeypatch.setattr(roundtrip, 'leer_cambios', fallo)
    contexto = SimpleNamespace(document=SimpleNamespace(doc=None))
    herramienta = SimpleNamespace(ctx=contexto)
    with pytest.raises(ErrorValidacionCampo) as error:
        linea_archivos.ArchivoTexto._leer_cambios(herramienta, {'ruta': 'cambios.arqcambios'})
    assert error.value.clave == 'ruta'


def test_franjas_omitidas_no_inventan_aislamiento(plugin):
    from arquitectura_ingecad.recubrimientos_pilar import resolver_franjas
    from arquitectura_ingecad.geom.soldadura import TOLERANCIA

    datos, avisos = resolver_franjas(dict(id='pilar', height=TOLERANCIA / 2), [])
    assert datos['insulation_bands'] == []
    assert datos['insulation_resolved_thickness'] == 0
    assert avisos


@pytest.mark.parametrize('clase,medidas,params', [
    ('IfcWall', {'Width': 0, 'GrossFootprintArea': 0, 'GrossSideArea': 0}, {}),
    ('IfcWall', {'Width': 0.2, 'GrossFootprintArea': 0, 'GrossSideArea': 0}, {}),
    ('IfcColumn', {'Length': 0, 'CrossSectionArea': 0.1, 'NetWeight': 1}, {}),
    ('IfcMember', {'Length': 0, 'CrossSectionArea': 0.1, 'NetWeight': 1, 'GrossWeight': 1}, {}),
])
def test_mediciones_no_divide_por_medidas_degeneradas(plugin, clase, medidas, params):
    from arquitectura_ingecad.mediciones import _elemento

    elemento = dict(id='elemento', name='Prueba', ifc_class=clase, quantities=medidas, params=params)
    with pytest.raises(ValueError, match='positiv'):
        _elemento(elemento)


def test_espesor_cambiado_informa_sobre_la_retirada_de_capas(plugin, caplog):
    from tests.test_r21_roundtrip import fixture, module

    sesion, contexto, muro, _ = fixture(plugin)
    arquitectura = module(sesion, 'architectural_v10')
    cambio = arquitectura.edit_wall(muro, layers=[[0.3, 'Material']])
    cambio.do(sesion.document)
    origen = module(sesion, 'roundtrip').snapshot(sesion.document.doc)
    modelo = module(sesion, 'roundtrip_model')
    nuevo, _ = modelo.propose(origen, sesion.meta(muro)['id'], {'thickness': 0.4})
    assert 'layers' not in nuevo['records'][sesion.meta(muro)['id']]
    editar = arquitectura.edit_wall(muro, thickness=0.4)
    assert editar.avisos
    assert any('capas' in registro.message for registro in caplog.records)


def test_selector_ausente_se_limpia_y_devuelve_false(plugin):
    from arquitectura_ingecad.controles import seleccionar_dato

    class Selector:
        def __init__(self):
            self.indice = 0

        def findData(self, valor):
            return 1 if valor == 'conocido' else -1

        def setCurrentIndex(self, indice):
            self.indice = indice

    selector = Selector()
    assert seleccionar_dato(selector, 'conocido') is True
    assert selector.indice == 1
    assert seleccionar_dato(selector, 'desconocido') is False
    assert selector.indice == -1


def test_omisiones_del_detector_no_sobreviven_a_un_fallo(plugin, monkeypatch):
    from arquitectura_ingecad.vendor import walldetect

    class Dibujo:
        header = {'$INSUNITS': 6}

        def __init__(self, roto):
            self.roto = roto

        def modelspace(self):
            if self.roto:
                yield SimpleNamespace(dxftype=lambda: 'LINE', dxf=SimpleNamespace(get=lambda *args: '0'))
                raise RuntimeError('Lectura interrumpida')

    monkeypatch.setattr(walldetect, '_open', lambda ruta: Dibujo(str(ruta) == 'roto.dxf'))
    with pytest.raises(RuntimeError, match='interrumpida'):
        walldetect.read('roto.dxf')
    assert walldetect.read('sano.dxf')['skipped'] == []


def test_detect_all_limpia_las_omisiones_en_finally(plugin, monkeypatch):
    from arquitectura_ingecad import convert_tools

    def fallo(*args):
        convert_tools.OMITIDOS.append('Bloque no leído')
        raise RuntimeError('Detección interrumpida')

    monkeypatch.setattr(convert_tools, 'collect', fallo)
    with pytest.raises(RuntimeError, match='interrumpida'):
        convert_tools.detect_all(None, (0, 0), (1, 1))
    assert convert_tools.OMITIDOS == []
