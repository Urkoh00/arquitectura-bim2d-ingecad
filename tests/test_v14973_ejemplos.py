# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: regenera los ejemplos y contrasta C con las salidas reproducibles de la base integrada.
import copy
import datetime
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import pytest

from arquitectura_ingecad import expediente

RAIZ = Path(__file__).resolve().parents[1]
NOMBRES = ('ejemplo_v1.arqexp', 'ejemplo_v1_DBHR.arqexp')


def generar(carpeta):
    resultado = subprocess.run(
        [sys.executable, '-X', 'utf8', str(RAIZ / 'scripts/generar_ejemplos_arqexp.py'),
         '--raiz', str(RAIZ), '--ingecad', os.environ['INGECAD_SRC'],
         '--salida', str(carpeta)],
        capture_output=True, text=True, encoding='utf-8', timeout=180, check=False,
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    return {nombre: json.loads((carpeta / nombre).read_text(encoding='utf-8')) for nombre in NOMBRES}


@pytest.fixture(scope='module')
def ejemplos(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp('ejemplos_v14973')
    return carpeta, generar(carpeta)


@pytest.mark.lenta
def test_generador_repetido_conserva_los_bytes_y_guarda_los_dibujos(ejemplos, tmp_path):
    primera, datos = ejemplos
    repetidos = generar(tmp_path)
    for nombre in NOMBRES:
        assert datos[nombre] == repetidos[nombre]
        assert (primera / nombre).read_bytes() == (tmp_path / nombre).read_bytes()
        assert expediente.validar(datos[nombre]) == []
    for nombre in ('vivienda_sencilla.dxf', 'edificio_dbhr.dxf'):
        assert (primera / nombre).is_file() and (tmp_path / nombre).is_file()


@pytest.mark.parametrize('nombre', NOMBRES)
def test_al_retirar_solo_las_claves_nuevas_se_recupera_la_base(ejemplos, nombre):
    _carpeta, datos = ejemplos
    base = json.loads((RAIZ / 'tests/referencias_v14973_C' / nombre).read_text(encoding='utf-8'))
    actual = copy.deepcopy(datos[nombre])
    assert actual['huella_modelo'] == base['huella_modelo']
    actual.pop('datos_calculo', None)
    for fila in actual['envolvente']:
        for clave in ('solucion', 'capas', 'motivo_solucion'):
            fila.pop(clave, None)
    for fila in actual['superficies']['recintos']:
        for clave in ('id', 'unidad_uso', 'use_deducido', 'motivo_use_deducido'):
            fila.pop(clave, None)
    actual['superficies']['totales'].pop('por_unidad_uso', None)
    for fila in actual['comprobaciones']:
        if fila['clave'] == 'he1_qsol':     # v1.49.75: el alcance cuenta los huecos con FF simplificado
            fila['alcance'] = fila['alcance'].split('; FF = 0,25 simplificado')[0]
    for indice, fila in enumerate(actual['normativa']):
        if fila['documento'] == 'Habitabilidad':
            actual['normativa'][indice] = base['normativa'][indice]
    actual['generador']['version'] = base['generador']['version']
    for clave in ('fecha', 'huella_contenido'):
        actual[clave] = base[clave]
    assert actual == base
    assert expediente.validar(base) == []


def test_habitabilidad_identifica_la_edicion_sin_inventar_el_cotejo(ejemplos):
    for datos in ejemplos[1].values():
        fila = next(f for f in datos['normativa'] if f['documento'] == 'Habitabilidad')
        assert fila['edicion'] == 'Decreto 10/2019, de 12 de febrero (DOE n.º 33, de 18-02-2019)'
        assert fila['revisado'] is None
        assert '07-11-2026' in fila['motivo']


def test_envolvente_resuelve_el_mismo_tipo_que_el_recuento(ejemplos):
    sencilla, bloque = (ejemplos[1][n] for n in NOMBRES)
    muros = [f for f in sencilla['envolvente'] if f['tipo'] == 'wall']
    assert len(muros) == 4
    assert all(f['solucion'] is None and (f.get('capas') or f.get('motivo_solucion')) for f in muros)
    vinculadas = [f for f in bloque['envolvente'] if f['solucion'] == {'familia': 'muros', 'nombre': 'Fachada'}]
    tipo = next(t for t in bloque['soluciones']['muros'] if t['nombre'] == 'Fachada')
    assert len(vinculadas) == tipo['elementos'] == 6


def test_recintos_con_identidad_unidad_y_sumatorios_sin_cambiar_sus_medidas(ejemplos):
    bloque = ejemplos[1][NOMBRES[1]]
    filas = bloque['superficies']['recintos']
    assert len(filas) == 8
    assert len({f['id'] for f in filas}) == 8
    assert all(len(f['id']) == 32 for f in filas)
    assert Counter(f['unidad_uso']['nombre'] for f in filas) == {'A': 2, 'B': 2, 'C': 2, 'D': 2}
    assert all(f['unidad_uso']['id'] is None for f in filas)
    por_unidad = bloque['superficies']['totales']['por_unidad_uso']
    for clave in ('useful_interior', 'exterior_computable', 'computable', 'habitable'):
        assert sum(u[clave] for u in por_unidad.values()) == pytest.approx(bloque['superficies']['totales'][clave])


@pytest.mark.parametrize('nombre,altura,litros,personas,energia_disponible', [
    (NOMBRES[0], 0, 42, 1.5, True), (NOMBRES[1], 3, 168, 6, False),
])
def test_datos_del_calculo_viajan_como_numeros_y_con_su_origen(
        ejemplos, nombre, altura, litros, personas, energia_disponible):
    datos = ejemplos[1][nombre]['datos_calculo']
    evacuacion = datos['altura_evacuacion']
    assert evacuacion['descendente_m'] == altura
    assert evacuacion['ascendente_m'] == 0
    assert evacuacion['origen'] == 'calculo'
    acs = datos['demanda_acs']
    assert acs['litros_dia_60C'] == litros
    assert acs['ocupacion_personas'] == personas
    if energia_disponible:
        assert len(acs['energia_mensual_kWh']) == 12
        assert all(isinstance(v, (int, float)) for v in acs['energia_mensual_kWh'])
    else:
        # El ejemplo DB-HR no declara provincia ni altitud: no se le asigna Badajoz por proximidad.
        assert ejemplos[1][nombre]['proyecto']['emplazamiento']['provincia'] == ''
        assert acs['energia_mensual_kWh'] is None and acs['motivo_energia']
    assert acs['perdidas_mensual_kWh'] is None and acs['motivo_perdidas']
    assert acs['origen'] == 'calculo'
    if nombre == NOMBRES[0]:
        assert acs['unidades'][0]['dormitorios_supuestos'] is True


@pytest.mark.parametrize('nombre', ['vivienda_sencilla', 'edificio_dbhr'])
def test_bc3_conserva_los_bytes_de_la_base(ejemplos, tmp_path, nombre):
    from core.document import Document

    import arquitectura_ingecad
    from arquitectura_ingecad import indice_orden, mediciones

    documento = Document.load(ejemplos[0] / (nombre + '.dxf'))
    documento.path = None
    salida = tmp_path / 'mediciones.bc3'
    with patch.object(arquitectura_ingecad, '_VERSION', '1.49.72-dev'):
        with indice_orden.lectura(documento.doc):
            mediciones.exportar(documento, salida, fecha=datetime.date(2026, 12, 23))
    assert salida.read_bytes() == (RAIZ / 'tests/referencias_v14973_C' / (nombre + '.bc3')).read_bytes()


@pytest.mark.parametrize('nombre', ['vivienda_sencilla', 'edificio_dbhr'])
def test_informe_cte_textual_conserva_tambien_su_cabecera(ejemplos, monkeypatch, nombre):
    from arquitectura_ingecad import cumplimiento, indice_orden
    from core.document import Document

    carpeta = ejemplos[0]
    monkeypatch.setenv('ARQ_BIBLIOTECA_TERMICA', str(carpeta / 'biblioteca_termica_ejemplo.json'))
    documento = Document.load(carpeta / (nombre + '.dxf'))
    with indice_orden.lectura(documento.doc):
        filas = cumplimiento.evaluar(documento)
    texto = '\n'.join(cumplimiento.lineas_texto(filas)) + '\n'
    assert texto == (RAIZ / 'tests/referencias_v14973_C' / (nombre + '_CTE.txt')).read_text(encoding='utf-8')
