# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la opción energética conserva la envolvente de HE y cierra los límites de cada espacio.
import json
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

import ifcopenshell
import ifcopenshell.util.element
import ifcopenshell.util.placement
import ifcopenshell.validate
import pytest
from core.document import Document

from arquitectura_ingecad import expediente, he_global_modelo
from arquitectura_ingecad.geom.soldadura import es_estanco
from arquitectura_ingecad.geom.solids import face_volume, normal_newell
from arquitectura_ingecad.indice_orden import con_indice
from tests import (
    test_ingecad_integration,
    test_v14973_ejemplos,
    test_v14974_persistencia,
)

plugin = test_ingecad_integration.plugin
ejemplos = test_v14973_ejemplos.ejemplos
edificio_seis_plantas = test_v14974_persistencia.edificio_seis_plantas


@con_indice
def _medir(documento):
    return he_global_modelo.medir(documento.doc)


@pytest.mark.parametrize('nombre', [
    'vivienda_sencilla', 'edificio_dbhr',
    pytest.param('edificio_seis_plantas', marks=pytest.mark.lenta),
])
def test_ifc_energia_esta_cerrado_y_coincide_con_el_modelo_he(
        plugin, ejemplos, request, tmp_path, nombre):
    fuente = (request.getfixturevalue('edificio_seis_plantas')
              if nombre == 'edificio_seis_plantas' else ejemplos[0] / (nombre + '.dxf'))
    if nombre == 'edificio_seis_plantas':
        script = Path(__file__).with_name('recorrido_energia_v14974.py')
        proceso = subprocess.run(
            [sys.executable, '-X', 'utf8', '-I', '-X', 'faulthandler', str(script),
             str(fuente), str(tmp_path)],
            capture_output=True, text=True, encoding='utf-8', timeout=360,
            check=False, env=dict(os.environ),
        )
        assert proceso.returncode == 0, proceso.stdout[-1000:] + proceso.stderr[-5000:]
        assert json.loads((tmp_path / 'resultado.json').read_text(encoding='utf-8'))['terminado']
        return
    comprobar_modelo(plugin, Document.load(fuente), tmp_path)


def comprobar_modelo(plugin, documento, tmp_path):
    huella = expediente.huella(documento.doc)
    mensajes = []
    ctx = SimpleNamespace(document=documento, echo=mensajes.append, host=None, services=None,
                          sin_dialogos=True)
    ruta = tmp_path / 'energia.ifc'
    contrato = plugin.commands['EXPORTARBIM'](ctx, 'ifc', 'energia=si', str(ruta))
    assert contrato is not None, mensajes
    modelo = ifcopenshell.open(str(ruta))
    limites = modelo.by_type('IfcRelSpaceBoundary2ndLevel')
    assert limites
    errores = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(modelo, errores, express_rules=True)
    assert not errores.statements, errores.statements[:3]
    caras = defaultdict(list)
    areas = defaultdict(float)
    releidas = defaultdict(list)
    por_guid = {e['guid']: e for e in contrato['elements']}
    for limite in contrato['ifc_energia']['limites']:
        caras[limite['recinto']].append((limite['cara']['outer'], limite['cara']['holes']))
        if limite['envolvente']:
            area = normal_newell(limite['cara']['outer'])[1]
            area -= sum(normal_newell(h)[1] for h in limite['cara']['holes'])
            areas[limite['tipo']] += area
    for elemento in contrato['elements']:
        if elemento['id'] not in caras:
            continue
        assert face_volume(caras[elemento['id']]) == pytest.approx(elemento['volume'], abs=1e-5)
    esperado = defaultdict(float)
    medicion = _medir(documento)
    for fila in medicion['opacos']:
        esperado[fila['tipo']] += fila['area']
    esperado['hueco'] = sum(fila['area'] for fila in medicion['huecos'])
    assert dict(areas) == pytest.approx(dict(esperado), abs=1e-5)
    for limite in limites:
        assert limite.ConnectionGeometry.SurfaceOnRelatingElement.is_a('IfcCurveBoundedPlane')
        assert limite.RelatedBuildingElement is not None
        superficie = limite.ConnectionGeometry.SurfaceOnRelatingElement
        transformacion = (
            ifcopenshell.util.placement.get_local_placement(limite.RelatingSpace.ObjectPlacement)
            @ ifcopenshell.util.placement.get_axis2placement(superficie.BasisSurface.Position)
        )

        def puntos(lazo, transformacion=transformacion):
            return [tuple(float(c) for c in (transformacion @ (*p.Coordinates, 0.0, 1.0))[:3])
                    for p in lazo.Points[:-1]]

        releidas[limite.RelatingSpace.GlobalId].append((
            puntos(superficie.OuterBoundary), [puntos(lazo) for lazo in superficie.InnerBoundaries],
        ))
        if limite.CorrespondingBoundary is not None:
            assert limite.CorrespondingBoundary.CorrespondingBoundary == limite
            assert limite.InternalOrExternalBoundary == 'INTERNAL'
    for guid, superficies in releidas.items():
        assert es_estanco(superficies)[0]
        assert face_volume(superficies) == pytest.approx(por_guid[guid]['volume'], abs=1e-5)
    assert expediente.huella(documento.doc) == huella


def test_exportacion_habitual_no_activa_la_opcion(plugin, ejemplos, tmp_path):
    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    ctx = SimpleNamespace(document=documento, echo=lambda _m: None, host=None, services=None)
    ruta = tmp_path / 'habitual.ifc'
    contrato = plugin.commands['EXPORTARBIM'](ctx, 'ifc', str(ruta))
    assert contrato is not None and 'ifc_energia' not in contrato
    assert not ifcopenshell.open(str(ruta)).by_type('IfcRelSpaceBoundary2ndLevel')


def test_u_del_dueno_llega_al_pset_estandar_sin_perder_precision(ejemplos, tmp_path, monkeypatch):
    from arquitectura_ingecad import exchange

    transmitancia = 0.321987654321987
    monkeypatch.setattr(he_global_modelo, '_u_capas', lambda *_a: (transmitancia, ''))
    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    ruta = tmp_path / 'prestaciones.ifc'
    exchange.write(documento.doc, None, ifc=ruta, ifc_energia=True)
    modelo = ifcopenshell.open(str(ruta))
    for muro in modelo.by_type('IfcWall'):
        datos = ifcopenshell.util.element.get_psets(muro)['Pset_WallCommon']
        assert datos['ThermalTransmittance'] == transmitancia
        assert datos['IsExternal'] is True


def test_rechazo_energetico_no_reemplaza_un_archivo_previo(ejemplos, tmp_path):
    from arquitectura_ingecad import exchange

    documento = Document.load(ejemplos[0] / 'vivienda_sencilla.dxf')
    ruta = tmp_path / 'anterior.ifc'
    ruta.write_bytes(b'Entrega anterior')
    with pytest.raises(ValueError, match='todas las familias'):
        exchange.write(documento.doc, None, ifc=ruta, ifc_energia=True, familias=['muros'])
    assert ruta.read_bytes() == b'Entrega anterior'
    documento.doc.header['$INSUNITS'] = 0
    with pytest.raises(ValueError, match='explícitamente.*metros'):
        exchange.write(documento.doc, None, ifc=ruta, ifc_energia=True)
    assert ruta.read_bytes() == b'Entrega anterior'


def test_ficha_ofrece_energia_solo_en_normativa_y_nunca_marcada_por_defecto(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication

    from arquitectura_ingecad import bim_export
    from tests.escenario_auditoria4 import Sesion

    _app = QApplication.instance() or QApplication([])
    with Sesion() as sesion:
        for perfil, oculta in (('termico', False), ('bim', True), ('planos', True)):
            monkeypatch.setenv('ARQ_PERFIL', perfil)
            ficha = bim_export.formulario(sesion.ctx, tmp_path / perfil, 'ifc')
            casilla = ficha._arq['ifc_energia']
            assert casilla.isHidden() == oculta
            assert not casilla.isChecked()
            ficha.deleteLater()
