# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la ficha energética conserva los datos y motivos de su dueño, sin tocar el dibujo.
import csv
import json
from types import SimpleNamespace

import pytest
from core.document import Document

from arquitectura_ingecad import expediente, he_global_modelo, perfiles
from arquitectura_ingecad.indice_orden import con_indice
from tests import test_ingecad_integration, test_v14973_ejemplos, test_v14974_persistencia

plugin = test_ingecad_integration.plugin
ejemplos = test_v14973_ejemplos.ejemplos
edificio_seis_plantas = test_v14974_persistencia.edificio_seis_plantas


@con_indice
def _medir(documento, **opciones):
    return he_global_modelo.medir(documento.doc, **opciones)


def test_trazabilidad_no_cambia_las_mediciones_del_modelo(ejemplos):
    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    base = _medir(documento)
    trazable = _medir(documento, trazabilidad=True)
    referencias = trazable.pop('exportacion')
    assert trazable == base
    for campo in ('opacos', 'huecos', 'encuentros'):
        assert len(referencias[campo]) == len(base[campo])
    assert all(fila['id'] for fila in referencias['opacos'])


@pytest.mark.parametrize('fuente', [
    'vivienda_sencilla', 'edificio_dbhr',
    pytest.param('edificio_seis_plantas', marks=pytest.mark.lenta),
])
def test_ficha_html_y_csv_conservan_datos_sin_redondear(ejemplos, request, tmp_path, fuente):
    from arquitectura_ingecad import ficha_procedimiento_simplificado as ficha

    origen = (request.getfixturevalue('edificio_seis_plantas')
              if fuente == 'edificio_seis_plantas' else ejemplos[0] / (fuente + '.dxf'))
    documento = Document.load(origen)
    huella = expediente.huella(documento.doc)
    datos = ficha.construir(documento)
    salida = ficha.escribir(datos, tmp_path / fuente)
    assert expediente.huella(documento.doc) == huella
    with salida['csv'].open(encoding='utf-8', newline='') as archivo:
        filas = list(csv.DictReader(archivo, delimiter=';'))
    assert len(filas) == len(datos['filas'])
    for original, releida in zip(datos['filas'], filas, strict=True):
        assert releida['huella_modelo'] == huella
        for campo in ('superficie_m2', 'U_W_m2K', 'longitud_m', 'psi_W_mK'):
            if original.get(campo) is None:
                assert releida[campo] == ''
            else:
                assert float(releida[campo]) == original[campo]
        if original.get('perfil_sombras') is not None:
            assert json.loads(releida['perfil_sombras']) == json.loads(
                json.dumps(original['perfil_sombras']),
            )
    html = salida['html'].read_text(encoding='utf-8')
    assert huella in html and '<table' in html and '@media print' in html
    assert any(f.get('planta') for f in datos['filas'])
    assert any(f.get('orientacion') for f in datos['filas'] if f['tipo'] == 'hueco')
    if fuente == 'edificio_dbhr':
        assert datos['clima']['invierno'] is None
        assert datos['clima']['motivo']
        assert all(f['motivo'] for f in datos['filas'] if f.get('U_W_m2K') is None)


def test_ficha_se_ofrece_solo_en_el_perfil_normativo():
    assert perfiles.minimo_de('FICHAENERGIA') == perfiles.TERMICO
    assert not perfiles.disponible('FICHAENERGIA', perfiles.PLANOS)
    assert not perfiles.disponible('FICHAENERGIA', perfiles.BIM)
    assert perfiles.disponible('-FICHAENERGIA', perfiles.TERMICO)


def test_variante_escrita_no_abre_selector_y_comparte_el_exportador(ejemplos, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    from arquitectura_ingecad import ficha_procedimiento_simplificado as ficha

    def prohibido(*_args, **_opciones):
        pytest.fail('La variante escrita no debe abrir un selector')

    monkeypatch.setattr(QFileDialog, 'getSaveFileName', prohibido)
    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    mensajes = []
    ctx = SimpleNamespace(document=documento, echo=mensajes.append, host=None, services=None)
    assert ficha.orden_texto(ctx) is None
    assert 'ruta' in mensajes[-1]
    escrita = ficha.orden_texto(ctx, str(tmp_path / 'escrita'))
    habitual = ficha.orden(ctx, str(tmp_path / 'habitual'))
    assert escrita is not None and habitual is not None
    for extension in ('html', 'csv'):
        assert escrita[extension].read_bytes() == habitual[extension].read_bytes()


def test_html_escapa_textos_del_modelo_y_no_se_inventa_las_unidades(ejemplos):
    from arquitectura_ingecad import ficha_procedimiento_simplificado as ficha

    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    datos = ficha.construir(documento)
    datos['filas'][0]['descripcion'] = '<script>alert(1)</script>'
    assert '<script>' not in ficha.contenido_html(datos)
    assert '&lt;script&gt;' in ficha.contenido_html(datos)
    documento.doc.header['$INSUNITS'] = 0
    with pytest.raises(ValueError, match='unidades.*metros'):
        ficha.construir(documento)
