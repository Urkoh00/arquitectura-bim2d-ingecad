# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: relee el IFC de EXPORTARBIM y contrasta identidad, relaciones y volúmenes con el modelo.
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.shape
import ifcopenshell.validate
import manifold3d
import numpy as np
import pytest
from core.document import Document

from arquitectura_ingecad import (
    architectural,
    architectural_v10,
    expediente,
    ifc_directo,
)
from tests import (
    test_ingecad_integration,
    test_v14973_ejemplos,
    test_v14974_persistencia,
)

plugin = test_ingecad_integration.plugin
ejemplos = test_v14973_ejemplos.ejemplos
edificio_seis_plantas = test_v14974_persistencia.edificio_seis_plantas


def _exportar(plugin, documento, ruta, *, validar=False):
    mensajes = []
    contexto = SimpleNamespace(document=documento, echo=mensajes.append, host=None, services=None)
    contrato = plugin.commands['EXPORTARBIM'](contexto, 'ifc', str(ruta))
    assert contrato is not None, mensajes
    modelo = ifcopenshell.open(str(ruta))
    if validar:
        errores = ifcopenshell.validate.json_logger()
        ifcopenshell.validate.validate(modelo, errores, express_rules=True)
        assert not errores.statements, errores.statements[:3]
    return contrato, modelo


def _volumen(modelo, guid, bruto=False):
    ajustes = ifcopenshell.geom.settings()
    ajustes.set('disable-opening-subtractions', bruto)
    forma = ifcopenshell.geom.create_shape(ajustes, modelo.by_guid(guid))
    return ifcopenshell.util.shape.get_volume(forma.geometry)


def _solido_mundial(modelo, guid, bruto=False):
    ajustes = ifcopenshell.geom.settings()
    ajustes.set('disable-opening-subtractions', bruto)
    ajustes.set('use-world-coords', True)
    forma = ifcopenshell.geom.create_shape(ajustes, modelo.by_guid(guid))
    geometria = forma.geometry
    solido = manifold3d.Manifold(manifold3d.Mesh64(
        vert_properties=np.array(
            ifcopenshell.util.shape.get_vertices(geometria), dtype=np.float64, order='C', copy=True,
        ),
        tri_verts=np.array(
            ifcopenshell.util.shape.get_faces(geometria), dtype=np.uint64, order='C', copy=True,
        ),
    ))
    assert solido.status() == manifold3d.Error.NoError
    return solido


def _relaciones_y_geometria(contrato, modelo):
    huecos = {h['guid']: (e, h) for e in contrato['elements'] for h in e.get('openings', [])}
    assert {h.GlobalId for h in modelo.by_type('IfcOpeningElement')} == set(huecos)
    vaciados = {r.RelatedOpeningElement.GlobalId: r.RelatingBuildingElement.GlobalId
                for r in modelo.by_type('IfcRelVoidsElement')}
    assert vaciados == {guid: elemento['guid'] for guid, (elemento, _h) in huecos.items()}
    rellenos = {r.RelatedBuildingElement.GlobalId: r.RelatingOpeningElement.GlobalId
                for r in modelo.by_type('IfcRelFillsElement')}
    assert rellenos == {e['guid']: e['fills'] for e in contrato['elements'] if e.get('fills')}
    for elemento in contrato['elements']:
        if elemento['ifc_class'] not in ('IfcWall', 'IfcSlab'):
            continue
        cantidades = elemento['quantities']
        esperado = cantidades.get('NetVolume', elemento['volume'])
        neto = _volumen(modelo, elemento['guid'])
        assert neto == pytest.approx(esperado, rel=2e-3, abs=1e-4)
        bruto = _volumen(modelo, elemento['guid'], bruto=True)
        if 'GrossVolume' in cantidades:
            volumen_bruto = cantidades['GrossVolume']
        else:
            # La losa horizontal del contrato declara área bruta y canto, no GrossVolume.
            assert elemento['ifc_class'] == 'IfcSlab'
            assert not elemento['params'].get('edges')
            volumen_bruto = cantidades['GrossArea'] * cantidades['Width']
        assert bruto == pytest.approx(volumen_bruto, rel=2e-3, abs=1e-4)
        leidas = ifcopenshell.util.element.get_psets(modelo.by_guid(elemento['guid']), qtos_only=True)
        for campo, valor in cantidades.items():
            assert any(q.get(campo) == valor for q in leidas.values())
        # El cortante sobrepasa ambas caras 1 cm para evitar caras coincidentes.
        # Otro motor mide su intersección real, no el volumen fuera del anfitrión.
        anfitrion = _solido_mundial(modelo, elemento['guid'], bruto=True)
        quitado = sum((anfitrion ^ _solido_mundial(modelo, h['guid'])).volume()
                      for h in elemento.get('openings', []))
        assert neto == pytest.approx(bruto - quitado, rel=2e-3, abs=1e-4)


def comprobar_modelo(plugin, documento, tmp_path):
    huella = expediente.huella(documento.doc)
    contrato, modelo = _exportar(plugin, documento, tmp_path / 'primero.ifc', validar=True)
    _relaciones_y_geometria(contrato, modelo)
    segundo, _modelo_segundo = _exportar(plugin, documento, tmp_path / 'segundo.ifc')
    assert expediente.huella(documento.doc) == huella
    ids = {e['id']: e['guid'] for e in contrato['elements']}
    assert ids == {e['id']: e['guid'] for e in segundo['elements']}
    assert {h['id']: h['guid'] for e in contrato['elements'] for h in e.get('openings', [])} == {
        h['id']: h['guid'] for e in segundo['elements'] for h in e.get('openings', [])
    }
    muro = next(e for e in documento.doc.modelspace()
                if (architectural.metadata(e) or {}).get('kind') == 'wall')
    architectural_v10.edit_wall(muro, name='Otro elemento editado en la prueba').do(documento)
    tercero, _modelo_tercero = _exportar(plugin, documento, tmp_path / 'tercero.ifc')
    assert ids == {e['id']: e['guid'] for e in tercero['elements']}


@pytest.mark.parametrize('nombre', [
    'vivienda_sencilla', 'edificio_dbhr',
    pytest.param('edificio_seis_plantas', marks=pytest.mark.lenta),
])
def test_relaciones_volumenes_e_identidad_estable(plugin, ejemplos, request, tmp_path, nombre):
    if nombre != 'edificio_seis_plantas':
        documento = Document.load(ejemplos[0] / (nombre + '.dxf'))
        comprobar_modelo(plugin, documento, tmp_path)
        return
    fuente = request.getfixturevalue('edificio_seis_plantas')
    script = Path(__file__).with_name('recorrido_ifc_v14974.py')
    proceso = subprocess.run(
        [sys.executable, '-X', 'utf8', '-X', 'faulthandler', str(script),
         '--archivo', str(fuente), '--salida', str(tmp_path)],
        capture_output=True, text=True, encoding='utf-8', timeout=360,
        check=False, env=dict(os.environ),
    )
    assert proceso.returncode == 0, proceso.stdout[-1000:] + proceso.stderr[-5000:]
    informe = json.loads((tmp_path / 'resultado.json').read_text(encoding='utf-8'))
    assert informe['terminado'] and informe['anfitrion'] == '0.8.3'
    assert informe['nativo'] == (os.environ['INGECAD_NATIVE'] == '1')


@pytest.mark.parametrize('valor', [0.12345678901234567, 1e-15, -1e-15, 1e-300, 12345678901234.5])
def test_real_ifc_no_redondea_el_dato(valor):
    assert float(ifc_directo.real(valor)) == valor


def test_deducciones_geometricas_no_se_redondean_al_preparar_el_ifc(ejemplos, monkeypatch):
    import importlib

    from arquitectura_ingecad import exchange

    paquete = exchange.build.__wrapped__.__globals__['__package__']
    recintos_modelo = importlib.import_module(paquete + '.recintos_modelo')

    def descontar(registro, recinto, huecos):
        return recinto, 6.580012345678

    monkeypatch.setattr(recintos_modelo, 'descontar', descontar)
    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    contrato = exchange.build(documento.doc)
    recinto = next(e for e in contrato['elements'] if e['ifc_class'] == 'IfcSpace')
    assert recinto['psets']['ARQ_Recinto']['SuperficieEscalera'] == 6.580012345678


def test_cero_en_deduccion_de_escalera_significa_que_no_la_hay(ejemplos):
    from arquitectura_ingecad import exchange

    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    contrato = exchange.build(documento.doc)
    recinto = next(e for e in contrato['elements'] if e['ifc_class'] == 'IfcSpace')
    assert recinto['psets']['ARQ_Recinto']['SuperficieEscalera'] == 0.0
