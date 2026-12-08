# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: PROYECTOARQ (zona del Anejo B, datos de partida) y CARAEXTERIOR (cara exterior con motivo).
import uuid

import ezdxf
import pytest

from arquitectura_ingecad import architectural as arq
from arquitectura_ingecad import datos_partida as DP
from arquitectura_ingecad import parameters_arq as P
from arquitectura_ingecad import zonas_climaticas as Z
from tests.test_v14901_alzado_esquinas import planta


@pytest.mark.parametrize('provincia, altitud, zona', [
    ('Madrid', 657, 'D3'), ('Madrid', 1001, 'E1'), ('Badajoz', 186, 'C4'), ('Badajoz', 420, 'C3'),
    ('Burgos', 860, 'E1'), ('Sevilla', 7, 'B4'), ('Palmas, Las', 10, 'α3'), ('León', 0, 'E1'),
    ('Granada', 1300, 'D3'), ('Granada', 1301, 'E1'), ('Asturias', 50, 'C1'), ('Asturias', 51, 'D1'),
])
def test_zona_por_provincia_y_altitud(provincia, altitud, zona):
    assert Z.zona(provincia, altitud) == zona


def test_tabla_completa_y_nombres_alternativos():
    assert len(Z.provincias()) == 52
    assert all(tramos[-1][0] is None for tramos in Z.TABLA.values())
    assert Z.provincia('A Coruña') == 'Coruña, A'
    assert Z.provincia('alacant') == 'Alicante/Alacant'
    assert Z.provincia('las palmas') == 'Palmas, Las'
    assert Z.separar('α3') == ('alfa', 3) and Z.unir('alfa', 3) == 'α3'
    with pytest.raises(ValueError):
        Z.provincia('Narnia')
    with pytest.raises(ValueError):
        Z.zona('Madrid', float('nan'))


def test_datos_de_partida_por_tabla_y_coherencia():
    valores = P.load_defaults(ezdxf.new())
    assert len(DP.pendientes(valores)) == 4
    nuevo = DP.aplicar(valores, provincia='badajoz', municipio='Mérida', altitud=217, norte=12)
    general = nuevo['general']
    assert (general['zona_cte'], general['severidad_verano']) == ('C', 4)
    assert general['emplazamiento']['origen_zona'] == 'tabla'
    assert DP.pendientes(nuevo) == []
    dibujo = ezdxf.new()
    P._store(dibujo, P.validate_defaults(nuevo))
    assert P.load_defaults(dibujo)['general']['emplazamiento']['provincia'] == 'Badajoz'
    # Una zona distinta de la tabla se rechaza salvo que pase a ser manual.
    general['zona_cte'] = 'E'
    with pytest.raises(ValueError, match='no coincide'):
        P.validate_defaults(nuevo)
    general['zona_cte'] = 'C'
    DP.marcar_manual(general, zona='E')
    general['zona_cte'] = 'E'
    P.validate_defaults(nuevo)
    assert general['emplazamiento']['origen_zona'] == 'manual'


def test_zona_manual_sin_emplazamiento():
    valores = P.load_defaults(ezdxf.new())
    nuevo = DP.aplicar(valores, provincia='', zona_manual='alfa', severidad_manual=3)
    assert DP.zona_texto(nuevo['general']) == 'α3 (fijada a mano)'
    with pytest.raises(ValueError):
        DP.aplicar(valores, provincia='')


def _con_recintos(doc, semillas):
    msp = doc.modelspace()
    for semilla in semillas:
        registro = {'kind': 'space', 'schema': 1, 'id': uuid.uuid4().hex, 'ifc_class': 'IfcSpace',
                    'seed': list(semilla), 'name': 'R', 'number': '1', 'use': '', 'level': 'Planta baja',
                    'base': 0.0, 'height': 3.0, 'ceiling': False, 'enclosure': 'interior', 'cte': {},
                    'area': 1.0, 'perimeter': 1.0, 'islands': [], 'height_mode': 'manual',
                    'boundary_mode': 'walls'}
        arq._xdata(msp, msp.add_lwpolyline([(0, 0), (1, 0), (1, 1)], close=True,
                                           dxfattribs={'layer': 'ARQ-RECINTOS'}), registro)
    return doc


@pytest.mark.parametrize('semillas, lado, metodo, motivo', [
    ([], None, None, 'ninguna cara'),
    ([(2, 4)], 'derecha', 'recintos', ''),
    ([(2, 4), (7, 4)], None, None, 'dos caras dan a recintos'),
])
def test_cara_exterior_por_recintos(semillas, lado, metodo, motivo):
    from arquitectura_ingecad.cara_exterior import diagnosticar, recuento

    doc, ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)], extra=[((5, 0), (5, 8))])
    filas = {f['id']: f for f in diagnosticar(_con_recintos(doc, semillas))}
    assert all(filas[i]['metodo'] == 'geometria' for i in ids[:4])
    tabique = filas[ids[4]]
    assert (tabique['lado'], tabique['metodo']) == (lado, metodo)
    assert motivo in tabique['motivo']
    assert ('ninguno sin resolver' in recuento(filas.values())) == (lado is not None)


def test_muro_suelto_tiene_dos_caras_expuestas():
    from arquitectura_ingecad.cara_exterior import diagnosticar

    doc, ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)], extra=[((20, 0), (20, 5))])
    fila = next(f for f in diagnosticar(doc) if f['id'] == ids[4])
    assert fila['lado'] is None and 'dos caras están expuestas' in fila['motivo']


def test_cara_fijada_prevalece():
    from arquitectura_ingecad.cara_exterior import cambios_fijar, diagnosticar

    doc, ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)])
    muro = next(e for e in doc.modelspace() if (arq.metadata(e) or {}).get('id') == ids[0])
    datos = arq.metadata(muro)
    datos['cara_exterior'] = 'izquierda'
    arq._xdata(doc.modelspace(), muro, datos)
    filas = {f['id']: f for f in diagnosticar(doc)}
    assert filas[ids[0]] == {**filas[ids[0]], 'lado': 'izquierda', 'metodo': 'explicita'}
    # «Fijar» solo afecta a las automáticas.
    assert len([f for f in filas.values() if f['metodo'] in ('geometria', 'recintos')]) == 3
    assert callable(cambios_fijar)
